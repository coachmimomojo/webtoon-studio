"""Loopback-only artist workspace and publisher."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
from threading import Timer
from urllib.parse import parse_qs, quote, unquote, urlsplit
import webbrowser

from studio.board import page
from studio.images import export
from studio.project import Panel, ProjectError, identifier
from studio.workspace import (ART_FILES, PICTURES, episode_panel, imported, save_lettering,
                              scene_folder, shelf_folder, sketch_folder)


def create_server(project, port=0):
    project.prepare_workspace()
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            # Windowed packages have no stderr stream.
            pass

        def send_payload(self, body, mime, status=200):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; connect-src 'self'; img-src 'self'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def html(self, episode="", message="", failed=False, status=200):
            output = page(project, episode, token, message, failed, mode="proof")
            self.send_payload(output.encode(), "text/html; charset=utf-8", status)

        def check_host(self):
            if self.headers.get("Host") != self.server.authority:
                self.send_error(403)
                return False
            return True

        def do_GET(self):
            if not self.check_host():
                return
            request = urlsplit(self.path)
            if request.path == "/":
                fields = parse_qs(request.query)
                try:
                    output = page(project, token=token, **{key: fields[key][0]
                                                           for key in ("episode", "mode", "scene", "panel") if key in fields})
                    self.send_payload(output.encode(), "text/html; charset=utf-8")
                except (ProjectError, OSError) as exc:
                    self.send_payload(str(exc).encode(), "text/plain; charset=utf-8", 400)
                return
            parts = [unquote(part) for part in request.path.split("/")[1:]]
            try:
                path = self.image_path(parts)
                if not path.is_file() or path.is_symlink():
                    raise FileNotFoundError
                mime = PICTURES.get(path.suffix.lower(), "application/octet-stream")
                with path.open("rb") as image:
                    self.send_response(200)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(os.fstat(image.fileno()).st_size))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    if mime == "application/octet-stream":
                        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(path.name, safe='')}")
                    self.end_headers()
                    shutil.copyfileobj(image, self.wfile)
            except (ProjectError, OSError):
                self.send_error(404)

        def image_path(self, parts):
            if len(parts) == 4 and parts[0] == "images" and parts[1] in ("final", "thumbnail"):
                _, kind, episode, panel_id = parts
                identifier(episode, "Episode")
                identifier(panel_id, "Panel")
                if not (project.notes / episode / f"{panel_id}.md").is_file():
                    raise FileNotFoundError
                panel = Panel(episode, panel_id, "", 0, "", 0, 0)
                return project.final(panel) if kind == "final" else project.thumb(panel)
            if parts and parts[0] == "images":
                kind = parts[1] if len(parts) > 1 else ""
                name = parts[-1]
                if not name or name in (".", "..") or "/" in name or chr(92) in name or name.startswith("."):
                    raise FileNotFoundError
                if len(parts) == 5 and kind in ("comp", "sketch") and Path(name).suffix.lower() in PICTURES:
                    episode, identity = parts[2:4]
                    folder = (scene_folder(project, episode, identity) / "Comps" if kind == "comp"
                              else sketch_folder(project, episode, identity))
                    return folder / name
                if len(parts) == 4 and kind == "asset" and Path(name).suffix.lower() in PICTURES.keys() | ART_FILES:
                    return shelf_folder(project, parts[2]) / name
            raise FileNotFoundError

        def do_POST(self):
            if not self.check_host():
                return
            if self.headers.get("Origin") != f"http://{self.server.authority}":
                self.send_error(403)
                return
            parts = self.path.strip("/").split("/")
            action = parts[0]
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_error(400)
                return
            if action in ("lettering", "import"):
                supplied = self.headers.get("X-Studio-Token", "").encode()
                if not secrets.compare_digest(supplied, token.encode()):
                    self.send_error(403)
                    return
                try:
                    result = self.write_draft(parts, length)
                except (ValueError, OSError) as exc:
                    self.send_payload(json.dumps({"error": str(exc)}).encode(), "application/json", 400)
                else:
                    self.send_payload(json.dumps(result).encode(), "application/json")
                return
            if self.path not in ("/export", "/scene"):
                self.send_error(404)
                return
            if not 0 < length <= 4096:
                self.send_error(400)
                return
            try:
                fields = parse_qs(self.rfile.read(length).decode())
            except UnicodeError:
                self.send_error(400)
                return
            if not secrets.compare_digest(fields.get("token", [""])[0].encode(), token.encode()):
                self.send_error(403)
                return
            episode = fields.get("episode", [""])[0].strip().upper()
            try:
                episode = identifier(episode, "Episode")
                if action == "scene":
                    scene = fields.get("scene", [""])[0].strip().upper()
                    project.add_scene(episode, scene)
                    self.send_response(303)
                    self.send_header("Location", f"/?episode={episode}&scene={scene}&mode=draft")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                else:
                    folder = export(project, episode, int(fields["width"][0]), int(fields["height"][0]))
                    self.html(episode, f"Exported to {folder}")
            except (ValueError, KeyError, OSError) as exc:
                safe_episode = episode if episode in project.episodes() else ""
                self.html(safe_episode, str(exc), failed=True, status=400)

        def write_draft(self, parts, length):
            if parts[0] == "lettering" and len(parts) == 3:
                if not 0 < length <= 32768:
                    raise ProjectError("The lettering request is too large.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ProjectError("Invalid lettering request.")
                return {"revision": save_lettering(project, parts[1], parts[2], payload.get("balloons"),
                                                   payload.get("revision"))}
            if parts[:2] == ["import", "asset"] and len(parts) == 3:
                folder = shelf_folder(project, parts[2])
                allowed = PICTURES.keys() | ART_FILES
            elif parts[:2] == ["import", "comp"] and len(parts) == 4:
                folder = project.add_scene(parts[2], parts[3]) / "Comps"
                allowed = PICTURES
            elif parts[:2] == ["import", "sketch"] and len(parts) == 4:
                episode_panel(project, parts[2], parts[3])
                folder = sketch_folder(project, parts[2], parts[3])
                allowed = PICTURES
            else:
                raise ProjectError("Choose an asset, scene comp, or sketch destination.")
            name = unquote(self.headers.get("X-Studio-Filename", ""))
            path = imported(folder, name, allowed, self.rfile, length)
            return {"name": path.name}

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.authority = f"127.0.0.1:{server.server_port}"
    return server


def serve(project, port, launch=True):
    with create_server(project, port) as server:
        url = f"http://{server.authority}/"
        print(f"Webtoon Studio: {url}", flush=True)
        if launch:
            opener = Timer(0.3, webbrowser.open, args=(url,))
            opener.daemon = True
            opener.start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
