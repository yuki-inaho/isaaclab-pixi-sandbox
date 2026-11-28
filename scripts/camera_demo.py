"""Serve a loopback-only browser demo backed by an Isaac Sim camera."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
from pathlib import Path
import sys
import traceback
from urllib.parse import urlsplit

from smoke_render import camera_scene, capture_frame, create_app


PAGE = Path(__file__).with_name("camera_demo.html")


class DemoRequest(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def send_body(self, content_type, body):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            self.send_error(403)
            return
        path = urlsplit(self.path).path
        if path == "/":
            self.send_body("text/html; charset=utf-8", PAGE.read_bytes())
        elif path == "/frame.png":
            self.send_body("image/png", self.server.frame)
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self):
        if (
            self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != f"http://{self.server.host}"
        ):
            self.send_error(403)
            return
        if self.path not in ("/material/red", "/material/blue"):
            self.send_error(404)
            return
        try:
            self.server.frame = self.server.render(self.path.endswith("/blue"))
        except RuntimeError:
            traceback.print_exc()
            self.send_error(503, "Isaac Sim did not render the requested material")
            return
        self.send_body("image/png", self.server.frame)


def render_png(app, rgb, set_blue, blue):
    from PIL import Image

    set_blue(blue)
    frame = capture_frame(app, rgb, blue=blue, stable_frames=8)
    output = BytesIO()
    Image.fromarray(frame).save(output, format="PNG")
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8211)
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", args.port), DemoRequest) as server:
        server.host = f"127.0.0.1:{server.server_port}"
        server.timeout = 0.05
        del sys.argv[1:]
        app = create_app()
        exit_code = 1
        try:
            with camera_scene() as (rgb, set_blue):
                server.render = partial(render_png, app, rgb, set_blue)
                server.frame = server.render(False)
                print(f"Isaac Sim camera demo ready at http://{server.host}/", flush=True)
                while app.is_running():
                    server.handle_request()
                    app.update()
            exit_code = 0
        except KeyboardInterrupt:
            exit_code = 0
        except Exception:
            traceback.print_exc()
        finally:
            app.close(exit_code=exit_code)
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
