"""Telethon-based channel reader for daily digest."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.types import MessageService

logger = logging.getLogger(__name__)

MAX_POSTS_PER_CHANNEL = 50


@dataclass
class ChannelPost:
    channel_name: str
    message_id: int
    channel_id: int
    text: str
    date: datetime
    views: int
    url: str


class ChannelReader:
    """Reads posts from Telegram channels using Telethon User API."""

    def __init__(self, api_id: int, api_hash: str, session_path: str) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_path = session_path
        self._client: TelegramClient | None = None

    async def connect(self) -> None:
        self._client = TelegramClient(
            self.session_path, self.api_id, self.api_hash,
            lang_code="ru",
            system_lang_code="ru-RU",
        )
        await self._client.connect()
        if not await self._client.is_user_authorized():
            raise RuntimeError(
                "Telethon not authorized. Run: python scripts/telethon_auth.py"
            )
        logger.info("Telethon connected")

    async def disconnect(self) -> None:
        if self._client:
            await self._client.disconnect()
            logger.info("Telethon disconnected")

    async def get_yesterday_posts(self, channels: list[str]) -> list[ChannelPost]:
        """Collect posts from all channels published yesterday (MSK, UTC+3)."""
        if not self._client:
            raise RuntimeError("Not connected. Call connect() first.")

        msk = timezone(timedelta(hours=3))
        now_msk = datetime.now(msk)
        yesterday = (now_msk - timedelta(days=1)).date()

        # Telethon works with UTC
        day_start_utc = datetime(yesterday.year, yesterday.month, yesterday.day,
                                 tzinfo=msk).astimezone(timezone.utc)
        day_end_utc = day_start_utc + timedelta(days=1)

        all_posts: list[ChannelPost] = []

        for channel in channels:
            try:
                # Convert numeric string IDs to int for Telethon
                channel_ref: str | int = int(channel) if channel.lstrip("-").isdigit() else channel
                posts = await self._read_channel(channel_ref, day_start_utc, day_end_utc)
                all_posts.extend(posts)
                logger.info("Channel %s: %d posts", channel, len(posts))
            except FloodWaitError as e:
                logger.warning("FloodWait for %s: sleeping %ds", channel, e.seconds)
                await asyncio.sleep(e.seconds)
            except Exception:
                logger.exception("Failed to read channel %s", channel)

            await asyncio.sleep(1)  # Anti-flood between channels

        return all_posts

    async def _read_channel(
        self, channel: str | int, since: datetime, until: datetime
    ) -> list[ChannelPost]:
        posts: list[ChannelPost] = []

        entity = await self._client.get_entity(channel)  # type: ignore[union-attr]
        channel_id = entity.id
        entity_username = getattr(entity, "username", None)

        # Use username for public channels, numeric ID for private ones
        if entity_username:
            channel_name = entity_username
            def make_url(msg_id: int) -> str:
                return f"https://t.me/{entity_username}/{msg_id}"
        else:
            channel_name = getattr(entity, "title", str(channel_id))
            def make_url(msg_id: int) -> str:
                return f"https://t.me/c/{channel_id}/{msg_id}"

        async for msg in self._client.iter_messages(  # type: ignore[union-attr]
            entity, limit=MAX_POSTS_PER_CHANNEL, offset_date=until, reverse=False
        ):
            if isinstance(msg, MessageService):
                continue
            if msg.date < since:
                break
            if msg.date >= until:
                continue

            text = msg.text or getattr(msg, "caption", None) or ""
            if not text.strip():
                continue  # Skip media-only posts

            posts.append(
                ChannelPost(
                    channel_name=channel_name,
                    message_id=msg.id,
                    channel_id=channel_id,
                    text=text,
                    date=msg.date,
                    views=msg.views or 0,
                    url=make_url(msg.id),
                )
            )

        return posts
