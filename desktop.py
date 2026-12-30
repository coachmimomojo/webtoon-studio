"""Graphical entry point for the installed Webtoon Studio."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from threading import Thread
from urllib.parse import urlencode
import webbrowser

from studio.project import Project, ProjectError
from studio.web import create_server

DATA = Path(__file__).resolve().parent
ADDON = DATA / "blender" / "webtoon_reference.py"
QUICK_START = DATA / "packaging" / "Quick_Start.html"


def settings_path():
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "Webtoon Studio" / "settings.json"


def load_last_project():
    try:
        value = json.loads(settings_path().read_text(encoding="utf-8")).get("project")
        return value if isinstance(value, str) else ""
    except (OSError, ValueError, AttributeError):
        return ""


def open_folder(path):
    if sys.platform == "win32":
        os.startfile(str(path))
    else:
        command = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.Popen([command, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Desktop:
    def __init__(self, root):
        self.root = root
        self.server = None
        self.project = None
        self.root.title("Webtoon Studio")
        self.root.minsize(655, 540)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.report_callback_exception = self.unexpected_error
        body = ttk.Frame(root, padding=22)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        ttk.Label(body, text="Webtoon Studio", font=("TkDefaultFont", 21, "bold")).grid(sticky="w")
        ttk.Label(body, text="Plan panels, prepare references, and assemble the finished scroll.").grid(
            sticky="w", pady=(3, 16)
        )
        project = ttk.LabelFrame(body, text="Project", padding=10)
        project.grid(sticky="ew")
        project.columnconfigure(0, weight=1)
        self.path = tk.StringVar()
        ttk.Entry(project, textvariable=self.path, state="readonly").grid(row=0, column=0, columnspan=3, sticky="ew")
        ttk.Button(project, text="New Project…", command=self.new_project).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Button(project, text="Open Project…", command=self.open_project).grid(row=1, column=1, padx=6, pady=(8, 0))
        self.vault_button = ttk.Button(project, text="Open Vault Folder", command=self.open_vault)
        self.vault_button.grid(row=1, column=2, pady=(8, 0))

        panel = ttk.LabelFrame(body, text="Add blank panel notes", padding=10)
        panel.grid(sticky="ew", pady=(12, 0))
        self.episode = tk.StringVar(value="E01")
        self.scene = tk.StringVar(value="S01")
        self.count = tk.StringVar(value="12")
        self.unplaced = tk.BooleanVar(value=True)
        for i, (label, value) in enumerate((
            ("Episode", self.episode), ("Scene", self.scene), ("Number of panels", self.count)
        )):
            ttk.Label(panel, text=label).grid(row=0, column=i, sticky="w", padx=(0, 8))
            ttk.Entry(panel, textvariable=value, width=13).grid(row=1, column=i, sticky="ew", padx=(0, 8))
            panel.columnconfigure(i, weight=1)
        self.add_button = ttk.Button(panel, text="Add Panels", command=self.add)
        self.add_button.grid(row=1, column=3)
        ttk.Checkbutton(panel, text="Leave panels unplaced until I set reading order",
                        variable=self.unplaced).grid(row=2, column=0, columnspan=3, sticky="w", pady=(7, 0))
        self.scene_button = ttk.Button(panel, text="Add Scene Only", command=self.add_scene)
        self.scene_button.grid(row=2, column=3, pady=(7, 0))

        files = ttk.LabelFrame(body, text="Tools and artwork", padding=10)
        files.grid(sticky="ew", pady=(12, 0))
        self.preview_button = ttk.Button(files, text="Open Workspace", command=self.preview)
        self.preview_button.grid(row=0, column=0, sticky="w")
        self.art_button = ttk.Button(files, text="Open Art Folder", command=self.open_art)
        self.art_button.grid(row=0, column=1, padx=8)
        ttk.Button(files, text="Save Blender Add-on…", command=self.save_addon).grid(row=0, column=2)
        ttk.Button(files, text="Quick Start", command=self.quick_start).grid(row=0, column=3, padx=(8, 0))
        self.assets_button = ttk.Button(files, text="Open Asset Folder", command=self.open_assets)
        self.assets_button.grid(row=1, column=0, sticky="w", pady=(7, 0))
        self.status = tk.StringVar(value="Create a project or open an existing project folder.")
        ttk.Label(body, textvariable=self.status, wraplength=540, justify="left").grid(sticky="w", pady=(14, 0))
        self.project_controls = (self.vault_button, self.add_button, self.scene_button, self.preview_button, self.art_button, self.assets_button)
        self.update_controls()
        last = load_last_project()
        if last:
            try:
                self.select(Project(last))
            except (OSError, ProjectError):
                pass

    def update_controls(self):
        for widget in self.project_controls:
            widget.configure(state="normal" if self.project else "disabled")

    def stop_server(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def select(self, project):
        project.prepare_workspace()
        if self.project is None or project.root != self.project.root:
            self.stop_server()
        self.project = project
        self.path.set(str(project.root))
        self.status.set("Project open. In Obsidian, open the vault folder and select Start Here.")
        self.update_controls()
        try:
            path = settings_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"project": str(project.root)}), encoding="utf-8")
        except OSError:
            pass

    def new_project(self):
        parent = filedialog.askdirectory(parent=self.root, title="Choose where to create your project")
        if not parent:
            return
        name = simpledialog.askstring("New Webtoon Project", "Name your project folder:",
                                      initialvalue="My Webtoon", parent=self.root)
        if name is None:
            return
        name = name.strip()
        if not name or name in (".", "..") or any(char in name for char in '<>:"/\\|?*'):
            self.error("Enter a folder name without path separators or reserved characters.")
            return
        try:
            project = Project(Path(parent) / name)
            project.initialize()
            self.select(project)
        except (OSError, ProjectError) as exc:
            self.error(exc)

    def open_project(self):
        folder = filedialog.askdirectory(parent=self.root, title="Choose a Webtoon Studio project folder")
        if folder:
            try:
                path = Path(folder)
                self.select(Project(path.parent if path.name == 'vault' else path))
            except (OSError, ProjectError) as exc:
                self.error(exc)

    def add(self):
        try:
            count = int(self.count.get())
        except ValueError:
            self.error("Enter the number of panels as a whole number.")
            return
        try:
            ids = self.project.add(self.episode.get().strip().upper(), self.scene.get().strip().upper(), count,
                                   unplaced=self.unplaced.get())
            kind = "unplaced" if self.unplaced.get() else "ordered"
            self.status.set(f"Added {len(ids)} {kind} panel notes: {ids[0]} through {ids[-1]}.")
        except (OSError, ProjectError) as exc:
            self.error(exc)

    def add_scene(self):
        try:
            episode = self.episode.get().strip().upper()
            scene = self.scene.get().strip().upper()
            self.project.add_scene(episode, scene)
            self.status.set(f"Scene {scene} in {episode} has outline and script notes. Open Workspace to see it.")
        except (OSError, ProjectError) as exc:
            self.error(exc)

    def preview(self):
        try:
            if self.server is None:
                self.server = create_server(self.project)
                Thread(target=self.server.serve_forever, daemon=True).start()
            episode = self.episode.get().strip().upper()
            query = urlencode({"episode": episode}) if episode in self.project.episodes() else ""
            url = f"http://{self.server.authority}/" + ("?" + query if query else "")
            opened = webbrowser.open(url)
            self.status.set("Keep this window open while using the workspace." if opened else f"Open {url} in your browser.")
        except (OSError, ProjectError) as exc:
            self.error(exc)

    def open_art(self):
        self.show_folder(self.project.root / "art")

    def open_assets(self):
        self.show_folder(self.project.root / "assets")

    def open_vault(self):
        self.show_folder(self.project.vault)

    def show_folder(self, path):
        try:
            open_folder(path)
        except OSError as exc:
            self.error(exc)

    def save_addon(self):
        target = filedialog.asksaveasfilename(parent=self.root, title="Save the Blender add-on",
                                               initialfile=ADDON.name, defaultextension=".py",
                                               filetypes=[("Blender add-on", "*.py")])
        if target:
            try:
                shutil.copy2(ADDON, target)
                self.status.set("Add-on saved. In Blender Preferences, choose Add-ons → Install from Disk.")
            except OSError as exc:
                self.error(exc)

    def quick_start(self):
        webbrowser.open(QUICK_START.as_uri())

    def error(self, message):
        messagebox.showerror("Webtoon Studio", str(message), parent=self.root)

    def unexpected_error(self, exception, value, traceback):
        self.error(value)

    def close(self):
        self.stop_server()
        self.root.destroy()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        from studio.desktop_smoke import run
        run(Path(sys.argv[2]), ADDON, QUICK_START)
    else:
        Desktop(tk.Tk()).root.mainloop()
