import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from studio.images import export
from studio.project import Project, ProjectError
from studio.web import page


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Project(Path(temp.name) / "Project with spaces")
        self.project.initialize()

    def note(self, id):
        return self.project.notes / "E01" / f"{id}.md"

    def edit(self, id, before, after):
        note = self.note(id)
        note.write_text(note.read_text().replace(before, after), encoding="utf-8")

    def test_panel_index_scales_and_order_is_independent_of_status(self):
        self.project.add("E01", "S01", 100)
        self.project.add("E01", "S02", 100)
        self.edit("P0001", "order: 10\nstatus: Planned", "order: 15\nstatus: Drawing")
        self.edit("P0002", "order: 20", "order: 10")
        panels = self.project.panels("E01")
        self.assertEqual(len(panels), 200)
        self.assertEqual(panels[0].id, "P0002")
        self.assertEqual(panels[1].status, "Drawing")
        self.assertEqual(panels[-1].scene, "S02")
        self.assertEqual(page(self.project).count('aria-label="P'), 200)
        self.assertEqual(self.project.episodes(), ["E01"])

    def test_duplicate_order_and_id_mismatch_report_note(self):
        self.project.add("E01", "S01", 2)
        self.edit("P0002", "order: 20", "order: 10")
        with self.assertRaisesRegex(ProjectError, r"P0002\.md.*already used"):
            self.project.panels("E01")
        self.edit("P0002", "panel: P0002", "panel: P0030")
        with self.assertRaisesRegex(ProjectError, r"P0002\.md.*filename"):
            self.project.panels("E01")

    def test_preview_uses_thumbnail_but_export_requires_final(self):
        self.project.add("E01", "S01", 2)
        panels = self.project.panels("E01")
        Image.new("RGB", (160, 80), "green").save(self.project.thumb(panels[0]))
        html = page(self.project, "E01")
        self.assertIn("/images/thumbnail/E01/P0001", html)
        self.assertIn("0 of 2 final PNGs", html)
        with self.assertRaisesRegex(ProjectError, "missing P0001.png"):
            export(self.project, "E01")
        self.assertEqual(list((self.project.root / "exports" / "E01").iterdir()), [])

    def test_slicer_preserves_white_gap_alpha_order_and_tail(self):
        self.project.add("E01", "S01", 2)
        self.edit("P0001", "order: 10", "order: 30")
        first, second = self.project.panels("E01")
        Image.new("RGB", (100, 75), "red").save(self.project.final(first))
        Image.new("RGBA", (100, 59), (0, 0, 255, 128)).save(self.project.final(second))
        folder = export(self.project, "E01", width=100, slice_height=70)
        manifest = json.loads((folder / "manifest.json").read_text())
        self.assertEqual(manifest["panels"], [
            {"id": "P0002", "start_px": 0, "height_px": 75},
            {"id": "P0001", "start_px": 85, "height_px": 59},
        ])
        self.assertEqual(manifest["total_height"], 144)
        self.assertEqual(manifest["slices"], 3)
        with Image.open(folder / "0002.png") as strip:
            self.assertEqual(strip.getpixel((0, 4)), (255, 0, 0))
            self.assertEqual(strip.getpixel((0, 5)), (255, 255, 255))
            self.assertEqual(strip.getpixel((0, 14)), (255, 255, 255))
            self.assertEqual(strip.getpixel((0, 15)), (127, 127, 255))
        with Image.open(folder / "0003.png") as last:
            self.assertEqual(last.size, (100, 4))
        self.assertNotEqual(folder, export(self.project, "E01", width=100, slice_height=70))

    def test_export_fails_atomically_on_truncated_png(self):
        self.project.add("E01", "S01", 1)
        panel = self.project.panels("E01")[0]
        final = self.project.final(panel)
        Image.new("RGB", (128, 256), "red").save(final)
        final.write_bytes(final.read_bytes()[:55])
        with self.assertRaises(ProjectError):
            export(self.project, "E01")
        self.assertEqual(list((self.project.root / "exports" / "E01").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
