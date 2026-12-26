# Server Status API

A Project Zomboid (Build 42.23.0 or newer) mod for dedicated servers. It writes
the state of the server to JSON files, so your own website, bot or other
program can show it: in-game time, weather, players, mods and settings.

The mod does not open a network port, because the game gives mods no way to do
that. It exports everything except passwords and other credentials; your
program decides what to show.

- [File format](docs/format.md): where the files are, every field, and how to
  read them safely
- [Examples](examples/README.md): a website and a Discord bot

**Do not put the files on the internet as they are.** They include the position
of every player.

## Installing

Add the mod to the server's `Mods` and `WorkshopItems` options. Players need the
mod too: the game refuses to connect a player who does not have every mod of the
server, although this one does nothing on their side.

## Settings

Two sandbox options set how often the files are written: 5 seconds for the
status and 60 seconds for the mods and settings by default. Changes apply
without a restart.

## Tests

```bash
luajit tests/json.lua
python3 tests/test_examples.py
```
