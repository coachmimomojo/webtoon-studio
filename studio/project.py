"""Read and create the Markdown records shared by the production tools."""
from dataclasses import dataclass
from pathlib import Path
import re
import shutil

import yaml

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
IDENTIFIER = re.compile(r"[A-Z][A-Z0-9]{0,23}")
STATUSES = ("Planned", "Boarded", "Reference", "Drawing", "Review", "Ready")


class ProjectError(ValueError):
    pass


def identifier(value, label):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ProjectError(f"{label} must start with an uppercase letter and use only uppercase letters and digits.")
    return value


@dataclass(frozen=True)
class Panel:
    episode: str
    id: str
    scene: str
    order: int
    status: str
    gap: int
    placeholder_height: int


class UniqueKeysLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        pairs = self.construct_pairs(node, deep=deep)
        mapping = {}
        for key, value in pairs:
            if not isinstance(key, str) or key in mapping:
                raise ProjectError(f"Invalid or repeated property {key!r}")
            mapping[key] = value
        return mapping


def read_note(path):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    if not rows or rows[0].strip() != "---":
        raise ProjectError("Missing YAML properties")
    try:
        end = rows.index("---", 1)
        values = yaml.load("\n".join(rows[1:end]), Loader=UniqueKeysLoader)
    except ValueError as exc:
        raise ProjectError(f"Invalid YAML properties ({exc})") from exc
    except yaml.YAMLError as exc:
        raise ProjectError(f"Invalid YAML properties ({exc})") from exc
    if not isinstance(values, dict):
        raise ProjectError("Properties must be a mapping")
    return values


def bounded_number(value, label, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ProjectError(f"{label} must be an integer from {low} to {high}")
    return value


class Project:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.vault = self.root / "vault"
        self.notes = self.vault / "Panels"

    def initialize(self):
        self.root.mkdir(parents=True, exist_ok=True)
        if any(self.root.iterdir()):
            raise ProjectError("Choose a new or empty project directory")
        shutil.copytree(TEMPLATE / "vault", self.vault)
        for directory in (self.notes, self.vault / "Thumbnails", self.root / "art", self.root / "exports"):
            directory.mkdir()

    def require(self):
        if not self.notes.is_dir() or not (self.vault / "Panels.base").is_file():
            raise ProjectError(f"No webtoon project at {self.root}. Run init first.")

    def episodes(self):
        self.require()
        return sorted({identifier(path.name, "Episode folder") for path in self.notes.iterdir()
                       if path.is_dir() and any(path.glob("*.md"))})

    def panels(self, episode):
        identifier(episode, "Episode")
        self.require()
        panels = []
        errors = []
        seen = set()
        for path in sorted((self.notes / episode).glob("*.md")):
            try:
                fields = read_note(path)
                panel_id = identifier(fields.get("panel"), "Panel")
                if panel_id != path.stem or fields.get("episode") != episode:
                    raise ProjectError("Panel ID and episode must match the filename and folder")
                order = bounded_number(fields.get("order"), "order", 1, 999999)
                if order in seen:
                    raise ProjectError(f"Reading order {order} is already used in {episode}")
                status = fields.get("status")
                if status not in STATUSES:
                    raise ProjectError(f"status must be one of {', '.join(STATUSES)}")
                panels.append(Panel(episode, panel_id, identifier(fields.get("scene"), "Scene"), order, status,
                                    bounded_number(fields.get("gap_after", 80), "gap_after", 0, 10000),
                                    bounded_number(fields.get("placeholder_height", 600), "placeholder_height", 1, 10000)))
                seen.add(order)
            except (ProjectError, OSError, UnicodeError) as exc:
                errors.append(f"{path.name} — {exc}")
        if errors:
            raise ProjectError("\n".join(errors))
        if not panels:
            raise ProjectError(f"No panels in {episode}")
        return sorted(panels, key=lambda panel: panel.order)

    def thumb(self, panel):
        return self.vault / "Thumbnails" / panel.episode / f"{panel.id}.png"

    def art(self, panel):
        return self.root / "art" / panel.episode / panel.id

    def final(self, panel):
        return self.art(panel) / f"{panel.id}.png"

    def add(self, episode, scene, count):
        identifier(episode, "Episode")
        identifier(scene, "Scene")
        bounded_number(count, "count", 1, 1000)
        self.require()
        folder = self.notes / episode
        folder.mkdir(exist_ok=True)
        current = self.panels(episode) if any(folder.glob("*.md")) else []
        number = max((int(panel.id[1:]) for panel in current
                      if re.fullmatch(r"P[0-9]+", panel.id)), default=0)
        last_order = max((panel.order for panel in current), default=0)
        if last_order + count * 10 > 999999:
            raise ProjectError("Reading order is full. Renumber the current panels before continuing.")
        names = []
        (self.vault / "Thumbnails" / episode).mkdir(parents=True, exist_ok=True)
        for offset in range(1, count + 1):
            panel_id = f"P{number + offset:04}"
            panel = Panel(episode, panel_id, scene, last_order + offset * 10, "Planned", 80, 600)
            text = (
                f'---\nepisode: {episode}\nscene: {scene}\npanel: {panel_id}\norder: {panel.order}\n'
                f'status: Planned\ngap_after: 80\nplaceholder_height: 600\n'
                f'thumbnail: "[[Thumbnails/{episode}/{panel_id}.png]]"\n---\n'
                f'# {panel_id}\n\n## Thumbnail\n\n![[Thumbnails/{episode}/{panel_id}.png]]\n\n'
                '## Framing and action\n\n\n## Dialogue and lettering\n\n\n## Continuity and revision notes\n\n'
                f'\n## Files\n\n`art/{episode}/{panel_id}/`\n'
            )
            with (folder / f"{panel.id}.md").open("x", encoding="utf-8") as note:
                note.write(text)
            self.art(panel).mkdir(parents=True, exist_ok=True)
            names.append(panel_id)
        return names
