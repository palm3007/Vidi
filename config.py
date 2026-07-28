import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не задан. Пропиши его в .env (см. .env.example)")

BASE_DIR = Path(__file__).resolve().parent

DOWNLOAD_DIR = BASE_DIR / os.getenv("DOWNLOAD_DIR", "downloads")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Лимит Telegram Bot API на файлы от ботов (обычный cloud-сервер) — 50MB.
# Если поднимешь свой Local Bot API Server — можно смело увеличивать до 2000.
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Сколько загрузок могут идти параллельно — ограничивает пиковую нагрузку
# на диск и CPU, если несколько человек одновременно кинут ссылки.
MAX_CONCURRENT_DOWNLOADS = int(os.getenv("MAX_CONCURRENT_DOWNLOADS", "3"))

# Фоновая чистка "осиротевших" файлов (например, после падения бота)
CLEANUP_INTERVAL_MINUTES = int(os.getenv("CLEANUP_INTERVAL_MINUTES", "10"))
FILE_MAX_AGE_MINUTES = int(os.getenv("FILE_MAX_AGE_MINUTES", "15"))

# Если свободного места на диске меньше этого порога — новая загрузка
# не начнётся, а текущая прервётся, если место кончится по пути.
MIN_FREE_DISK_MB = int(os.getenv("MIN_FREE_DISK_MB", "500"))

# Путь к cookies.txt (экспортированному из браузера) — нужен для приватных
# постов в Facebook/Instagram. Необязательно, можно оставить пустым.
COOKIES_FILE = os.getenv("COOKIES_FILE", "").strip() or None

# True — видео шлётся как файл-документ (аналогично фото).
# False — как обычное видео-сообщение с плеером и стримингом.
# На качество это не влияет (Telegram не пережимает видео ни в том,
# ни в другом случае, в отличие от фото) — чисто вопрос того, как
# оно показывается и сохраняется в Telegram.
SEND_VIDEO_AS_DOCUMENT = os.getenv("SEND_VIDEO_AS_DOCUMENT", "true").lower() == "true"

# --- Local Bot API Server ---
# Свой сервер вместо облачного api.telegram.org снимает лимит в 50MB
# (даёт до 2000MB). Бот сам поднимает его при старте и гасит при
# остановке — см. services/local_api_server.py. Бинарник telegram-bot-api
# нужно собрать заранее (см. INSTALL.md), Homebrew-формулы под него нет.
USE_LOCAL_BOT_API = os.getenv("USE_LOCAL_BOT_API", "false").lower() == "true"

# api_id и api_hash — не путать с BOT_TOKEN. Получаются на
# https://my.telegram.org/apps (обычная учётная запись Telegram, не бот).
TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID", "").strip()
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH", "").strip()

LOCAL_BOT_API_BINARY = os.getenv("LOCAL_BOT_API_BINARY", "telegram-bot-api")
LOCAL_BOT_API_HOST = os.getenv("LOCAL_BOT_API_HOST", "127.0.0.1")
LOCAL_BOT_API_PORT = int(os.getenv("LOCAL_BOT_API_PORT", "8081"))
LOCAL_BOT_API_DIR = BASE_DIR / os.getenv("LOCAL_BOT_API_DIR", "bot_api_data")

if USE_LOCAL_BOT_API and not (TELEGRAM_API_ID and TELEGRAM_API_HASH):
    raise RuntimeError(
        "USE_LOCAL_BOT_API=true, но не заданы TELEGRAM_API_ID / TELEGRAM_API_HASH "
        "в .env (получить: https://my.telegram.org/apps)"
    )
