"""Preflight and assemble a scroll in bounded-height strips."""
from datetime import datetime
import io
import json
from pathlib import Path
import tempfile

from PIL import Image, ImageCms

from studio.project import ProjectError, bounded_number


def open_png(path):
    try:
        with Image.open(path, formats=("PNG",)) as source:
            if getattr(source, "n_frames", 1) != 1:
                raise ProjectError("Save a single-frame PNG")
            source.load()
            rgba = source.convert("RGBA")
            profile = source.info.get("icc_profile")
            if profile:
                color = source.convert("RGB")
                if source.mode in {"L", "LA"}:
                    color = source.convert("L")
                srgb = ImageCms.profileToProfile(color, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                                 ImageCms.createProfile("sRGB"), outputMode="RGB")
                rgba = srgb.convert("RGBA")
                rgba.putalpha(source.convert("RGBA").getchannel("A"))
            return rgba
    except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError) as exc:
        raise ProjectError(f"Cannot read {path.name} ({exc})") from exc


def dimensions(path):
    try:
        with Image.open(path, formats=("PNG",)) as image:
            if getattr(image, "n_frames", 1) != 1:
                raise ProjectError("Save a single-frame PNG")
            return image.size
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ProjectError(f"Cannot read {path.name} ({exc})") from exc


def scaled(value, width):
    return round(value * width / 800)


def flatten(image, width):
    height = max(1, round(image.height * width / image.width))
    resized = image.resize((width, height), resample=Image.Resampling.LANCZOS)
    background = Image.new("RGB", resized.size, "white")
    background.paste(resized, mask=resized.getchannel("A"))
    return background


def export(project, episode, width=800, slice_height=1280):
    bounded_number(width, "Width", 1, 4000)
    bounded_number(slice_height, "Slice height", 1, 8000)
    all_panels = project.panels(episode)
    panels = [panel for panel in all_panels if panel.order is not None]
    if not panels:
        raise ProjectError("Add a reading order to at least one panel before exporting.")
    root = project.root / "exports" / episode
    root.mkdir(parents=True, exist_ok=True)
    errors = []
    for panel in panels:
        path = project.final(panel)
        if not path.is_file():
            errors.append(f"{panel.id} — missing {path.name}")
            continue
        try:
            dimensions(path)
        except ProjectError as exc:
            errors.append(f"{panel.id} — {exc}")
    if errors:
        raise ProjectError("\n".join(errors))

    with tempfile.TemporaryDirectory(prefix=".building-", dir=root) as staging:
        staging = Path(staging)
        strip = Image.new("RGB", (width, slice_height), "white")
        used = 0
        index = 0
        position = 0
        positions = []

        def save(height):
            nonlocal index, used, strip
            index += 1
            strip.crop((0, 0, width, height)).save(staging / f"{index:04}.png")
            used = 0
            strip = Image.new("RGB", (width, slice_height), "white")

        def append(height, image=None):
            nonlocal used, position
            start = 0
            while start < height:
                rows = min(height - start, slice_height - used)
                if image is not None:
                    strip.paste(image.crop((0, start, width, start + rows)), (0, used))
                start += rows
                used += rows
                position += rows
                if used == slice_height:
                    save(slice_height)

        for i, panel in enumerate(panels):
            with open_png(project.final(panel)) as source:
                canvas = flatten(source, width)
            positions.append({"id": panel.id, "start_px": position, "height_px": canvas.height})
            append(canvas.height, canvas)
            if i + 1 < len(panels):
                append(scaled(panel.gap, width))
        if used:
            save(used)
        manifest = {"episode": episode, "width": width, "slice_height": slice_height,
                    "total_height": position, "slices": index, "panels": positions,
                    "unplaced": [panel.id for panel in all_panels if panel.order is None]}
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        destination = root / stamp
        staging.rename(destination)
    return destination
