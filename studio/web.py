"""A loopback-only preview, with publishing actions initiated by the artist."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
from urllib.parse import parse_qs, urlsplit
import webbrowser
from threading import Timer

from studio.images import dimensions, export
from studio.project import Panel, ProjectError, identifier

CSS = Path(__file__).with_name("preview.css").read_text(encoding="utf-8")
SCRIPT = """
const scroll = document.querySelector('.scroll');
const scale = document.querySelector('#viewport');
const markers = document.querySelector('#markers');
const jump = document.querySelector('#jump');
if (scale) scale.addEventListener('input', () => {
    scroll.style.setProperty('--viewport', scale.value + 'px');
    document.querySelector('#width-label').textContent = scale.value + ' px';
});
if (markers) markers.addEventListener('change', () => {
    scroll.classList.toggle('hide-labels', !markers.checked);
});
if (jump) jump.addEventListener('change', () => {
    document.getElementById(jump.value)?.scrollIntoView();
});
"""


def page(project, episode="", token="", message="", failed=False):
    episodes = project.episodes()
    current = episode or (episodes[0] if episodes else "")
    options = "".join(
        f'<option {"selected" if e == current else ""}>{escape(e)}</option>' for e in episodes
    )
    message_html = f'<p class="notice {"problem" if failed else ""}" role="status">{escape(message)}</p>' if message else ""
    ready = 0
    cards = []
    targets = []
    if current:
        try:
            panels = project.panels(current)
        except ProjectError as exc:
            message_html += f'<p class="notice problem" role="alert">{escape(str(exc))}</p>'
            panels = []
        for panel in panels:
            final = project.final(panel)
            thumb = project.thumb(panel)
            kind = "Awaiting artwork"
            height = panel.placeholder_height
            source = ""
            if final.is_file():
                try:
                    image_width, image_height = dimensions(final)
                    source = f"/images/final/{panel.episode}/{panel.id}"
                    kind = "Final PNG"
                    ready += 1
                except ProjectError:
                    kind = "Unreadable final PNG"
            if not source and thumb.is_file():
                try:
                    image_width, image_height = dimensions(thumb)
                    source = f"/images/thumbnail/{panel.episode}/{panel.id}"
                    kind += " · thumbnail"
                except ProjectError:
                    kind += " · unreadable thumbnail"
            image = (f'<img src="{source}" alt="Panel {panel.id}" width="{image_width}" height="{image_height}" loading="lazy">'
                     if source else f'<div class="empty" style="aspect-ratio:800/{height}">{panel.id}</div>')
            cards.append(
                f'<section id="{panel.id}" aria-label="{panel.id}" style="--gap:{panel.gap}">'
                f'<div class="marker">{panel.id} <span>{panel.scene} · {escape(panel.status)} · {kind}</span></div>'
                f'{image}</section>'
            )
            targets.append(f'<option>{panel.id}</option>')

    if not cards:
        cards.append('<p class="notice">No panels to preview. Add panel notes and reload.</p>')
    title = f"Episode {escape(current)}" if current else "Episode preview"
    controls = ""
    if episodes:
        controls = f"""
        <form method="get" class="controls">
          <label>Episode <select name="episode">{options}</select></label>
          <button>Load</button>
        </form>
        <label>Jump to panel <select id="jump"><option value="">Choose panel</option>{"".join(targets)}</select></label>
        <label>Preview width <output id="width-label">390 px</output>
          <input id="viewport" type="range" min="300" max="900" step="10" value="390">
        </label>
        <label class="check"><input id="markers" type="checkbox" checked> Panel labels</label>
        <form method="post" action="/export" class="export">
          <input type="hidden" name="token" value="{token}">
          <input type="hidden" name="episode" value="{escape(current, quote=True)}">
          <label>Width <input name="width" type="number" min="1" max="4000" value="800" required></label>
          <label>Slice height <input name="height" type="number" min="1" max="8000" value="1280" required></label>
          <button class="primary" {"disabled" if not ready or ready != len(targets) else ""}>Export PNG slices</button>
        </form>"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>Webtoon Studio</title>
    <style>{CSS}</style></head><body>
    <aside><p class="brand">Webtoon Studio</p><h1>{title}</h1>
    <p class="count">{ready} of {len(targets)} final PNGs</p>{controls}</aside>
    <main>{message_html}<div class="scroll">{"".join(cards)}</div></main>
    <script>{SCRIPT}</script></body></html>"""


def create_server(project, port=0):
    project.require()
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
                             "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def html(self, episode="", message="", failed=False, status=200):
            output = page(project, episode, token, message, failed)
            self.send_payload(output.encode(), "text/html; charset=utf-8", status)

        def check_host(self):
            if self.headers.get("Host") != self.server.authority:
                self.send_error(403)
                return False
            return True

        def do_GET(self):
            if not self.check_host():
                return
            url = urlsplit(self.path)
            if url.path == "/":
                try:
                    self.html(parse_qs(url.query).get("episode", [""])[0])
                except ProjectError as exc:
                    self.send_payload(str(exc).encode(), "text/plain; charset=utf-8", 400)
                return
            parts = url.path.split("/")
            if len(parts) != 5 or parts[1] != "images" or parts[2] not in ("final", "thumbnail"):
                self.send_error(404)
                return
            try:
                episode = identifier(parts[3], "Episode")
                panel_id = identifier(parts[4], "Panel")
                if not (project.notes / episode / f"{panel_id}.md").is_file():
                    self.send_error(404)
                    return
                panel = Panel(episode, panel_id, "", 0, "", 0, 0)
                image = project.final(panel) if parts[2] == "final" else project.thumb(panel)
                self.send_payload(image.read_bytes(), "image/png")
            except (ProjectError, OSError):
                self.send_error(404)

        def do_POST(self):
            if not self.check_host():
                return
            if self.path != "/export":
                self.send_error(404)
                return
            if self.headers.get("Origin") != f"http://{self.server.authority}":
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 4096:
                    raise ValueError
                fields = parse_qs(self.rfile.read(length).decode())
            except (ValueError, UnicodeError):
                self.send_error(400)
                return
            if not secrets.compare_digest(fields.get("token", [""])[0].encode(), token.encode()):
                self.send_error(403)
                return
            episode = fields.get("episode", [""])[0]
            try:
                folder = export(project, episode, int(fields["width"][0]), int(fields["height"][0]))
                self.html(episode, f"Exported to {folder}")
            except (ValueError, KeyError, OSError) as exc:
                self.html(episode, str(exc), failed=True, status=400)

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
