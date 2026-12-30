"""Independent, artist-authored work files outside the published panel exports."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import tempfile
from threading import Lock
from uuid import uuid4

from PIL import Image

from studio.project import ProjectError, bounded_number, identifier

CATEGORIES = ("Sets", "Poses", "Backgrounds", "Props", "Sketches")
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
ART_FILES = {".blend", ".kra", ".ora", ".obj", ".fbx", ".glb", ".gltf", ".aseprite", ".psd"}
MAX_IMAGE = 32 * 1024 * 1024
MAX_ASSET = 256 * 1024 * 1024
LETTERING_LOCK = Lock()


def scene_folder(project, episode, scene):
    return project.scenes / identifier(episode, "Episode") / identifier(scene, "Scene")


def sketch_folder(project, episode, panel):
    return project.vault / "Sketches" / identifier(episode, "Episode") / identifier(panel, "Panel")


def shelf_folder(project, category):
    if category not in CATEGORIES:
        raise ProjectError("Choose a shelf category.")
    return project.root / "assets" / category


def files(folder, allowed):
    return sorted((path for path in folder.glob("*") if path.is_file() and not path.is_symlink()
                   and not path.name.startswith(".") and path.suffix.lower() in allowed), reverse=True)


def imported(folder, name, allowed, source, length):
    suffix = Path(name).suffix.lower()
    if suffix not in allowed:
        raise ProjectError("Choose a supported art or reference file.")
    maximum = MAX_IMAGE if suffix in PICTURES else MAX_ASSET
    bounded_number(length, "File size in bytes", 1, maximum)
    stem = re.sub(r"[^\w -]", "_", Path(name).stem, flags=re.ASCII).strip(" _")[:55] or "asset"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{stamp}-{uuid4().hex[:8]}_{stem}{suffix}"
    with tempfile.TemporaryDirectory(prefix=".import-", dir=folder) as temp:
        incoming = Path(temp) / "incoming"
        with incoming.open("wb") as output:
            remaining = length
            while remaining:
                chunk = source.read(min(remaining, 65536))
                if not chunk:
                    raise ProjectError("The upload ended early. The original files are intact.")
                output.write(chunk)
                remaining -= len(chunk)
        if suffix in PICTURES:
            try:
                with Image.open(incoming, formats=({"image/png": ["PNG"], "image/jpeg": ["JPEG"],
                                                   "image/webp": ["WEBP"]}[PICTURES[suffix]])) as image:
                    if getattr(image, "n_frames", 1) != 1:
                        raise ProjectError("Choose a single-frame reference image.")
                    image.verify()
            except (OSError, Image.DecompressionBombError) as exc:
                raise ProjectError("The selected file is not a readable image of that type.") from exc
        incoming.rename(target)
    return target


def title(path):
    return path.name.split("_", 1)[-1] if re.match(r"^\d{8}-\d{6}-\d{6}-[a-f0-9]{8}_", path.name) else path.name


def episode_panel(project, episode, panel_id):
    identifier(panel_id, "Panel")
    panels, _ = project.panel_index(episode)
    for panel in panels:
        if panel.id == panel_id:
            return panel
    raise ProjectError("This panel was not found in the selected episode.")


def lettering_path(project, episode, panel):
    return project.vault / "Draft Lettering" / identifier(episode, "Episode") / f"{identifier(panel, 'Panel')}.json"


def normalized_balloons(data):
    if not isinstance(data, list) or len(data) > 12:
        raise ProjectError("A panel can have up to 12 rough balloons.")
    output = []
    for balloon in data:
        if not isinstance(balloon, dict) or set(balloon) != {"text", "x", "y"}:
            raise ProjectError("Each rough balloon needs text and a position.")
        text = balloon["text"]
        if not isinstance(text, str) or not text.strip() or len(text) > 240:
            raise ProjectError("Use between 1 and 240 characters per rough balloon.")
        output.append({"text": text, "x": bounded_number(balloon["x"], "Left position", 0, 100),
                       "y": bounded_number(balloon["y"], "Top position", 0, 100)})
    return output


def lettering(project, episode, panel):
    path = lettering_path(project, episode, panel)
    data = path.read_bytes() if path.is_file() else b"[]"
    try:
        balloons = normalized_balloons(json.loads(data))
    except (ProjectError, ValueError) as exc:
        raise ProjectError(f"Check the draft lettering file for {panel}.") from exc
    return balloons, hashlib.sha256(data).hexdigest()


def save_lettering(project, episode, panel, balloons, revision):
    episode_panel(project, episode, panel)
    balloons = normalized_balloons(balloons)
    path = lettering_path(project, episode, panel)
    with LETTERING_LOCK:
        _, live = lettering(project, episode, panel)
        if revision != live:
            raise ProjectError("This lettering changed in another view. Reload it before saving again.")
        data = (json.dumps(balloons, ensure_ascii=False, indent=2) + "\n").encode()
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".lettering-", dir=path.parent) as temp:
            writing = Path(temp) / "lettering.json"
            writing.write_bytes(data)
            writing.replace(path)
    return hashlib.sha256(data).hexdigest()

