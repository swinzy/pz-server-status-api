"""Tests the examples. Usage: python3 tests/test_examples.py
The Discord text is tested only if discord.py is installed."""
import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "examples"))
import status_reader
import web_server

PLAYERS = {"count": 1, "max": 8, "list": [{"username": "a_b", "x": 1}]}


class ExampleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.config = self.folder / "config.json"
        self.configure()
        self.reader = status_reader.StatusReader(self.config)

    def configure(self, show=("players.count", "players.max"), offline=None):
        self.config.write_text(json.dumps({"folder": str(self.folder), "offline_after_seconds": offline, "show": show}))

    def write(self, age=0, interval=5, end_offset=0, name="status.json", data=None):
        begin = int((time.time() - age) * 1000)
        self.folder.joinpath(name).write_text(json.dumps({
            "begin": begin, "intervalSeconds": interval,
            "data": data or {"players": PLAYERS}, "end": begin + end_offset}))

    def test_default_shows_counts_only(self):
        self.write()
        self.assertEqual(self.reader.public_status(), {"online": True, "players": {"count": 1, "max": 8}})

    def test_show_applies_at_once(self):
        self.write()
        self.write(name="server.json", data={"publicName": "N", "settings": {}})
        self.reader.public_status()
        self.configure(["players.list.username", "server.publicName", "missing.field"])
        self.assertEqual(self.reader.public_status(), {
            "online": True, "players": {"list": [{"username": "a_b"}]}, "server": {"publicName": "N"}})

    def test_weather_not_ready(self):
        self.write(data={"players": PLAYERS, "weather": None})
        self.configure(["weather.temperature"])
        self.assertEqual(self.reader.public_status(), {"online": True, "weather": None})

    def test_offline(self):
        offline = {"online": False}
        self.assertEqual(self.reader.public_status(), offline)
        for age, interval, limit, online in [
                (25, 5, None, True), (35, 5, None, False), (100, 60, None, True), (200, 60, None, False),
                (15, 5, 10, False), (100, 5, 120, True)]:
            with self.subTest(age=age, interval=interval, limit=limit):
                self.configure(offline=limit)
                self.write(age, interval)
                self.assertEqual(self.reader.public_status()["online"], online)

    def test_bad_reads_keep_last_good(self):
        self.write()
        good = self.reader.public_status()
        for text in ["", '{"begin":1,"da']:
            self.folder.joinpath("status.json").write_text(text)
            self.assertEqual(self.reader.public_status(), good)
        self.write(end_offset=1, data={"players": {"count": 99, "max": 99}})
        self.assertEqual(self.reader.public_status(), good)

    def test_retry_gets_new_version(self):
        self.folder.joinpath("status.json").write_text("")
        threading.Timer(0.15, self.write).start()
        self.assertTrue(self.reader.public_status()["online"])

    def test_website(self):
        self.write()
        server = ThreadingHTTPServer(("127.0.0.1", 0), web_server.make_handler(self.reader))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(url + "/api/status") as response:
            self.assertEqual(json.load(response), {"online": True, "players": {"count": 1, "max": 8}})
        with urllib.request.urlopen(url) as response:
            self.assertIn(b"Server status", response.read())
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(url + "/config.json")

    def test_discord_text(self):
        try:
            import discord_bot
        except ImportError:
            self.skipTest("discord.py is not installed")
        self.assertEqual(discord_bot.message_text({"online": True, "players": PLAYERS}),
                         "🟢 Server is online\nplayers.count: 1\nplayers.max: 8\nplayers.list: a\\_b · 1")
        self.assertEqual(discord_bot.message_text({"online": True, "weather": None}), "🟢 Server is online\nweather: none")
        self.assertEqual(discord_bot.message_text({"online": False}), "🔴 Server is offline")
        discord_bot.StatusBot  # The class must at least load.


if __name__ == "__main__":
    unittest.main()
