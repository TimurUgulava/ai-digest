#!/usr/bin/env python
"""One-time interactive Telethon authorization. Run manually once to create session."""

import asyncio
from pathlib import Path

from ai_digest.config import get_settings

from telethon import TelegramClient


async def main() -> None:
    settings = get_settings()

    session_path = Path(settings.session_path)
    session_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Session will be saved to: {session_path}.session")
    print("You will receive a code in Telegram.")
    print()

    client = TelegramClient(str(session_path), settings.telethon_api_id, settings.telethon_api_hash)

    await client.start()  # Prompts for phone + code interactively

    me = await client.get_me()
    print(f"\nAuthorized as: {me.first_name} (@{me.username})")
    print("Session saved. You can now run: python -m ai_digest")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
