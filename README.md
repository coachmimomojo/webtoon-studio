# Webtoon Studio

A local production workflow for a human-written and human-drawn webtoon. Plan and track panels in Obsidian, stage your own 3D references in Blender, draw in Krita, and assemble the finished episode in a browser. The repository ships blank notes and tools. The artist creates the script, set, poses, thumbnails, drawings, and lettering.

## Install the desktop app

Open [GitHub Releases](https://github.com/coachmimomojo/webtoon-studio/releases/latest) and choose the download for your operating system.

- **Windows x64:** run `Webtoon-Studio-Setup-Windows-x64.exe` and open **Webtoon Studio** from Start.
- **macOS with Apple silicon:** when the Mac build appears under the release assets, open `Webtoon-Studio-macOS-arm64.dmg`, drag the app into Applications, and open it there.

The downloads bundle the helper’s runtime. Open **Quick Start** in the app for the workflow. Install Obsidian, Blender, and Krita separately. Use **Save Blender Add-on** in the desktop app to get the small file that Blender installs.

The Windows installer has no commercial code-signing certificate. The Mac build is ad hoc signed and is not notarized. A verified publisher signature would require separate signing credentials.

## Developer setup from source

Install Python 3.10 or later, Obsidian 1.14 or later with its Bases core plugin, Blender 4.3 or later, and Krita. In a terminal at the root of the cloned repo, create a virtual environment.

**macOS and Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On Windows without activation, replace `python` in the steps below with `.\.venv\Scripts\python.exe`.

Run `python desktop.py` to open the desktop interface from source. The CLI remains available for scripted work. Use a project folder outside the code checkout so the manuscript and artwork stay in the artist’s working project. From the code checkout, for example:

```sh
python studio.py --project "../My Webtoon" init
python studio.py --project "../My Webtoon" add E01 12 --scene S01
python studio.py --project "../My Webtoon" add E01 8 --scene S02
```

The `add` command appends blank notes and spaces reading-order numbers by ten. Repeat it for additional scenes or episodes. Panel IDs are unique within their episode. Episode IDs and scene IDs start with an uppercase letter and can contain uppercase letters and digits.

## 1. Plan and track panels in Obsidian

Open the project’s `vault` folder as a vault. Open **Start Here**, then **Panels.base**. The view menu switches among **Panel index**, **Storyboard**, and **Production**.

- Write the script in the vault and fill in the panel notes. Draw the thumbnail yourself and save it to the PNG path shown inside the note, such as `vault/Thumbnails/E01/P0001.png`.
- In **Panel index**, edit **order** to change reading order. For example, use 15 to insert a panel between 10 and 20. Keep each panel’s **panel**, filename, and episode folder aligned. Keep orders unique within an episode.
- In **Storyboard**, use the Filter menu to show one episode or scene. The cards use the **thumbnail** property and sort by episode and order.
- In **Production**, drag cards through **Planned → Boarded → Reference → Drawing → Review → Ready**. The card’s column edits the note’s **status**. It does not change the reading order.
- Set **gap_after** in the panel note to control whitespace beneath that panel, in pixels at 800 pixels wide. The preview and exporter scale that gap with scroll width. Set **placeholder_height** at the same reference width for any panel that has neither a final PNG nor a thumbnail.

Obsidian’s [Kanban help](https://obsidian.md/help/bases/views/kanban) covers view setup and card moves.

## 2. Stage and send a Blender shot

In Blender, open **Edit → Preferences → Add-ons → Install from Disk…**, select `blender/webtoon_reference.py` from the clone, and enable **Webtoon Studio Reference Handoff**. See the [Blender install guide](https://docs.blender.org/manual/en/4.3/editors/preferences/addons.html) for the legacy add-on menu.

1. Build or bring in your own set and mannequin. Keep the mannequin’s rig and visible meshes in a dedicated scene collection. Keep the camera, lights, and set outside that collection, and link the mannequin meshes only through that collection.
2. Stage and light the set, activate the shot camera, pose the mannequin, and set the output dimensions for that panel’s crop. Save the Blender scene to retain those decisions. Use single-view rendering and ensure the pose collection is included and visible in the active scene.
3. In the viewport’s `N` sidebar, open **Webtoon**. Use **Panel note** to select `vault/Panels/E01/P0001.md`, and select the optional **Pose collection**. Click **Send References**.
4. Open **Open Reference Folder**. Each send writes a dated take in `art/E01/P0001/refs/`. The clean render excludes the pose collection. A second render shows the pose in the same set, from the same camera, at the same frame and dimensions. Without a pose collection, the handoff has the clean reference only. Each take includes a `shot.json` record and a layered `P0001-reference.ora` file.

Use a saved camera and the same set when a later panel returns to the location. The add-on leaves the Blender render settings as it found them and creates a fresh take for each send. It renders the full camera frame with Blender’s compositor, sequencer, and cropped render region disabled for the handoff.

## 3. Draw and letter in Krita

1. Open the generated `P0001-reference.ora` in Krita. [OpenRaster](https://docs.krita.org/en/general_concepts/file_formats/file_ora.html) carries the aligned layers into Krita.
2. **Save As** `art/E01/P0001/P0001.kra` before drawing. The stack has empty lettering, inks, color, and background paint layers. Turn either reference guide on or off and set its opacity as you work. The clean set is visible on open and the posed shot starts hidden.
3. Draw, color, and letter the panel. Hide both **REFERENCE** layers before exporting. Export a flattened, single-frame PNG named `art/E01/P0001/P0001.png`. Keep the layered `.kra` for revisions. Use the sRGB color space for predictable output.
4. Review the result and move its card in Obsidian. For a drawing that needs no 3D, create the Krita file directly and use the same final PNG path.

## 4. Review the scroll and export

```sh
python studio.py --project "../My Webtoon" serve
```

The helper opens in a local browser. Load the episode, jump to a panel, adjust the simulated phone width, and switch off panel labels to review the uninterrupted scroll. Finished PNGs take precedence in preview. The helper uses an artist thumbnail or a labeled placeholder while a panel is in progress. Adjust whitespace in Obsidian and reload.

The **Export PNG slices** button becomes available when each panel has a readable PNG header. The exporter rechecks the episode, reads the final artwork, and writes a new numbered set under `exports/<episode>/<timestamp>/`. It uses only the final PNGs. An invalid or missing final stops the export. Numbered strips respect the selected width and maximum slice height, with a shorter last strip if needed. `manifest.json` records exact panel offsets and the slice count. Review or upload the numbered PNGs in order.

The default size is 800 × 1280 pixels per slice, with an adjustable width and slice height. Confirm the destination’s current file-size and format requirements before upload. The helper prepares files locally. Use the destination’s uploader for publication.

For the same exporter from the terminal:

```sh
python studio.py --project "../My Webtoon" export E01 --width 800 --slice-height 1280
```

### Files on disk

```text
My Webtoon/
  vault/
    Panels.base
    Panels/E01/P0001.md
    Thumbnails/E01/P0001.png
  art/E01/P0001/
    refs/<take>/P0001-reference.ora
    P0001.kra
    P0001.png
  exports/E01/<run>/
    0001.png
    0002.png
    manifest.json
```

## Development checks

```sh
python -m unittest discover -s tests
```

For the Blender smoke test, initialize a disposable project and add at least one note in E01. Set the `WEBTOON_TEST_PROJECT` environment variable to that project’s absolute path, then run:

```sh
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py
```

The Blender test uses disposable primitive geometry. The Python tests use technical pixel fixtures.
