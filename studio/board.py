"""Render the artist's scene workspace and the independent scroll proof."""
from html import escape as e
import json
from pathlib import Path
from urllib.parse import quote, urlencode

from studio.images import dimensions
from studio.project import EFFORTS, ProjectError, identifier
from studio.workspace import (
    ART_FILES, CATEGORIES, PICTURES, files, lettering, scene_folder, shelf_folder, sketch_folder, title
)

CSS = Path(__file__).with_name("preview.css").read_text(encoding="utf-8")
JS = Path(__file__).with_name("board.js").read_text(encoding="utf-8")


def url(**values):
    return "/?" + urlencode({key: value for key, value in values.items() if value})


def note_link(path, text):
    if not path.is_file():
        return ""
    return f'<a href="obsidian://open?{e(urlencode({"path": str(path)}), quote=True)}">{e(text)}</a>'


def image_link(kind, *parts):
    return "/images/" + kind + "/" + "/".join(quote(item) for item in parts)


def file_input(path, name, extensions):
    return (f'<form class="import" data-path="{e(path, quote=True)}">'
            f'<label>{e(name)}<input type="file" accept="{e(extensions, quote=True)}" required></label>'
            '<button>Import copy</button><output class="action-result"></output></form>')


def image_list(kind, items, *scope):
    results = []
    for path in items:
        source = image_link(kind, *scope, path.name)
        caption = e(title(path))
        picture = (f'<img loading="lazy" src="{source}" alt="{caption}">' if path.suffix.lower() in PICTURES else "")
        results.append(f'<a class="asset-tile" href="{source}" target="_blank" rel="noopener">{picture}<span>{caption}</span></a>')
    return f'<div class="asset-grid">{"".join(results)}</div>' if results else ""


def read_script(path):
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8-sig")[:16000]
    except (UnicodeError, OSError):
        return "This note could not be opened. Check it in Obsidian."


def scene_view(project, episode, scene, token):
    folder = scene_folder(project, episode, scene)
    comp_files = files(folder / "Comps", PICTURES)
    script_path = folder / "Script.md"
    links = note_link(folder / "Outline.md", "Edit outline") + note_link(script_path, "Edit script")
    if not links:
        links = (f'<form method="post" action="/scene"><input type="hidden" name="episode" value="{episode}">'
                 f'<input type="hidden" name="scene" value="{scene}"><input type="hidden" name="token" value="{token}">'
                 '<button>Create scene notes</button></form>')
    draft = read_script(script_path)
    outline = read_script(folder / "Outline.md")
    return (f'<section class="scene-card"><div class="spread"><h2>Scene {scene}</h2><div class="links">{links}</div></div>'
            f'{f"<details><summary>Read outline</summary><pre>{e(outline)}</pre></details>" if outline else ""}'
            f'{f"<details><summary>Read script</summary><pre>{e(draft)}</pre></details>" if draft else ""}'
            f'<details><summary>Scene comps ({len(comp_files)})</summary>'
            f'{file_input(f"/import/comp/{episode}/{scene}", "Add a scene comp", ",".join(PICTURES))}'
            f'{image_list("comp", comp_files, episode, scene)}</details></section>')


def panel_view(project, panel, mode, current_url):
    source = ""
    size = (800, panel.placeholder_height)
    kind = "Awaiting artwork"
    final_ok = False
    final = project.final(panel)
    if final.is_file():
        try:
            final_size = dimensions(final)
            final_ok = True
        except ProjectError:
            kind = "Unreadable final PNG"
    if mode == "draft":
        sketches = files(sketch_folder(project, panel.episode, panel.id), PICTURES)
        if sketches:
            source = image_link("sketch", panel.episode, panel.id, sketches[0].name)
            kind = "Draft sketch"
        elif project.thumb(panel).is_file():
            try:
                size = dimensions(project.thumb(panel))
                source = image_link("thumbnail", panel.episode, panel.id)
                kind = "Thumbnail"
            except ProjectError:
                kind = "Unreadable thumbnail"
    if not source and final_ok:
        source = image_link("final", panel.episode, panel.id)
        size = final_size
        kind = "Final PNG"

    draft_balloon_html = ""
    if mode == "draft":
        try:
            balloons, _ = lettering(project, panel.episode, panel.id)
            draft_balloon_html = "".join(
                f'<span class="balloon" style="--x:{b["x"]}%;--y:{b["y"]}%">{e(b["text"])}</span>' for b in balloons
            )
        except ProjectError:
            kind += " · Check draft lettering"
    image = (f'<img src="{source}" alt="Panel {panel.id}" width="{size[0]}"'
             + (f' height="{size[1]}"' if kind != "Draft sketch" else "")
             + ' loading="lazy">' if source
             else f'<div class="empty" style="aspect-ratio:800/{panel.placeholder_height}">{panel.id}</div>')
    note = note_link(project.notes / panel.episode / f"{panel.id}.md", "Note")
    edit = f'<a href="{e(current_url + "&panel=" + panel.id + "#panel-work", quote=True)}">Panel work</a>' if mode == "draft" else ""
    art = f'<div class="panel-image">{image}{draft_balloon_html}</div>'
    card = (f'<section id="{panel.id}" aria-label="{panel.id}" style="--gap:{panel.gap}">'
            f'<div class="marker"><strong>{panel.id}</strong><span>{panel.scene} · {e(panel.status)} · {kind}</span>'
            f'<div class="links">{note}{edit}</div></div>{art}</section>')
    return card, final_ok


def panel_editor(project, panel):
    try:
        balloons, revision = lettering(project, panel.episode, panel.id)
    except ProjectError as exc:
        return (f'<section class="scene-card" id="panel-work"><h2>Panel {panel.id}</h2>'
                + file_input(f"/import/sketch/{panel.episode}/{panel.id}", "Add a sketch version", ",".join(PICTURES))
                + f'<p class="notice problem">{e(str(exc))}</p></section>')
    sketches = files(sketch_folder(project, panel.episode, panel.id), PICTURES)
    return f"""<section class="scene-card" id="panel-work">
    <h2>Panel {panel.id}</h2>
    <p>Working sketches and draft lettering stay available when the final art changes.</p>
    {file_input(f"/import/sketch/{panel.episode}/{panel.id}", "Add a sketch version", ",".join(PICTURES))}
    {f'<details><summary>Sketch history ({len(sketches)})</summary>{image_list("sketch", sketches, panel.episode, panel.id)}</details>' if sketches else ''}
    <form id="lettering" data-url="/lettering/{panel.episode}/{panel.id}" data-revision="{revision}"
          data-balloons="{e(json.dumps(balloons, ensure_ascii=False), quote=True)}">
      <h3>Rough lettering</h3>
      <div id="balloon-rows"></div>
      <div class="buttons"><button type="button" id="add-balloon">Add balloon</button><button>Save lettering</button></div>
      <output class="action-result"></output>
    </form></section>"""


def shelf_view(project):
    suffixes = PICTURES.keys() | ART_FILES
    return "".join(
        f'<section class="scene-card"><h2>{category}</h2>'
        f'{file_input(f"/import/asset/{category}", "Add an asset", ",".join(sorted(suffixes)))}'
        f'{image_list("asset", files(shelf_folder(project, category), suffixes), category)}</section>'
        for category in CATEGORIES
    )


def layout(side, main, token):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><meta name="studio-token" content="{token}">
    <title>Webtoon Studio</title><style>{CSS}</style></head><body>{side}<main>{main}</main><script>{JS}</script></body></html>"""


def page(project, episode="", token="", message="", failed=False, mode="draft", scene="", panel=""):
    episodes = project.episodes()
    current = identifier(episode, "Episode") if episode else (episodes[0] if episodes else "")
    mode = mode if mode in ("draft", "proof", "assets") else "draft"
    scene = identifier(scene, "Scene") if scene else ""
    panel = identifier(panel, "Panel") if panel else ""
    tabs = "".join(f'<a class="tab" {"aria-current=page" if mode == key else ""}'
                   f' href="{e(url(episode=current, mode=key, scene=scene if key == "draft" else ""), quote=True)}">{label}</a>'
                   for key, label in (("draft", "Draft board"), ("proof", "Finished proof"), ("assets", "Asset shelf")))
    planning = (note_link(project.vault / "Series Plan.md", "Series plan")
                + note_link(project.vault / "Episode Plan.md", "Episode plan template")
                + note_link(project.vault / "Panel Budget.base", "Edit panel budget"))
    notice = f'<p class="notice {"problem" if failed else ""}" role="status">{e(message)}</p>' if message else ""
    create_scene = f"""<details class="new-scene"><summary>Add a scene</summary>
       <form method="post" action="/scene"><input type="hidden" name="token" value="{token}">
       <label>Episode ID <input name="episode" required value="{current or 'E01'}" maxlength="24"></label>
       <label>Scene ID <input name="scene" required placeholder="S01" maxlength="24"></label>
       <button>Add scene</button></form></details>"""
    overview = (f'<p class="brand">Webtoon Studio</p><h1>{e("Episode " + current if current else "Workspace")}</h1>'
                f'<nav aria-label="Workspace views">{tabs}</nav><div class="links">{planning}</div>')
    if mode == "assets":
        return layout(f"<aside>{overview}{create_scene}</aside>", notice + shelf_view(project), token)

    panels, errors = project.panel_index(current) if current else ([], [])
    if errors:
        notice += f'<p class="notice problem" role="alert">{e(chr(10).join(errors))}</p>'
    known_scenes = sorted(set(project.valid_scenes(current)).union(p.scene for p in panels)) if current else []
    scene_controls = "".join(
        f'<option value="{value}" {"selected" if value == scene else ""}>{value}</option>'
        for value in known_scenes
    )
    episode_options = "".join(f'<option {"selected" if known == current else ""}>{known}</option>'
                              for known in episodes)
    if not episode_options:
        episode_options = f'<option>{e(current)}</option>'
    filters = f"""<form method="get" class="filters">
       <input type="hidden" name="mode" value="{mode}">
       <label>Episode <select name="episode">{episode_options}</select></label>
       {f'<label>Scene <select name="scene"><option value="">All scenes</option>{scene_controls}</select></label>' if mode == 'draft' else ''}
       <button>Load view</button></form>""" if current else ""

    current_url = url(episode=current, mode=mode, scene=scene)
    ordered = [p for p in panels if p.order is not None]
    placed = []
    unplaced = []
    ready = 0
    targets = []
    for p in panels:
        if mode == "proof" and p.order is None:
            continue
        if mode == "draft" and scene and p.scene != scene:
            continue
        card, valid = panel_view(project, p, mode, current_url)
        (placed if p.order is not None else unplaced).append(card)
        if p.order is not None:
            ready += int(valid)
        targets.append(f'<option>{p.id}</option>')
    final_count = f'<p class="count">{ready} of {len(placed)} final PNGs</p>' if placed else ""
    scroll_controls = f"""<label>Jump to panel <select id="jump"><option value="">Choose panel</option>{"".join(targets)}</select></label>
        <label>Preview width <output id="width-label">390 px</output>
        <input id="viewport" type="range" min="300" max="900" step="10" value="390"></label>
        <label class="check"><input id="markers" type="checkbox" checked> Panel labels</label>""" if panels else ""
    if mode == "proof" and current:
        omitted = len(panels) - len(ordered)
        export_form = f"""<form method="post" action="/export" class="export">
          <input type="hidden" name="token" value="{token}"><input type="hidden" name="episode" value="{current}">
          <label>Width <input name="width" type="number" min="1" max="4000" value="800" required></label>
          <label>Slice height <input name="height" type="number" min="1" max="8000" value="1280" required></label>
          {f'<p>{omitted} unplaced panels are outside this export.</p>' if omitted else ''}
          <button class="primary" {"disabled" if not ready or ready != len(ordered) or errors else ""}>Export PNG slices</button>
        </form>"""
    else:
        export_form = ""
    editing = next((p for p in panels if p.id == panel), None)
    visible_scenes = [scene] if scene in known_scenes else known_scenes
    guides = ""
    if mode == "draft":
        subset = [p for p in panels if not scene or p.scene == scene]
        counts = [f'{effort} {sum(p.effort == effort for p in subset)}' for effort in EFFORTS]
        counts.append(f'Unclassified {sum(not p.effort for p in subset)}')
        guessed = sum(p.minutes > 0 for p in subset)
        budget = (f'<p>{sum(p.minutes for p in subset)} min across {guessed} estimated panels</p>' if guessed else "")
        guides = (f'<section class="scene-card budget"><h2>Panel budget</h2><p>{" · ".join(counts)}</p>{budget}'
                  '<p>Set effort and estimated minutes in the panel note.</p></section>'
                  + (panel_editor(project, editing) if editing else "")
                  + "".join(scene_view(project, current, s, token) for s in visible_scenes))
    if not placed:
        placed = ['<p class="notice">No panels have a reading order in this view.</p>']
    queue = (f'<section class="unplaced"><h2>Unplaced panels</h2><p>Give a panel a reading order in its note to put it in the scroll.</p>'
             f'<div class="unplaced-grid">{"".join(unplaced)}</div></section>' if unplaced else "")
    main = (f'{notice}<div class="workspace {"with-guides" if guides else ""}">'
            f'{f"<div class=guides>{guides}</div>" if guides else ""}'
            f'<div class="proof-column"><div class="scroll">{"".join(placed)}</div>{queue}</div></div>')
    side = f"<aside>{overview}{filters}{create_scene}{final_count}{scroll_controls}{export_form}</aside>"
    return layout(side, main, token)
