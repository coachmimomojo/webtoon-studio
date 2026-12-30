"""Run via Blender's background Python with WEBTOON_TEST_PROJECT set."""
import importlib.util
import os
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import bpy

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("webtoon_reference", root / "blender" / "webtoon_reference.py")
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)
addon.register()

# Default Blender cube plus a separate pose object serves as a disposable technical fixture.
scene = bpy.context.scene
mannequins = bpy.data.collections.new("Pose fixture")
scene.collection.children.link(mannequins)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(1.4, 0, 0))
pose = bpy.context.object
for col in list(pose.users_collection):
    col.objects.unlink(pose)
mannequins.objects.link(pose)

scene.render.engine = "CYCLES"
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = 2
scene.render.resolution_x = 180
scene.render.resolution_y = 240
scene.render.resolution_percentage = 100
original_path = scene.render.filepath
settings = scene.webtoon_handoff
project = Path(os.environ["WEBTOON_TEST_PROJECT"])
settings.panel_note = str(project / "vault/Panels/E01/P0001.md")
settings.poses = mannequins
assert bpy.ops.webtoon.send_references() == {"FINISHED"}
take = Path(settings.last_take)
with ZipFile(take) as stack:
    first = stack.infolist()[0]
    assert first.filename == "mimetype" and first.compress_type == 0
    assert stack.read("mimetype") == b"image/openraster"
    xml = ET.fromstring(stack.read("stack.xml"))
    assert (xml.get("w"), xml.get("h")) == ("180", "240")
    assert len(xml.findall(".//layer")) == 6
    assert xml.findall(".//layer")[-2].get("visibility") == "hidden"
    clean = stack.read("data/set.png")
    posed = stack.read("data/pose.png")
    assert clean != posed
    assert struct.unpack(">II", clean[16:24]) == struct.unpack(">II", posed[16:24])
    assert "Thumbnails/thumbnail.png" in stack.namelist()
assert not mannequins.hide_render and scene.render.filepath == original_path
print(f"BLENDER_SMOKE_PASSED {take}")
addon.unregister()
