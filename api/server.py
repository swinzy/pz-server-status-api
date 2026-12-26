"""HTTP API for the Server Status API mod. Usage: python3 server.py config.json

Python 3.10 or later, no packages. See README.md for the config and the API.
"""
import json
import mimetypes
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from reader import StatusReader

CLIENT_TIMEOUT_SECONDS = 10


def make_handler(reader):
    class Handler(BaseHTTPRequestHandler):
        timeout = CLIENT_TIMEOUT_SECONDS
        server_version = "ServerStatusAPI"
        sys_version = ""

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/api/v1/status":
                self.reply_json(200, reader.status())
            elif path == "/api/v1/server":
                self.reply_json(200, reader.server())
            elif path == "/healthz":
                self.reply_json(200, {"ok": True})
            elif path.startswith("/api/") or not self.reply_file(path):
                self.reply_json(404, {"error": "not found"})

        do_HEAD = do_GET

        def reply_file(self, path):
            """Send a file of the website. Returns False if there is none."""
            web_folder = reader.config["web_folder"]
            if web_folder is None or "\0" in path:
                return False
            root = Path(web_folder).resolve()
            file = (root / path.lstrip("/")).resolve()
            if file == root:
                file = root / "index.html"
            if not file.is_relative_to(root) or not file.is_file():
                return False
            content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            if content_type.startswith("text/"):
                content_type += "; charset=utf-8"
            self.reply(200, content_type, file.read_bytes())
            return True

        def reply_json(self, code, value):
            self.reply(code, "application/json", json.dumps(value, ensure_ascii=False).encode())

        def reply(self, code, content_type, body):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            if reader.config["allowed_origin"] is not None:
                self.send_header("Access-Control-Allow-Origin", reader.config["allowed_origin"])
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def log_request(self, code="-", size="-"):
            pass  # A public page asks every few seconds. Errors are still logged.

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        reader = StatusReader(sys.argv[1])
    except (OSError, ValueError) as error:
        sys.exit(f"config: {error}")
    # As the first process of a container, Python would ignore SIGTERM.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    address = (reader.config["host"], reader.config["port"])
    with Server(address, make_handler(reader)) as server:
        print(f"Listening on http://{address[0]}:{address[1]}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
