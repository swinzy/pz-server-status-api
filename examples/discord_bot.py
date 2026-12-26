"""Example Discord bot. Usage: DISCORD_TOKEN=... python3 discord_bot.py config.json

Keeps one message in a channel up to date with the fields chosen in the
config. It needs the permissions View Channel, Send Messages and Read Message
History in that channel.
"""
import asyncio
import os
import sys

import discord

from status_reader import StatusReader, load_config

MESSAGE_LIMIT = 2000


def lines(data, prefix=""):
    for key, value in data.items():
        name = prefix + key
        if isinstance(value, dict):
            yield from lines(value, name + ".")
            continue
        if isinstance(value, list):
            value = ", ".join(" · ".join(str(part) for part in entry.values()) for entry in value) or "none"
        if value is None:
            value = "none"
        yield f"{name}: {discord.utils.escape_markdown(str(value))}"


def message_text(status):
    data = dict(status)
    title = "🟢 Server is online" if data.pop("online") else "🔴 Server is offline"
    return "\n".join([title, *lines(data)])[:MESSAGE_LIMIT]


class StatusBot(discord.Client):
    def __init__(self, config_path):
        super().__init__(intents=discord.Intents.default(), allowed_mentions=discord.AllowedMentions.none())
        self.settings = load_config(config_path)["discord"]
        self.reader = StatusReader(config_path)

    async def setup_hook(self):
        self.updates = asyncio.create_task(self.keep_updated())

    async def keep_updated(self):
        await self.wait_until_ready()
        channel = await self.fetch_channel(self.settings["channel_id"])
        message = None
        async for old in channel.history(limit=50):
            if old.author == self.user:
                message = old
                break
        shown = None
        while True:
            try:
                text = message_text(await asyncio.to_thread(self.reader.public_status))
                if message is None:
                    message = await channel.send(text)
                elif text != shown:
                    await message.edit(content=text)
                shown = text
            except discord.NotFound:
                message = None  # Someone deleted it: send a new one next time.
            except (discord.HTTPException, OSError, ValueError) as error:
                print(f"Update failed: {error}", file=sys.stderr)
            await asyncio.sleep(self.settings["update_seconds"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    StatusBot(sys.argv[1]).run(os.environ["DISCORD_TOKEN"])
