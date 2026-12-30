import io
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

from studio.images import export
from studio.project import Project, ProjectError
from studio.web import create_server, page
from studio.workspace import PICTURES, files, imported, lettering, save_lettering, sketch_folder


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.project = Project(Path(fixture.name) / "Nonlinear Studio")
        self.project.initialize()

    def note(self, panel):
        return self.project.notes / "E01" / f"{panel}.md"

    def edit(self, panel, before, after):
        note = self.note(panel)
        note.write_text(note.read_text(encoding="utf-8").replace(before, after), encoding="utf-8")

    def fixture_png(self):
        payload = io.BytesIO()
        Image.new("RGB", (8, 12), "white").save(payload, "PNG")
        return payload.getvalue()

    def test_scene_before_panels_and_existing_writer_notes_stay_untouched(self):
        folder = self.project.add_scene("E01", "S03")
        script = folder / "Script.md"
        script.write_text("TEST <author text>", encoding="utf-8")
        plan = self.project.vault / "Series Plan.md"
        plan.write_text("TEST <series note>", encoding="utf-8")
        self.project.prepare_workspace()
        self.project.add_scene("E01", "S03")
        self.assertEqual(self.project.episodes(), ["E01"])
        self.assertIn("TEST &lt;author text&gt;", page(self.project, scene="S03"))
        self.assertEqual(self.project.panels("E01", allow_empty=True), [])
        self.project.add("E01", "S03", 1, unplaced=True)
        self.assertEqual(script.read_text(encoding="utf-8"), "TEST <author text>")
        self.assertEqual(plan.read_text(encoding="utf-8"), "TEST <series note>")
        self.assertIsNone(self.project.panels("E01")[0].order)

    def test_final_before_rough_work_does_not_get_overwritten_or_exported_early(self):
        self.project.add("E01", "S01", 1, unplaced=True)
        self.project.add("E01", "S02", 1)
        first = next(p for p in self.project.panels("E01") if p.id == "P0001")
        payload = self.fixture_png()
        self.project.final(first).write_bytes(payload)
        folder = sketch_folder(self.project, "E01", first.id)
        for _ in range(2):
            imported(folder, "sketch.png", PICTURES, io.BytesIO(payload), len(payload))
        self.assertEqual(len(files(folder, PICTURES)), 2)
        _, revision = lettering(self.project, "E01", first.id)
        save_lettering(self.project, "E01", first.id, [{"text": "TEST <balloon>", "x": 40, "y": 30}], revision)
        self.assertIn("TEST &lt;balloon&gt;", page(self.project, "E01", mode="draft"))
        self.assertNotIn("TEST &lt;balloon&gt;", page(self.project, "E01", mode="proof"))
        self.assertEqual(self.project.final(first).read_bytes(), payload)
        self.assertIn("status: Planned", self.note(first.id).read_text(encoding="utf-8"))
        self.assertIn("order:\n", self.note(first.id).read_text(encoding="utf-8"))
        ordered = self.project.panels("E01")[0]
        self.project.final(ordered).write_bytes(payload)
        manifest = json.loads((export(self.project, "E01") / "manifest.json").read_text())
        self.assertEqual([item["id"] for item in manifest["panels"]], ["P0002"])
        self.assertEqual(manifest["unplaced"], ["P0001"])
        self.edit("P0001", "order:\n", "order: 5\n")
        manifest = json.loads((export(self.project, "E01") / "manifest.json").read_text())
        self.assertEqual([item["id"] for item in manifest["panels"]], ["P0001", "P0002"])

    def test_work_can_continue_during_order_conflict_and_stale_lettering_is_rejected(self):
        self.project.add("E01", "S01", 2)
        self.edit("P0002", "order: 20", "order: 10")
        html = page(self.project, "E01", panel="P0001")
        self.assertIn("Reading order 10 is already used", html)
        self.assertIn('id="lettering"', html)
        self.project.add("E01", "S01", 1, unplaced=True)
        _, revision = lettering(self.project, "E01", "P0001")
        save_lettering(self.project, "E01", "P0001", [{"text": "TEST A", "x": 50, "y": 50}], revision)
        with self.assertRaisesRegex(ProjectError, "another view"):
            save_lettering(self.project, "E01", "P0001", [], revision)
        self.assertEqual(lettering(self.project, "E01", "P0001")[0][0]["text"], "TEST A")
        with self.assertRaisesRegex(ProjectError, "already used"):
            export(self.project, "E01")

    def test_workspace_http_routes_create_a_scene_import_a_comp_and_save_rough_lettering(self):
        self.project.add("E01", "S01", 1, unplaced=True)
        with create_server(self.project) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                origin = f"http://{server.authority}"
                with urlopen(origin, timeout=8) as response:
                    body = response.read().decode()
                token = body.split('name="studio-token" content="', 1)[1].split('"', 1)[0]
                scene = Request(origin + "/scene", data=urlencode({"episode": "E01", "scene": "S02",
                                "token": token}).encode(), headers={"Origin": origin})
                with urlopen(scene, timeout=8) as response:
                    self.assertIn("Scene S02", response.read().decode())
                headers = {"Origin": origin, "X-Studio-Token": token, "X-Studio-Filename": "comp.png"}
                comp = Request(origin + "/import/comp/E01/S02", data=self.fixture_png(), headers=headers)
                with urlopen(comp, timeout=8) as response:
                    file = json.load(response)["name"]
                with urlopen(origin + "/images/comp/E01/S02/" + file, timeout=8) as response:
                    self.assertEqual(response.read(), self.fixture_png())
                _, revision = lettering(self.project, "E01", "P0001")
                payload = json.dumps({"revision": revision, "balloons": [{"text": "TEST", "x": 33, "y": 44}]}).encode()
                request = Request(origin + "/lettering/E01/P0001", data=payload, headers=headers)
                with urlopen(request, timeout=8) as response:
                    self.assertIn("revision", json.load(response))
                with urlopen(origin + "/?episode=E01&mode=draft", timeout=8) as response:
                    self.assertIn(">TEST</span>", response.read().decode())
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
