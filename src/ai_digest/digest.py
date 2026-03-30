"""Digest generator — summarizes channel posts via Claude CLI."""

import logging
import subprocess
from datetime import date

from ai_digest.channels import ChannelPost

logger = logging.getLogger(__name__)

DIGEST_TIMEOUT = 300  # 5 minutes
MAX_TELEGRAM_MSG = 4000  # safe limit below 4096


class DigestGenerator:
    """Generates HTML digest from channel posts using Claude CLI."""

    def __init__(self, working_dir: str, model: str = "haiku") -> None:
        self.working_dir = working_dir
        self.model = model

    def summarize(self, posts: list[ChannelPost], date_str: str) -> str:
        """Call Claude CLI to produce HTML digest. Returns raw HTML string."""
        if not posts:
            return ""

        posts_text = self._format_posts(posts)

        prompt = f"""Дата дайджеста: {date_str}

Ниже — посты из Telegram-каналов по AI и нейросетям за вчера.
Сделай краткий дайджест на русском языке.

ПРАВИЛА СОДЕРЖАНИЯ:
- По каждому посту: 1-2 предложения сути, без воды
- Пропускай рекламу, розыгрыши, объявления о курсах, обрывки переписки
- Включай полезные находки, инсайты и инструменты из приватных сообществ (даже если это чат)
- Ставь ⭐ перед особо важными новостями (прорывы, релизы, исследования)

ПРАВИЛА ОФОРМЛЕНИЯ (строго):
- Первая строка всего дайджеста: 📰 <b>Дайджест · {date_str}</b>
- Между каналами разделитель на отдельной строке: ━━━━━━━━━━━━━━━━━━━━
- Каждый канал начинается с: 📡 <b>@channel_name</b>
- Каждый пост начинается с: ▸ (затем текст)
- Ссылка в конце каждого поста: <a href="URL">Читать</a>
- Между постами одного канала — пустая строка
- Отвечай ТОЛЬКО на русском
- Return ONLY raw HTML (parse_mode=HTML)
- NO markdown (no **, no ##, no ```)
- Allowed tags: <b>, <i>, <a>

ПРИМЕР СТРУКТУРЫ:
📰 <b>Дайджест · 2026-02-19</b>
━━━━━━━━━━━━━━━━━━━━
📡 <b>@channel_name</b>

▸ ⭐ Краткое описание важного поста. <a href="https://t.me/...">Читать</a>

▸ Краткое описание обычного поста. <a href="https://t.me/...">Читать</a>

━━━━━━━━━━━━━━━━━━━━
📡 <b>@other_channel</b>

▸ Краткое описание поста. <a href="https://t.me/...">Читать</a>

ПОСТЫ:
{posts_text}"""

        try:
            result = subprocess.run(
                ["claude", "--print", "--dangerously-skip-permissions", "--model", self.model, "-p", prompt],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=DIGEST_TIMEOUT,
                check=False,
            )
            if result.returncode != 0:
                logger.error("Claude digest failed: %s", result.stderr)
                return f"⚠️ Ошибка генерации дайджеста:\n<code>{result.stderr[:300]}</code>"
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            logger.error("Claude digest timed out")
            return "⚠️ Дайджест не успел сгенерироваться (таймаут 5 мин)"
        except FileNotFoundError:
            logger.error("Claude CLI not found")
            return "⚠️ Claude CLI не найден"

    def split_messages(self, html: str) -> list[str]:
        """Split HTML digest into ≤4000 char chunks on channel boundaries."""
        if len(html) <= MAX_TELEGRAM_MSG:
            return [html]

        parts: list[str] = []
        current = ""

        # Split on channel header lines (<b>@...) as natural boundaries
        lines = html.split("\n")
        for line in lines:
            # If adding this line would overflow, flush
            if len(current) + len(line) + 1 > MAX_TELEGRAM_MSG and current:
                parts.append(current.rstrip())
                current = ""
            current += line + "\n"

        if current.strip():
            parts.append(current.rstrip())

        return parts

    def _format_posts(self, posts: list[ChannelPost]) -> str:
        lines: list[str] = []
        for p in posts:
            lines.append(
                f"[{p.channel_name}] {p.url}\n{p.text[:500]}\n"
            )
        return "\n".join(lines)


def load_channels(config_path: str) -> list[str]:
    """Load channel list from YAML config."""
    import yaml  # type: ignore[import-untyped]

    with open(config_path) as f:
        data = yaml.safe_load(f)
    return [str(c) for c in data.get("channels", [])]
