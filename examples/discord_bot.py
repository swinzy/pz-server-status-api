"""Example Discord bot. It keeps one message in a channel up to date with what
the HTTP API makes public. See README.md for the settings.
"""
import asyncio
import json
import os
import sys
import urllib.request

import discord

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
    title = "🟢 Server is online" if status["online"] else "🔴 Server is offline"
    return "\n".join([title, *lines(status["data"])])[:MESSAGE_LIMIT]


def fetch_status(api_url):
    with urllib.request.urlopen(f"{api_url}/api/v1/status", timeout=10) as response:
        return json.load(response)


class StatusBot(discord.Client):
    def __init__(self, api_url, channel_id, update_seconds):
        super().__init__(intents=discord.Intents.default(), allowed_mentions=discord.AllowedMentions.none())
        self.api_url = api_url
        self.channel_id = channel_id
        self.update_seconds = update_seconds

    async def setup_hook(self):
        self.updates = asyncio.create_task(self.keep_updated())

    async def keep_updated(self):
        await self.wait_until_ready()
        channel = await self.fetch_channel(self.channel_id)
        message = None
        async for old in channel.history(limit=50):
            if old.author == self.user:
                message = old
                break
        shown = None
        while True:
            try:
                text = message_text(await asyncio.to_thread(fetch_status, self.api_url))
                if message is None:
                    message = await channel.send(text)
                elif text != shown:
                    await message.edit(content=text)
                shown = text
            except discord.NotFound:
                message = None  # Someone deleted it: send a new one next time.
            except (discord.HTTPException, OSError, ValueError) as error:
                print(f"Update failed: {error}", file=sys.stderr)
            await asyncio.sleep(self.update_seconds)


if __name__ == "__main__":
    bot = StatusBot(
        os.environ.get("API_URL", "http://127.0.0.1:8080").rstrip("/"),
        int(os.environ["DISCORD_CHANNEL_ID"]),
        int(os.environ.get("UPDATE_SECONDS", "60")),
    )
    bot.run(os.environ["DISCORD_TOKEN"])
