# Build and test from source

Install Python 3.10 or later, Obsidian 1.14 or later with Bases, Blender 4.3 or later, and Krita. Clone the repository and open its folder in a terminal.

On macOS and Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python desktop.py
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
```

## Scripting

Keep creative projects outside the repository. Commands from the code checkout:

```sh
python studio.py --project "../My Webtoon" init
python studio.py --project "../My Webtoon" scene E01 S01
python studio.py --project "../My Webtoon" add E01 12 --scene S01 --unplaced
python studio.py --project "../My Webtoon" add E01 8 --scene S02
python studio.py --project "../My Webtoon" serve
python studio.py --project "../My Webtoon" export E01 --width 800 --slice-height 1280
```

On Windows without virtual-environment activation, use `.\.venv\Scripts\python.exe`.

## Testing and packaging

```sh
python -m unittest discover -s tests -v
```

For the Blender smoke test, create a disposable project, add at least one note in E01, and set `WEBTOON_TEST_PROJECT` to that project’s absolute path. The test uses disposable primitive geometry.

```sh
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py
```

The [desktop build workflow](../.github/workflows/desktop-build.yml) creates the installers on native runners. It installs dependencies from `packaging/requirements-build.txt`, freezes the app with PyInstaller, packages the Windows installer with Inno Setup or creates the Mac disk image with `hdiutil`, then runs the packaged app’s smoke test. The [Obsidian workflow](../.github/workflows/obsidian-smoke.yml) checks a real vault, thumbnail rendering, and a Kanban move that leaves reading order intact.

## Project files

```text
vault/
  Series Plan.md
  Episode Plan.md
  Scenes/E01/S01/Outline.md
  Scenes/E01/S01/Script.md
  Scenes/E01/S01/Comps/
  Panels/E01/P0001.md
  Thumbnails/E01/P0001.png
  Sketches/E01/P0001/
  Draft Lettering/E01/P0001.json
assets/
art/E01/P0001/
  refs/<take>/P0001-reference.ora
  P0001.kra
  P0001.png
exports/E01/<run>/
```

The panel note controls its ID, scene, reading order, spacing, effort, and Kanban status. A blank order keeps a panel outside the publish sequence. Sketch imports are versioned and rough lettering lives in a separate draft sidecar. The slicer reads only final PNGs for ordered panels and reports skipped unplaced IDs in its manifest.
