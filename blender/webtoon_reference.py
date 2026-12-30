"""Blender sidebar for exporting an artist-staged shot to a Krita layer stack."""
bl_info = {
    "name": "Webtoon Studio Reference Handoff",
    "author": "Webtoon Studio",
    "version": (0, 1, 0),
    "blender": (4, 3, 0),
    "location": "3D View > Sidebar > Webtoon",
    "description": "Send the active camera and an optional pose collection to a panel's reference stack",
    "category": "Render",
}

from datetime import datetime
import json
from pathlib import Path
import re
import struct
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
import zlib

import bpy


IDENTIFIER = re.compile(r"[A-Z][A-Z0-9]{0,23}")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def panel_location(note_path):
    note = Path(bpy.path.abspath(note_path)).expanduser().resolve()
    if (not note.is_file() or note.suffix != ".md" or note.parent.parent.name != "Panels"
            or note.parent.parent.parent.name != "vault"):
        raise ValueError("Choose a panel note in vault/Panels/<episode>.")
    episode = note.parent.name
    panel_id = note.stem
    if not IDENTIFIER.fullmatch(episode) or not IDENTIFIER.fullmatch(panel_id):
        raise ValueError("Invalid episode or panel ID.")
    root = note.parent.parent.parent.parent
    return note, root / "art" / episode / panel_id


def dimensions(path):
    with path.open("rb") as image:
        header = image.read(24)
    if len(header) != 24 or header[:8] != PNG_SIGNATURE:
        raise ValueError(f"Blender did not save a PNG at {path.name}.")
    return struct.unpack(">II", header[16:24])


def png_chunk(code, data):
    return struct.pack(">I", len(data)) + code + data + struct.pack(">I", zlib.crc32(code + data))


def clear_layer():
    return (PNG_SIGNATURE + png_chunk(b"IHDR", struct.pack(">2I5B", 1, 1, 8, 6, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(bytes(5))) + png_chunk(b"IEND", b""))


def make_ora(path, clean, pose):
    width, height = dimensions(clean)
    if pose is not None and dimensions(pose) != (width, height):
        raise ValueError("Clean and posed renders have different dimensions.")
    image = ET.Element("image", w=str(width), h=str(height), name=path.stem, version="0.0.3")
    stack = ET.SubElement(image, "stack")
    blank_layers = ("Lettering", "Inks", "Color", "Background paint")

    def add(name, src, visible):
        ET.SubElement(stack, "layer", name=name, src=src, x="0", y="0",
                      opacity="1.0", visibility="visible" if visible else "hidden",
                      attrib={"composite-op": "svg:src-over"})

    for i, name in enumerate(blank_layers):
        add(name, f"data/blank-{i}.png", True)
    if pose:
        add("REFERENCE - Posed shot", "data/pose.png", False)
    add("REFERENCE - Clean set", "data/set.png", True)
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "image/openraster", compress_type=ZIP_STORED)
        archive.writestr("stack.xml", ET.tostring(image, encoding="utf-8", xml_declaration=True))
        for i in range(len(blank_layers)):
            archive.writestr(f"data/blank-{i}.png", clear_layer())
        archive.write(clean, "data/set.png")
        if pose:
            archive.write(pose, "data/pose.png")
        archive.write(clean, "mergedimage.png")
        # The embedded thumbnail represents only the reference, never the final drawing.
        preview = bpy.data.images.load(str(clean), check_existing=False)
        try:
            ratio = min(1, 256 / max(width, height))
            preview.scale(max(1, round(width * ratio)), max(1, round(height * ratio)))
            thumb = path.parent / ".thumbnail.png"
            preview.filepath_raw = str(thumb)
            preview.file_format = "PNG"
            preview.save()
            archive.write(thumb, "Thumbnails/thumbnail.png")
            thumb.unlink()
        finally:
            bpy.data.images.remove(preview)


def render_take(scene, note_path, poses=None):
    if scene.camera is None:
        raise ValueError("Set an active scene camera before sending references.")
    note, panel_folder = panel_location(note_path)
    if poses and poses not in scene.collection.children_recursive:
        raise ValueError("Choose a pose collection that is linked into the active scene.")
    if poses and poses.hide_render:
        raise ValueError("Enable rendering for the pose collection before exporting.")
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    camera = scene.camera.name
    if scene.render.use_multiview:
        raise ValueError("Use a single camera view for the reference stack.")
    panel_folder.mkdir(parents=True, exist_ok=True)
    refs = panel_folder / "refs"
    refs.mkdir(exist_ok=True)
    render = scene.render
    image = render.image_settings
    properties = ("filepath", "use_file_extension", "use_border", "use_compositing", "use_sequencer")
    old_render = {name: getattr(render, name) for name in properties}
    old_format = (image.file_format, image.color_mode, image.color_depth)
    old_visibility = poses.hide_render if poses else None
    with tempfile.TemporaryDirectory(prefix=".sending-", dir=refs) as tmp:
        tmp = Path(tmp)
        clean = tmp / "clean-set.png"
        pose = tmp / "posed-shot.png" if poses else None
        try:
            image.file_format = "PNG"
            image.color_mode = "RGBA"
            image.color_depth = "8"
            render.use_file_extension = False
            render.use_border = False
            render.use_compositing = False
            render.use_sequencer = False
            if poses:
                poses.hide_render = True
            render.filepath = str(clean)
            bpy.ops.render.render(write_still=True, scene=scene.name)
            if poses:
                poses.hide_render = False
                render.filepath = str(pose)
                bpy.ops.render.render(write_still=True, scene=scene.name)
            ora = tmp / f"{note.stem}-reference.ora"
            make_ora(ora, clean, pose)
            metadata = {"panel": note.stem, "episode": note.parent.name, "camera": camera,
                        "scene": scene.name, "frame": scene.frame_current, "subframe": scene.frame_subframe,
                        "blend_file": bpy.data.filepath, "dimensions": dimensions(clean),
                        "pose_collection": poses.name if poses else None}
            (tmp / "shot.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        finally:
            if poses:
                poses.hide_render = old_visibility
            for name, value in old_render.items():
                setattr(render, name, value)
            image.file_format, image.color_mode, image.color_depth = old_format
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        take = refs / stamp
        tmp.rename(take)
    return take / ora.name


class WEBTOON_PG_handoff(bpy.types.PropertyGroup):
    panel_note: bpy.props.StringProperty(
        name="Panel note", subtype="FILE_PATH", description="Select the .md panel note in the project's vault")
    poses: bpy.props.PointerProperty(
        name="Pose collection", type=bpy.types.Collection,
        description="Optional collection containing only the mannequin meshes and rig")
    last_take: bpy.props.StringProperty(name="Last reference stack", subtype="FILE_PATH")


class WEBTOON_OT_send(bpy.types.Operator):
    bl_idname = "webtoon.send_references"
    bl_label = "Send References"
    bl_description = "Render from this camera and write an aligned Krita reference stack"

    def execute(self, context):
        settings = context.scene.webtoon_handoff
        try:
            result = render_take(context.scene, settings.panel_note, settings.poses)
        except (RuntimeError, OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        settings.last_take = str(result)
        self.report({"INFO"}, f"Reference stack saved to {result}")
        return {"FINISHED"}


class WEBTOON_PT_handoff(bpy.types.Panel):
    bl_label = "Panel Reference Handoff"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Webtoon"

    def draw(self, context):
        scene = context.scene
        settings = scene.webtoon_handoff
        self.layout.prop(settings, "panel_note")
        self.layout.prop(settings, "poses")
        if scene.camera:
            self.layout.label(text=f"Camera: {scene.camera.name}")
        self.layout.operator("webtoon.send_references", icon="RENDER_STILL")
        if settings.last_take:
            self.layout.operator("wm.path_open", text="Open Reference Folder",
                                 icon="FILE_FOLDER").filepath = str(Path(settings.last_take).parent)


CLASSES = (WEBTOON_PG_handoff, WEBTOON_OT_send, WEBTOON_PT_handoff)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.webtoon_handoff = bpy.props.PointerProperty(type=WEBTOON_PG_handoff)


def unregister():
    del bpy.types.Scene.webtoon_handoff
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
