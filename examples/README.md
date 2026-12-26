# Example Discord bot

Keeps one message in a channel up to date with what the [HTTP API](../api/README.md)
makes public. To show more, change `show_status` in the config of the API.

The bot needs the permissions View Channel, Send Messages and Read Message
History in the channel. Its settings are environment variables:

| Variable | Meaning |
|---|---|
| `DISCORD_TOKEN` | Token of the bot |
| `DISCORD_CHANNEL_ID` | The channel |
| `API_URL` | Default: `http://127.0.0.1:8080` |
| `UPDATE_SECONDS` | How often to update the message. Default: 60 |

```bash
pip install -r requirements.txt
DISCORD_TOKEN=... DISCORD_CHANNEL_ID=... python3 discord_bot.py
```
