# HTTP API

Reads the mod's files and offers what you make public over HTTP. It takes care
of files that are read while the server writes them, and of telling when the
server is offline. It needs Python 3.10 or later and no packages, and must run
where it can read the files of the game server.

## Running

Copy `config.example.json` to `config.json`, set `folder` to the folder that
holds `status.json`, and run:

```bash
python3 server.py config.json
```

Or build a container from the top folder of the repository:

```bash
podman build -t server-status-api .
podman run -p 127.0.0.1:8080:8080 \
    -v /path/to/config-folder:/config:ro \
    -v /path/to/Zomboid/mod_storage/serverstatusapi:/data:ro \
    server-status-api
```

- In the container, use `"folder": "/data"`, `"host": "0.0.0.0"` and
  `"web_folder": "/app/web"`.
- Mount the folder of the config, not the file alone. Many editors replace a
  file when they save it, and the container would keep the old one.
- The container runs as user 65534, which must be able to read the files.
- With SELinux, add `,z` to the volume options (`:ro,z`).

For a public service, put a reverse proxy with HTTPS in front.

## Config

| Key | Meaning |
|---|---|
| `folder` | Folder with the mod's files |
| `host`, `port` | Where to listen. Default: `127.0.0.1` and 8080, reachable from the same machine only |
| `offline_after_seconds` | The server counts as offline when `status.json` is older than this. `null`: 30 seconds, or 3 times the update interval if that is longer |
| `show_status` | Public fields of `status.json`. Default: `players.count` and `players.max` |
| `show_server` | Public fields of `server.json`. Default: none |
| `hide_players` | Players to leave out of the list and the count: `"invisible"`, `"admins"` or both. Default: none, `[]`. See below |
| `web_folder` | Folder with a website to serve on `/`, or `null` |
| `allowed_origin` | Value of the `Access-Control-Allow-Origin` header, for a website on another address: that address, or `*` for all. `null`: not sent |

Changes apply within a second, without a restart, except for `host` and `port`.
If the new config has an error, the API logs it and keeps the previous one.
Relative folders count from the folder of the config.

The field names are in [format.md](../docs/format.md), without `data.`. The name
of a group makes everything in it public, also fields that later versions add:

```json
"show_status": ["time", "weather", "players.count", "players.max", "players.list.username"],
"show_server": ["publicName", "gameVersion", "mods", "sandbox.Zombies", "sandbox.ZombieLore.Speed"]
```

**`players` or `players.list` makes the position of every player public.** Name
the fields you want instead, as above.

### Hiding players

- `["invisible"]` hides whoever is invisible at the moment, `["admins"]` everyone
  whose role has admin powers: of the game's own roles, `observer`, `gm`,
  `moderator` and `admin`.
- `"admins"` needs version 0.2.0 of the mod. With an older one it hides all
  players, because the files do not say who is an admin.
- Other numbers can still give a hidden player away: `time.speed` depends on how
  many players are online, and the in-game time can run on while the count is 0.

## Website

The website in `web` shows whatever the API makes public, in English, Chinese
or Ukrainian,
and leaves out the rest. To fill all of it:

```json
"show_status": ["time", "weather", "players.count", "players.max", "players.list.displayName",
                "players.list.hoursSurvived", "players.list.zombieKills", "players.list.asleep",
                "players.list.dead", "players.list.inVehicle"],
"show_server": ["publicName", "mods", "settings", "sandbox"]
```

It is plain HTML, CSS and JavaScript without a build step. Its texts are in
`web/texts.js`. To host it somewhere else, put the address of the API into the
`api-url` tag of `web/index.html`, and set `allowed_origin`.

The font is Overpass by Red Hat, under the [SIL Open Font License](../web/fonts/LICENSE.md).

## Endpoints

| Path | Content |
|---|---|
| `GET /api/v1/status` | Public fields of `status.json`. `data` is empty while the server is offline |
| `GET /api/v1/server` | Public fields of `server.json`. Keeps the last known data while the server is offline |
| `GET /healthz` | `{"ok": true}` while the API runs, whether or not the game server does |

```json
{
  "online": true,
  "updatedAt": 1798263540030,
  "data": { "players": { "count": 1, "max": 32 } }
}
```

- `updatedAt` is when the server wrote the data: Unix time in milliseconds, or
  `null` if there has never been any.
- A field that is not public, or that the mod does not export, is missing.
- The files are read at most once a second, however many requests there are.
