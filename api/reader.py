"""Reads the files of the Server Status API mod. The format and the reasons for
the checks are in docs/format.md."""
import json
import sys
import threading
import time
from pathlib import Path

ATTEMPTS = 5
RETRY_SECONDS = 0.1
MIN_READ_INTERVAL_SECONDS = 1
MIN_OFFLINE_SECONDS = 30

DEFAULTS = {
    "folder": None,
    "host": "127.0.0.1",
    "port": 8080,
    "offline_after_seconds": None,
    "show_status": ["players.count", "players.max"],
    "show_server": [],
    "hide_players": [],
    "web_folder": None,
    "allowed_origin": None,
}

# The values of hide_players, and the field of a player that each one looks at.
HIDDEN_BY = {"invisible": "invisible", "admins": "admin"}


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def load_config(path):
    """Return the config with defaults filled in. Raises OSError or ValueError."""
    given = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(given, dict):
        raise ValueError("the config must be an object")
    unknown = sorted(given.keys() - DEFAULTS.keys())
    if unknown:
        raise ValueError(f"unknown keys: {', '.join(unknown)}")
    config = {**DEFAULTS, **given}
    if not isinstance(config["folder"], str):
        raise ValueError("folder must be a path")
    if not isinstance(config["host"], str):
        raise ValueError("host must be a string")
    if not isinstance(config["port"], int) or isinstance(config["port"], bool):
        raise ValueError("port must be a whole number")
    limit = config["offline_after_seconds"]
    if limit is not None and not (is_number(limit) and limit > 0):
        raise ValueError("offline_after_seconds must be null or a number above 0")
    for key in ("show_status", "show_server"):
        if not isinstance(config[key], list) or not all(isinstance(path, str) and path for path in config[key]):
            raise ValueError(f"{key} must be a list of field names")
    hide = config["hide_players"]
    if not isinstance(hide, list) or not all(isinstance(kind, str) and kind in HIDDEN_BY for kind in hide):
        raise ValueError(f"hide_players must be a list of: {', '.join(HIDDEN_BY)}")
    for key in ("web_folder", "allowed_origin"):
        if config[key] is not None and not isinstance(config[key], str):
            raise ValueError(f"{key} must be null or a string")
    # Relative folders count from the config file, not from where the API was started.
    base = Path(path).resolve().parent
    for key in ("folder", "web_folder"):
        if config[key] is not None:
            config[key] = str(base / config[key])
    return config


def pick(data, paths):
    """Return only the parts of data named by paths such as "players.count".
    In a list, the rest of the path applies to each entry. Names can contain
    dots themselves, as in "sandbox.ZombieLore.Speed"."""
    if isinstance(data, list):
        return [pick(entry, paths) for entry in data]
    if not isinstance(data, dict):
        return data
    result = {}
    for key, value in data.items():
        if key in paths:
            result[key] = value
            continue
        rests = [path[len(key) + 1:] for path in paths if path.startswith(key + ".")]
        if rests:
            result[key] = pick(value, rests)
    return result


def without_hidden(data, hide):
    """Leave out the players that hide_players names, also from the count."""
    if not hide:
        return data
    players = data["players"]
    # Without the field, as in files of an older mod, nobody can tell: hide.
    shown = [player for player in players["list"]
             if not any(player.get(HIDDEN_BY[kind], True) for kind in hide)]
    return {**data, "players": {**players, "list": shown, "count": len(shown)}}


class StatusReader:
    """Thread safe. Reads the config and each file at most once a second,
    however many requests there are."""

    def __init__(self, config_path):
        self.config_path = config_path
        self.config = load_config(config_path)
        self.lock = threading.Lock()
        self.last_read = {}
        self.last_good = {}
        self.problems = {}

    def _report(self, subject, problem):
        """Log a problem once, when it starts or changes."""
        if problem != self.problems.get(subject):
            self.problems[subject] = problem
            print(f"{subject}: {problem or 'working again'}", file=sys.stderr, flush=True)

    def _is_due(self, subject):
        now = time.monotonic()
        if now - self.last_read.get(subject, -MIN_READ_INTERVAL_SECONDS) < MIN_READ_INTERVAL_SECONDS:
            return False
        self.last_read[subject] = now
        return True

    def _current_config(self):
        if self._is_due("config"):
            try:
                self.config = load_config(self.config_path)
                self._report("config", None)
            except (OSError, ValueError) as error:
                self._report("config", f"{error}. Still using the previous one")
        return self.config

    def _read(self, folder, name):
        """Return the newest complete version of a file, or None."""
        path = Path(folder) / name
        if self._is_due(path):
            problem = "no complete version found"
            for attempt in range(ATTEMPTS):
                if attempt:
                    time.sleep(RETRY_SECONDS)
                try:
                    content = json.loads(path.read_text(encoding="utf-8"))
                    if content["begin"] == content["end"]:
                        self.last_good[path] = content
                        problem = None
                        break
                except OSError as error:
                    problem = error.strerror
                    break
                except (ValueError, KeyError, TypeError):
                    pass  # Read while the server was writing it.
            self._report(str(path), problem)
        return self.last_good.get(path)

    @staticmethod
    def _is_online(status, config):
        if status is None:
            return False
        limit = config["offline_after_seconds"]
        if limit is None:
            limit = max(MIN_OFFLINE_SECONDS, 3 * status["intervalSeconds"])
        return time.time() - status["begin"] / 1000 <= limit

    def status(self):
        """The public part of status.json. Without data while offline."""
        with self.lock:
            config = self._current_config()
            content = self._read(config["folder"], "status.json")
        online = self._is_online(content, config)
        return {
            "online": online,
            "updatedAt": content["begin"] if content else None,
            "data": pick(without_hidden(content["data"], config["hide_players"]), config["show_status"]) if online else {},
        }

    def server(self):
        """The public part of server.json. Keeps the last known data while offline."""
        with self.lock:
            config = self._current_config()
            status = self._read(config["folder"], "status.json")
            content = self._read(config["folder"], "server.json")
        return {
            "online": self._is_online(status, config),
            "updatedAt": content["begin"] if content else None,
            "data": pick(content["data"], config["show_server"]) if content else {},
        }
