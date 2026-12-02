import base64
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from PIL import Image

from rasterizer.evidence import turntable
from rasterizer.renderer import RenderOptions
from rasterizer.scenes import ROOT
from rasterizer.server import make_server


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, route, data=None, headers=None):
        request = urllib.request.Request(self.url + route,
                                        data=json.dumps(data).encode() if data is not None else None,
                                        headers=headers or {"Content-Type": "application/json"})
        return urllib.request.urlopen(request, timeout=10)

    def test_health_and_frontend_are_available(self):
        with self.request("/api/health") as response:
            self.assertEqual(json.load(response)["status"], "ok")
        with self.request("/") as response:
            self.assertIn(b"Software Rasterizer", response.read())
        with self.request("/app.js") as response:
            self.assertIn(b"/api/render", response.read())

    def test_render_returns_real_png_image_depth_and_stats(self):
        with self.request("/api/render", {"scene": "triangle"}) as response:
            data = json.load(response)
        for key in ("image", "depth"):
            with Image.open(BytesIO(base64.b64decode(data[key]))) as image:
                self.assertEqual(image.size, (640, 480))
                self.assertEqual(image.format, "PNG")
        self.assertGreater(data["stats"]["visible_pixels"], 0)

    def test_bad_options_unknown_scene_and_bad_obj_return_400(self):
        for data in ({"options": {"backend": "gpu"}}, {"scene": "missing"}, {"obj": "invalid"},
                     {"options": {"unknown": 1}}, {"options": {"width": 4096}}, {"angle": "nan"}):
            with self.subTest(data=data), self.assertRaises(urllib.error.HTTPError) as error:
                self.request("/api/render", data)
            self.assertEqual(error.exception.code, 400)

    def test_custom_obj_renders_without_saving_uploaded_files(self):
        obj = "v -1 -1 0\nv 1 -1 0\nv 0 1 0\nf 1 2 3\n"
        with self.request("/api/render", {"obj": obj}) as response:
            self.assertEqual(json.load(response)["stats"]["input_triangles"], 1)

    def test_output_path_traversal_is_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/outputs/%2e%2e/main.py")
        self.assertEqual(error.exception.code, 403)

    def test_external_origin_cannot_trigger_render(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/api/render", {"scene": "triangle"}, {"Origin": "https://example.com"})
        self.assertEqual(error.exception.code, 403)


class ExportTests(unittest.TestCase):
    def test_cli_render_writes_image_and_depth(self):
        with tempfile.TemporaryDirectory() as directory:
            rgb, depth = Path(directory) / "image.png", Path(directory) / "depth.png"
            process = subprocess.run([sys.executable, str(ROOT / "main.py"), "render", "--scene", "triangle",
                                      "--width", "64", "--height", "48", "--output", str(rgb),
                                      "--depth-output", str(depth)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            for path in (rgb, depth):
                with Image.open(path) as image:
                    self.assertEqual(image.size, (64, 48))

    def test_turntable_is_multiframe_and_preserves_total_playback_time(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "turntable.gif"
            report = turntable(path, frames=4, fps=12, options=RenderOptions(width=64, height=48),
                               progress=lambda _: None)
            with Image.open(path) as gif:
                self.assertEqual(gif.n_frames, 4)
                self.assertEqual(gif.size, (64, 48))
                durations = []
                for i in range(gif.n_frames):
                    gif.seek(i)
                    durations.append(gif.info["duration"])
            self.assertAlmostEqual(sum(durations) / 1000, report["playback_seconds"])

    def test_animation_settings_are_validated(self):
        for kwargs in ({"frames": 1}, {"fps": 0}, {"frames": 400}):
            with self.assertRaises(ValueError):
                turntable(**kwargs)


if __name__ == "__main__":
    unittest.main()
