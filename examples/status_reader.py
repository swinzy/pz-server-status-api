"""Reads the files of the Server Status API mod and picks what to show.

The format is described in docs/format.md. Python 3.10 or later, no packages.
"""
import json
import time
from pathlib import Path

ATTEMPTS = 5
RETRY_SECONDS = 0.1


def load_config(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pick(data, paths):
    """Return only the parts of data named by dotted paths, such as
    "players.count". In a list, the rest of the path applies to each entry."""
    if isinstance(data, list):
        return [pick(entry, paths) for entry in data]
    result = {}
    groups = {}
    for path in paths:
        key, _, rest = path.partition(".")
        groups.setdefault(key, []).append(rest)
    for key, rests in groups.items():
        if not isinstance(data, dict) or key not in data:
            continue
        value = data[key]
        if "" in rests or not isinstance(value, (dict, list)):
            result[key] = value
        else:
            result[key] = pick(value, rests)
    return result


class StatusReader:
    def __init__(self, config_path):
        self.config_path = config_path
        self.last_good = {}

    def _read(self, folder, name):
        """Return the newest complete version of a file, or None."""
        path = Path(folder) / name
        for attempt in range(ATTEMPTS):
            if attempt:
                time.sleep(RETRY_SECONDS)
            try:
                content = json.loads(path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                break
            except ValueError:
                continue  # Read while the server was writing it.
            if content["begin"] == content["end"]:
                self.last_good[path] = content
                break
        return self.last_good.get(path)

    def public_status(self):
        """Return {"online": bool} and, when online, the fields in "show".

        The config is read each time, so changes apply without a restart."""
        config = load_config(self.config_path)
        status = self._read(config["folder"], "status.json")
        if status is None:
            return {"online": False}
        limit = config["offline_after_seconds"]
        if limit is None:
            limit = max(30, 3 * status["intervalSeconds"])
        if time.time() - status["begin"] / 1000 > limit:
            return {"online": False}
        data = dict(status["data"])
        if any(path.split(".")[0] == "server" for path in config["show"]):
            server = self._read(config["folder"], "server.json")
            if server is not None:
                data["server"] = server["data"]
        return {"online": True, **pick(data, config["show"])}
