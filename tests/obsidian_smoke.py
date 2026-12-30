"""Exercise the real Obsidian views against a disposable vault in CI."""
import json
import os
import re
from pathlib import Path
import sys
import time

from playwright.sync_api import expect, sync_playwright
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.project import Project


def prepare(project):
    project.initialize()
    project.add("E01", "S01", 2)
    for panel in project.panels("E01"):
        Image.new("RGB", (32, 24), "white").save(project.thumb(panel))
    note_path = project.notes / "E01" / "P0002.md"
    note_path.write_text(note_path.read_text().replace("status: Planned", "status: Drawing"), encoding="utf-8")
    settings = project.vault / ".obsidian"
    settings.mkdir()
    (settings / "core-plugins.json").write_text(json.dumps({"bases": True, "file-explorer": True}), encoding="utf-8")
    appdata = Path(os.environ["APPDATA"]) / "obsidian"
    appdata.mkdir(exist_ok=True)
    prefs = {"vaults": {"studiofixture": {"path": str(project.vault), "ts": int(time.time() * 1000), "open": True}}}
    (appdata / "obsidian.json").write_text(json.dumps(prefs), encoding="utf-8")


def verify(project):
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:19222")
        context = browser.contexts[0]
        page = context.pages[0]
        page.set_viewport_size({"width": 2200, "height": 1000})
        page.locator(".workspace").wait_for(timeout=20000)
        page.evaluate("""async () => {
            const file = app.vault.getAbstractFileByPath('Panels.base');
            if (!file) throw new Error('Studio vault is not open');
            await app.workspace.getLeaf(false).openFile(file);
        }""")
        base = page.locator(".bases-view").last
        expect(base.get_by_text("P0001", exact=True)).to_be_visible(timeout=15000)
        expect(base.get_by_text("P0002", exact=True)).to_be_visible()
        tab = page.get_by_text("Panel index", exact=True).last
        tab.click()
        page.get_by_text("Storyboard", exact=True).last.click()
        expect(base.get_by_text("P0001", exact=True)).to_be_visible()
        covers = base.locator(".bases-cards-cover[style*='background-image']")
        expect(covers).to_have_count(2)
        for cover in covers.all():
            expect(cover).to_have_css("background-image", re.compile(r"url\("))
        page.get_by_text("Storyboard", exact=True).last.click()
        page.get_by_text("Production", exact=True).last.click()
        board = base.locator(".bases-kanban-container")
        expect(board).to_be_visible()
        print("Production view:", board.inner_text(timeout=5000))
        columns = board.locator(".bases-kanban-column")
        moving = columns.filter(has_text="Planned").get_by_text("P0001", exact=True)
        destination = columns.filter(has=page.get_by_text("P0002", exact=True)).get_by_text("P0002", exact=True)
        expect(moving).to_be_visible()
        expect(destination).to_be_visible()
        moving.drag_to(destination)
        for _ in range(15):
            content = (project.notes / "E01" / "P0001.md").read_text(encoding="utf-8")
            if "status: Drawing" in content:
                break
            time.sleep(0.4)
        else:
            raise AssertionError("Moving the card to Drawing did not update the panel note")
        assert "order: 10" in content
        print("Obsidian smoke passed: storyboard thumbnails and a Kanban move that preserves reading order.")


if __name__ == "__main__":
    project = Project(sys.argv[2])
    if sys.argv[1] == "prepare":
        prepare(project)
    else:
        verify(project)
