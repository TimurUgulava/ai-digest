# AI Digest

Daily AI/ML Telegram channel digest. Reads posts via Telethon, summarizes with Claude CLI, optionally sends to Telegram.

## Quick Start

```bash
# 1. Clone and install
git clone <repo-url> ai-digest && cd ai-digest
uv sync

# 2. Configure
cp .env.example .env
cp channels.example.yaml channels.yaml
# Edit .env — add your Telethon API ID/Hash
# Edit channels.yaml — add your channels

# 3. Authorize Telethon (one-time)
uv run python scripts/telethon_auth.py

# 4. Run
uv run python -m ai_digest              # yesterday's digest
uv run python -m ai_digest --date 2026-03-29  # specific date
uv run python -m ai_digest --no-send    # save only, don't send to Telegram
```

## Requirements

- Python 3.12+
- [Claude CLI](https://docs.anthropic.com/en/docs/claude-cli) installed and authenticated
- Telegram API credentials from [my.telegram.org](https://my.telegram.org)

## Optional: Telegram Delivery

To send digests to Telegram, install with the `telegram` extra and configure bot credentials:

```bash
uv sync --extra telegram
```

Add to `.env`:
```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## Deployment (systemd)

```bash
# Copy and edit service/timer files
sudo cp deploy/ai-digest.service /etc/systemd/system/
sudo cp deploy/ai-digest.timer /etc/systemd/system/
# Edit: replace YOUR_USER with your username
sudo systemctl daemon-reload
sudo systemctl enable --now ai-digest.timer
```

## Configuration

| Env Variable | Required | Default | Description |
|---|---|---|---|
| `TELETHON_API_ID` | yes | — | Telegram API ID |
| `TELETHON_API_HASH` | yes | — | Telegram API Hash |
| `DIGEST_MODEL` | no | `haiku` | Claude model |
| `OUTPUT_DIR` | no | `./output` | Where to save digests |
| `CHANNELS_PATH` | no | `./channels.yaml` | Channels config path |
| `SESSION_PATH` | no | `./data/telethon` | Telethon session path |
| `TELEGRAM_BOT_TOKEN` | no | — | Bot token (for sending) |
| `TELEGRAM_CHAT_ID` | no | — | Chat ID (for sending) |
