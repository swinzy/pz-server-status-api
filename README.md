# Server Status API

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.uk.md">Українська</a>
</p>

<p align="center">
  <img src="preview.png" alt="Server Status API" width="240">
</p>

<p align="center">
  <a href="https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058"><img src="https://img.shields.io/badge/Steam_Workshop-Subscribe-2a475e?style=for-the-badge" alt="Steam Workshop: Subscribe"></a>
</p>

## Show your dedicated server's status on your own website, bot or other program.

Survivors, we present: **Server Status API**, a Project Zomboid mod for dedicated servers. It writes the state of the server to JSON files that any program can read: in-game time, weather, players, mods, settings and sandbox options.

The mod does not open a network port, because the game gives mods no way to do that. It exports all it can, except for server settings that are not public, such as passwords: your program decides what to show, and can change that without a server restart.

## What is included

| Part | What it does | Workshop mod |
|---|---|---|
| Mod | Writes the JSON files on the game server | ✅ |
| [HTTP API](api/README.md) | Reads the files and offers the fields you choose over HTTP | ❌ |
| [Website](api/README.md#website) | Shows what the API offers, in English, Chinese and Ukrainian | ❌ |
| [Discord bot](examples/README.md) | Example that shows the status in a channel | ❌ |

Subscribing on the Workshop gives you the mod only. Get the other parts from this repository and run them yourself, outside the game.

> [!NOTE]
> The API and the website in this repository are our own solution. The mod does not depend on them, and you are welcome to build your own system along the same lines.

<table align="center">
  <tr>
    <td><img src="docs/images/website-day-en.png" alt="Website by day" width="400"></td>
    <td><img src="docs/images/website-rainy-night-en.png" alt="Website on a rainy night" width="400"></td>
  </tr>
  <tr>
    <td colspan="2" align="center">Example of the website, not part of the mod</td>
  </tr>
</table>

## Output

The files are in the server's data folder, `Zomboid/mod_storage/serverstatusapi/` by default:

- `status.json`: time, weather and players, every 5 seconds
- `server.json`: mods, settings and sandbox options, every 60 seconds

A shortened `status.json`:

```json
{
  "begin": 1798263540030,
  "formatVersion": 1,
  "intervalSeconds": 5,
  "data": {
    "players": {
      "count": 1,
      "max": 32,
      "list": [
        { "username": "survivor", "role": "user", "x": 10000.5, "y": 10000.5, "z": 0, "zombieKills": 12 }
      ]
    },
    "time": { "year": 1993, "month": 7, "day": 9, "hour": 9, "minute": 9, "speed": 0.25 },
    "weather": { "season": "Early Summer", "temperature": 18.114, "raining": false }
  },
  "end": 1798263540030
}
```

[File format](docs/format.md) lists every field and explains how to read the files safely and how to tell that the server is offline.

> [!WARNING]
> Do not put these files on the internet as they are. They include the position of every player.

## Installing

- For Build 42 (42.23.0 or newer), dedicated servers.
- Add `ServerStatusAPI` to the server's `Mods` option and `3863465058` to `WorkshopItems`.
- Players need the mod too: the game refuses to connect a player who does not have every mod of the server. It does nothing on their side.

## Settings

The sandbox options on the page "Server Status API" apply without a restart:

- **Status update interval** and **Server info update interval**: how often each file is written.
- **Setting overrides**: server settings to add to `server.json` or leave out, such as `WebhookAddress=exclude;Seed=exclude`. By default the mod exports all sandbox options, also those of other mods, and the settings that the game lists as public, except `WebhookAddress`. [More](docs/format.md#which-settings-are-exported)

## Development

```bash
luajit tests/json.lua
luajit tests/overrides.lua
python3 tests/test_api.py
python3 tests/test_bot.py
```

Licence: [MIT](LICENSE), except for the logo, poster and icon of the mod: [LICENSE-ARTWORK.md](LICENSE-ARTWORK.md).

The website uses the open source font [Overpass](https://github.com/RedHatOfficial/Overpass) by Delve Withrington and Thomas Jockin, made for Red Hat, under the [SIL Open Font License 1.1](web/fonts/LICENSE.md). Thank you!

---

- [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058)
- Workshop ID: `3863465058`
- Mod ID: `ServerStatusAPI`
