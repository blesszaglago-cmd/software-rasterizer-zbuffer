"""Local HTTP interface. The browser displays PNGs; Python renders them."""

import base64
from dataclasses import fields
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import math
import mimetypes
from pathlib import Path
import threading
from urllib.parse import unquote, urlsplit
import webbrowser

from .evidence import turntable
from .mesh import parse_obj
from .renderer import RenderOptions, render
from .scenes import ROOT, SCENES, make_scene

OUTPUTS = ROOT / "outputs"
WEB = ROOT / "web"


def png_base64(image):
    stream = BytesIO()
    image.save(stream, format="PNG")
    return base64.b64encode(stream.getvalue()).decode("ascii")


class Handler(BaseHTTPRequestHandler):
    server_version = "RasterLab/1.0"

    def reply(self, content, content_type="application/json; charset=utf-8", status=200):
        if not isinstance(content, bytes):
            content = json.dumps(content).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Closing the browser can interrupt an in-flight response.

    def do_GET(self):
        route = unquote(urlsplit(self.path).path)
        if route == "/api/health":
            return self.reply({"status": "ok", "renderer": "Python + NumPy"})
        if route == "/api/config":
            return self.reply({"scenes": SCENES})
        if route.startswith("/outputs/"):
            path = (OUTPUTS / route.removeprefix("/outputs/")).resolve()
            if not path.is_relative_to(OUTPUTS.resolve()):
                return self.reply({"error": "Invalid output path."}, status=403)
        elif route in ("/", "/app.js", "/style.css"):
            path = WEB / ("index.html" if route == "/" else route[1:])
        else:
            return self.reply({"error": "Page not found."}, status=404)
        if not path.is_file():
            return self.reply({"error": "File not found. Run: python main.py demos"}, status=404)
        self.reply(path.read_bytes(), mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    def do_POST(self):
        # Same-origin browser requests only; no externally hosted UI is needed.
        expected_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in expected_hosts or (origin and urlsplit(origin).netloc not in expected_hosts):
            return self.reply({"error": "Use the local demo address."}, status=403)
        route = urlsplit(self.path).path
        if route not in ("/api/render", "/api/turntable"):
            return self.reply({"error": "Endpoint not found."}, status=404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 8 * 1024 * 1024:
                raise ValueError("The request must be between 1 byte and 8 MB.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Request must contain a JSON object.")
            raw_options = payload.get("options", {})
            if not isinstance(raw_options, dict) or set(raw_options) - {f.name for f in fields(RenderOptions)}:
                raise ValueError("Unknown render options.")
            options = RenderOptions(**raw_options)
            # Interactive requests use the worksheet resolution and bounded memory.
            if (options.width, options.height) != (640, 480):
                raise ValueError("The interactive demo uses 640 x 480. Use the CLI for other sizes.")
            angle = float(payload.get("angle", -20))
            if not math.isfinite(angle):
                raise ValueError("Rotation angle must be finite.")
            scene_name = payload.get("scene", "teapot")
            if scene_name not in SCENES:
                raise ValueError("Unknown scene.")
            obj_text = payload.get("obj")
            if obj_text is not None and not isinstance(obj_text, str):
                raise ValueError("OBJ content must be text.")
            custom_mesh = parse_obj(obj_text) if obj_text else None
            if custom_mesh is not None and len(custom_mesh.triangles) > 50000:
                raise ValueError("Use an OBJ with at most 50,000 triangles in the interactive demo.")
            if route == "/api/turntable":
                OUTPUTS.mkdir(exist_ok=True)
                report = turntable(OUTPUTS / "exported_turntable.gif", frames=36, fps=12,
                                   scene_name=scene_name, options=options, progress=lambda _: None,
                                   custom_mesh=custom_mesh)
                return self.reply({"url": "/outputs/exported_turntable.gif", "report": report})
            result = render(make_scene(scene_name, angle, custom_mesh), options)
            self.reply({"image": png_base64(result.pil_image()), "depth": png_base64(result.depth_image()),
                        "stats": result.stats, "model": (custom_mesh.name if custom_mesh else SCENES[scene_name])})
        except (ValueError, TypeError, KeyError, UnicodeError) as error:
            self.reply({"error": str(error)}, status=400)
        except OSError as error:
            self.reply({"error": str(error)}, status=500)

    def log_message(self, message, *args):
        if args and str(args[1:2]) != "('200',)":
            super().log_message(message, *args)


def make_server(port=8000):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port=8000, open_browser=True):
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    try:
        server = make_server(port)
    except OSError as error:
        raise OSError(f"Cannot use port {port}. Try: python main.py serve --port {port + 1}") from error
    url = f"http://127.0.0.1:{port}"
    print(f"Software Rasterizer is running at {url}\nKeep this terminal open. Press Ctrl+C to stop.", flush=True)
    if open_browser:
        timer = threading.Timer(.5, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
