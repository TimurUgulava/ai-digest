"""Entry point: python -m ai_digest [--date YYYY-MM-DD] [--no-send]."""

import argparse
import asyncio
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from ai_digest.channels import ChannelReader
from ai_digest.config import get_settings
from ai_digest.digest import DigestGenerator, load_channels

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate daily AI channel digest")
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Date to collect posts for (YYYY-MM-DD). Defaults to yesterday.",
    )
    parser.add_argument(
        "--no-send",
        action="store_true",
        help="Only generate and save digest, don't send to Telegram.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    settings = get_settings()

    # Resolve target date
    if args.date:
        target_date = date.fromisoformat(args.date)
    else:
        target_date = date.today() - timedelta(days=1)
    date_str = target_date.isoformat()

    # Load channels
    channels_path = Path(settings.channels_path)
    if not channels_path.exists():
        logger.error("Channels config not found: %s", channels_path)
        sys.exit(1)

    channels = load_channels(str(channels_path))
    if not channels:
        logger.warning("No channels configured in %s", channels_path)
        sys.exit(1)

    logger.info("Reading %d channels for %s...", len(channels), date_str)

    # Collect posts via Telethon
    reader = ChannelReader(
        api_id=settings.telethon_api_id,
        api_hash=settings.telethon_api_hash,
        session_path=settings.session_path,
    )

    await reader.connect()
    try:
        posts = await reader.get_yesterday_posts(channels)
    finally:
        await reader.disconnect()

    if not posts:
        logger.info("No posts found for %s — skipping digest", date_str)
        return

    logger.info("Collected %d posts total", len(posts))

    # Generate digest via Claude CLI
    generator = DigestGenerator(working_dir=".", model=settings.digest_model)
    html = generator.summarize(posts, date_str)

    if not html:
        logger.warning("Empty digest generated — skipping")
        return

    # Save to output directory
    output_dir = Path(settings.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{date_str}.html"
    output_file.write_text(html, encoding="utf-8")
    logger.info("Digest saved: %s", output_file)

    # Send to Telegram (optional)
    if args.no_send:
        logger.info("--no-send flag set, skipping Telegram delivery")
        return

    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.info("Telegram not configured — digest saved locally only")
        return

    try:
        from aiogram import Bot
        from aiogram.client.default import DefaultBotProperties
        from aiogram.enums import ParseMode
        from aiogram.types import LinkPreviewOptions
    except ImportError:
        logger.warning("aiogram not installed. Install with: uv pip install ai-digest[telegram]")
        return

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        parts = generator.split_messages(html)
        logger.info("Sending digest in %d message(s)", len(parts))

        no_preview = LinkPreviewOptions(is_disabled=True)
        for i, part in enumerate(parts):
            try:
                await bot.send_message(chat_id=settings.telegram_chat_id, text=part, link_preview_options=no_preview)
            except Exception:
                await bot.send_message(chat_id=settings.telegram_chat_id, text=part, parse_mode=None, link_preview_options=no_preview)

            if i < len(parts) - 1:
                await asyncio.sleep(0.5)

        logger.info("Digest sent to chat %s", settings.telegram_chat_id)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
