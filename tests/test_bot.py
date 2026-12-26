"""Tests the example bot. Usage: python3 tests/test_bot.py
Needs the packages in examples/requirements.txt."""
import http.server
import json
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "examples"))
import discord_bot


class BotTest(unittest.TestCase):
    def test_text(self):
        for status, text in [
                ({"online": True, "data": {"players": {"count": 1, "list": [{"username": "a_b", "x": 1}]}}},
                 "🟢 Server is online\nplayers.count: 1\nplayers.list: a\\_b · 1"),
                ({"online": True, "data": {"weather": None, "players": {"list": []}}},
                 "🟢 Server is online\nweather: none\nplayers.list: none"),
                ({"online": False, "data": {}}, "🔴 Server is offline")]:
            self.assertEqual(discord_bot.message_text(status), text)

    def test_length_limit(self):
        status = {"online": True, "data": {"name": "x" * 5000}}
        self.assertEqual(len(discord_bot.message_text(status)), discord_bot.MESSAGE_LIMIT)

    def test_fetch(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if self.path == "/api/v1/status" else 404)
                self.end_headers()
                self.wfile.write(json.dumps({"online": False, "data": {}}).encode())

            def log_request(self, *_):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.handle_request, daemon=True).start()
        self.assertFalse(discord_bot.fetch_status(f"http://127.0.0.1:{server.server_port}")["online"])


if __name__ == "__main__":
    unittest.main()
