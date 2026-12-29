"""Tests the HTTP API. Usage: python3 tests/test_api.py"""
import contextlib
import http.client
import io
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1] / "api"))
import reader as reader_module
import server as server_module

PLAYERS = {"count": 1, "max": 8, "list": [{"username": "a_b", "x": 1}]}
COUNTS = {"players": {"count": 1, "max": 8}}


class ApiTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.config = self.folder / "config.json"
        self.log = io.StringIO()
        redirect = contextlib.redirect_stderr(self.log)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        interval = mock.patch.object(reader_module, "MIN_READ_INTERVAL_SECONDS", 0)
        interval.start()
        self.addCleanup(interval.stop)
        self.configure()
        self.reader = reader_module.StatusReader(self.config)

    def configure(self, **changes):
        self.config.write_text(json.dumps({"folder": ".", **changes}))

    def write(self, age=0, interval=5, end_offset=0, name="status.json", data=None):
        begin = int((time.time() - age) * 1000)
        self.folder.joinpath(name).write_text(json.dumps({
            "begin": begin, "intervalSeconds": interval,
            "data": data or {"players": PLAYERS}, "end": begin + end_offset}))
        return begin

    def serve(self):
        server = server_module.Server(("127.0.0.1", 0), server_module.make_handler(self.reader))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        return server.server_port

    def request(self, port, path, method="GET"):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request(method, path)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def test_default_shows_counts_only(self):
        begin = self.write()
        self.write(name="server.json", data={"settings": {"Seed": "s"}})
        self.assertEqual(self.reader.status(), {"online": True, "updatedAt": begin, "data": COUNTS})
        self.assertEqual(self.reader.server()["data"], {})

    def test_show_applies_at_once(self):
        self.write()
        self.write(name="server.json", data={"publicName": "N", "sandbox": {"Zombies": 4, "ZombieLore.Speed": 2}})
        self.reader.status()
        self.configure(show_status=["players.list.username", "missing.field"],
                       show_server=["publicName", "sandbox.ZombieLore.Speed"])
        self.assertEqual(self.reader.status()["data"], {"players": {"list": [{"username": "a_b"}]}})
        self.assertEqual(self.reader.server()["data"], {"publicName": "N", "sandbox": {"ZombieLore.Speed": 2}})

    def test_group_and_field(self):
        self.assertEqual(reader_module.pick({"a": {"b": 1, "c": 2}}, ["a", "a.b"]), {"a": {"b": 1, "c": 2}})
        self.assertEqual(reader_module.pick({"ab": 1, "a": {"b": 2}}, ["a.b"]), {"a": {"b": 2}})

    def test_hidden_players(self):
        everyone = [{"username": "user", "admin": False, "invisible": False},
                    {"username": "admin", "admin": True, "invisible": False},
                    {"username": "ghost", "admin": True, "invisible": True},
                    {"username": "made_invisible", "admin": False, "invisible": True}]
        self.write(data={"players": {"count": 4, "max": 8, "list": everyone}})
        for hide, names in [([], ["user", "admin", "ghost", "made_invisible"]), (["invisible"], ["user", "admin"]),
                            (["admins"], ["user", "made_invisible"]), (["admins", "invisible"], ["user"])]:
            with self.subTest(hide=hide):
                self.configure(hide_players=hide, show_status=["players.count", "players.max", "players.list.username"])
                self.assertEqual(self.reader.status()["data"]["players"], {
                    "count": len(names), "max": 8, "list": [{"username": name} for name in names]})

    def test_bad_hide_players(self):
        for value in ["admins", ["admin"], [1], None]:
            with self.subTest(value=value):
                self.configure(hide_players=value)
                self.assertRaisesRegex(ValueError, "hide_players", reader_module.load_config, self.config)

    def test_hides_everyone_if_the_mod_does_not_say(self):
        self.write()
        self.configure(hide_players=["admins"])
        self.assertEqual(self.reader.status()["data"], {"players": {"count": 0, "max": 8}})

    def test_weather_not_ready(self):
        self.write(data={"players": PLAYERS, "weather": None})
        self.configure(show_status=["weather.temperature"])
        self.assertEqual(self.reader.status()["data"], {"weather": None})

    def test_offline(self):
        self.assertEqual(self.reader.status(), {"online": False, "updatedAt": None, "data": {}})
        for age, interval, limit, online in [
                (25, 5, None, True), (35, 5, None, False), (100, 60, None, True), (200, 60, None, False),
                (15, 5, 10, False), (100, 5, 120, True)]:
            with self.subTest(age=age, interval=interval, limit=limit):
                self.configure(offline_after_seconds=limit)
                begin = self.write(age, interval)
                self.assertEqual(self.reader.status(),
                                 {"online": online, "updatedAt": begin, "data": COUNTS if online else {}})

    def test_server_keeps_data_while_offline(self):
        self.configure(show_server=["publicName"])
        self.write(age=100)
        self.write(name="server.json", data={"publicName": "N"})
        result = self.reader.server()
        self.assertEqual((result["online"], result["data"]), (False, {"publicName": "N"}))

    def test_bad_reads_keep_last_good(self):
        self.write()
        good = self.reader.status()
        for text in ["", '{"begin":1,"da', "[]", "{}"]:
            self.folder.joinpath("status.json").write_text(text)
            self.assertEqual(self.reader.status(), good)
        self.write(end_offset=1, data={"players": {"count": 99, "max": 99}})
        self.assertEqual(self.reader.status(), good)

    def test_never_mixes_versions(self):
        """Write as the game does: empty the file, then fill it in pieces."""
        self.configure(show_status=["n", "pad"])
        path, stop = self.folder / "status.json", threading.Event()

        def write_all():
            n = 0
            while not stop.is_set():
                n += 1
                begin = int(time.time() * 1000) * 1000 + n % 1000
                text = json.dumps({"begin": begin, "intervalSeconds": 5,
                                   "data": {"n": n, "pad": [n] * 4000}, "end": begin})
                with open(path, "w", buffering=1) as file:
                    for start in range(0, len(text), 8192):
                        file.write(text[start:start + 8192])
                        file.flush()
                time.sleep(0.002)

        writer = threading.Thread(target=write_all)
        writer.start()
        seen = set()
        try:
            end = time.monotonic() + 2
            while time.monotonic() < end:
                data = self.reader.status()["data"]
                if data:
                    self.assertEqual(set(data["pad"]), {data["n"]})
                    seen.add(data["n"])
        finally:
            stop.set()
            writer.join()
        self.assertGreater(len(seen), 10)

    def test_bad_config(self):
        self.write()
        good = self.reader.status()
        for text in ["{", "[]", '{"folder": ".", "shw": []}', '{"folder": ".", "show_status": "players"}',
                     '{"folder": ".", "offline_after_seconds": 0}', '{"show_status": []}', '{"folder": ".", "port": "80"}']:
            with self.subTest(text=text):
                self.config.write_text(text)
                self.assertEqual(self.reader.status(), good)
                with self.assertRaises(ValueError):
                    reader_module.StatusReader(self.config)
        self.assertIn("Still using the previous one", self.log.getvalue())

    def test_example_config(self):
        example = Path(__file__).parents[1] / "api" / "config.example.json"
        self.assertEqual(json.loads(example.read_text()).keys(), reader_module.DEFAULTS.keys())
        self.assertTrue(Path(reader_module.load_config(example)["web_folder"], "index.html").is_file())

    def test_many_requests_read_once(self):
        self.write()
        port = self.serve()
        with mock.patch.object(reader_module, "MIN_READ_INTERVAL_SECONDS", 60), \
                mock.patch.object(reader_module.json, "loads", wraps=json.loads) as loads:
            results = []
            threads = [threading.Thread(target=lambda: results.append(self.request(port, "/api/v1/status")[0]))
                       for _ in range(50)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(results, [200] * 50)
            self.assertLessEqual(loads.call_count, 2)  # The config and one file.

    def test_http(self):
        self.write()
        port = self.serve()
        code, headers, body = self.request(port, "/api/v1/status?x=1")
        self.assertEqual((code, headers["Content-Type"], json.loads(body)["data"]), (200, "application/json", COUNTS))
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(self.request(port, "/healthz")[0], 200)
        self.assertEqual(self.request(port, "/api/v1/server")[0], 200)
        code, headers, body = self.request(port, "/api/v1/status", "HEAD")
        self.assertEqual((code, body), (200, b""))
        self.assertGreater(int(headers["Content-Length"]), 0)
        for path in ["/", "/config.json", "/api/v1/other", "/status.json"]:
            self.assertEqual(self.request(port, path)[0], 404)
        self.assertEqual(self.request(port, "/api/v1/status", "POST")[0], 501)
        self.configure(allowed_origin="*")
        self.reader.status()
        self.assertEqual(self.request(port, "/api/v1/status")[1]["Access-Control-Allow-Origin"], "*")

    def test_website(self):
        web = self.folder / "web"
        web.mkdir()
        web.joinpath("index.html").write_text("page")
        web.joinpath("a.css").write_text("style")
        web.joinpath("link").symlink_to(self.config)
        self.configure(web_folder="web")
        self.reader.status()
        port = self.serve()
        self.assertEqual(self.request(port, "/")[2], b"page")
        code, headers, body = self.request(port, "/a.css")
        self.assertEqual((code, headers["Content-Type"], body), (200, "text/css; charset=utf-8", b"style"))
        for path in ["/../config.json", "/%2e%2e/config.json", "/..%2fconfig.json", "//config.json",
                     "/link", "/%00", "/missing", "/%2fetc/passwd"]:
            with self.subTest(path=path):
                self.assertEqual(self.request(port, path)[0], 404)


if __name__ == "__main__":
    unittest.main()
