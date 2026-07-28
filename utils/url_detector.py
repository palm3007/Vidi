import re
from typing import Optional

URL_RE = re.compile(r"https?://[^\s]+")

PLATFORM_PATTERNS = {
    "youtube": re.compile(r"(youtube\.com|youtu\.be)", re.IGNORECASE),
    "tiktok": re.compile(r"tiktok\.com", re.IGNORECASE),
    "twitter": re.compile(r"(twitter\.com|x\.com)", re.IGNORECASE),
    "facebook": re.compile(r"(facebook\.com|fb\.watch)", re.IGNORECASE),
    "instagram": re.compile(r"instagram\.com", re.IGNORECASE),
    "pinterest": re.compile(r"(pinterest\.[a-z.]+|pin\.it)", re.IGNORECASE),
}

_TRAILING_JUNK = '.,!?;:)»"\''


def extract_url(text: Optional[str]) -> Optional[str]:
    """Достаёт первую ссылку из текста сообщения, отрезая случайную
    пунктуацию в конце (точки, запятые, скобки — если ссылку просто
    вставили в середину предложения)."""
    if not text:
        return None
    match = URL_RE.search(text)
    if not match:
        return None
    return match.group(0).rstrip(_TRAILING_JUNK)


def detect_platform(url: str) -> Optional[str]:
    for name, pattern in PLATFORM_PATTERNS.items():
        if pattern.search(url):
            return name
    return None
