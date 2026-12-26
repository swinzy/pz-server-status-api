# Examples

A website and a Discord bot that read the mod's files. Both show only whether
the server is online and how many players there are, until you choose more.
They run on the machine that runs the game server, as an account that can read
its files, with Python 3.10 or later.

Copy `config.example.json` to `config.json` and set `folder` to the folder that
holds `status.json`.

| Key | Meaning |
|---|---|
| `offline_after_seconds` | The server counts as offline when `status.json` is older than this. `null`: 30 seconds, or 3 times the update interval if that is longer |
| `show` | Fields to show, from [format.md](../docs/format.md), such as `time`, `weather.temperature` or `players.list.username`. Fields of `server.json` start with `server.`, such as `server.publicName` |
| `web` | Address and port of the website. `127.0.0.1` is reachable from the same machine only |
| `discord` | Channel ID, and how often the message is updated |

`folder`, `offline_after_seconds` and `show` apply without a restart. A group
name shows everything in it: `players` includes the position of every player.

```bash
python3 web_server.py config.json

pip install -r requirements.txt
DISCORD_TOKEN=... python3 discord_bot.py config.json
```

For a public website, put a reverse proxy with HTTPS in front.
