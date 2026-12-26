"""Example website. Usage: python3 web_server.py config.json

Serves index.html on / and the fields chosen in the config on /api/status.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from status_reader import StatusReader, load_config

PAGE = Path(__file__).with_name("index.html")


def make_handler(reader):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
            elif self.path == "/api/status":
                body = json.dumps(reader.public_status(), ensure_ascii=False)
                self.reply(200, "application/json", body.encode())
            else:
                self.reply(404, "text/plain", b"Not found")

        def reply(self, code, content_type, body):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

    return Handler


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    web = load_config(sys.argv[1])["web"]
    server = ThreadingHTTPServer((web["host"], web["port"]), make_handler(StatusReader(sys.argv[1])))
    print(f"http://{web['host']}:{web['port']}", flush=True)
    server.serve_forever()
