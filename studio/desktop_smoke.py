"""Smoke test of the frozen desktop app, invoked by the release workflow."""
import json
from pathlib import Path
import re
import tempfile
import tkinter as tk
from threading import Thread
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

from studio.project import Project
from studio.web import create_server


def run(report, addon, quick_start):
    root = tk.Tk()
    root.withdraw()
    try:
        assert addon.is_file() and quick_start.is_file(), "Installer resources are missing"
        with tempfile.TemporaryDirectory() as temp:
            project = Project(Path(temp) / "Example Project")
            project.initialize()
            project.add_scene("E01", "S02")
            project.add("E01", "S01", 2)
            project.add("E01", "S02", 1, unplaced=True)
            for panel in project.panels("E01"):
                Image.new("RGB", (20, 20), "white").save(project.final(panel))
            with create_server(project) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                url = f"http://{server.authority}"
                try:
                    with urlopen(url, timeout=8) as response:
                        html = response.read().decode()
                    assert "2 of 2 final PNGs" in html
                    assert "Unplaced panels" in html and "Scene S02" in html and "Asset shelf" in html
                    token = re.search(r'name="token" value="([^"]+)"', html).group(1)
                    data = urlencode({"token": token, "episode": "E01", "width": 20, "height": 30}).encode()
                    request = Request(url + "/export", data=data, headers={"Origin": url})
                    with urlopen(request, timeout=8) as response:
                        assert "Exported to" in response.read().decode()
                    manifest = next((project.root / "exports" / "E01").glob("*/manifest.json"))
                    assert json.loads(manifest.read_text())["slices"] == 2
                finally:
                    server.shutdown()
                    thread.join(timeout=5)
        report.write_text("PASS: Tk, bundled resources, blank notes, loopback preview, PNG slice export.\n",
                          encoding="utf-8")
    finally:
        root.destroy()
