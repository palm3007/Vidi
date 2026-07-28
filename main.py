import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode

from config import (
    CLEANUP_INTERVAL_MINUTES,
    DOWNLOAD_DIR,
    FILE_MAX_AGE_MINUTES,
    LOCAL_BOT_API_HOST,
    LOCAL_BOT_API_PORT,
    USE_LOCAL_BOT_API,
)
from handlers import download, start
from services.cleanup import periodic_cleanup, wipe_dir
from services.local_api_server import LocalApiServer, LocalApiServerError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    from config import BOT_TOKEN  # noqa: F401  (падает с понятной ошибкой, если токен не задан)

    wipe_dir(DOWNLOAD_DIR)  # чистый старт — вдруг остались файлы после падения в прошлый раз

    local_server = LocalApiServer() if USE_LOCAL_BOT_API else None
    session = None

    try:
        if local_server:
            # Поднимаем сервер ДО создания Bot — если он не стартует,
            # бот вообще не запустится, а не будет молча стучаться в пустоту
            local_server.start()
            base_url = f"http://{LOCAL_BOT_API_HOST}:{LOCAL_BOT_API_PORT}"
            api_server = TelegramAPIServer.from_base(base_url, is_local=True)
            session = AiohttpSession(api=api_server)
            logger.info("Работаю через Local Bot API Server: %s", base_url)

        bot = Bot(
            token=BOT_TOKEN,
            session=session,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dp = Dispatcher()

        dp.include_router(start.router)
        dp.include_router(download.router)

        asyncio.create_task(
            periodic_cleanup(DOWNLOAD_DIR, FILE_MAX_AGE_MINUTES, CLEANUP_INTERVAL_MINUTES)
        )

        logger.info("Бот запущен, папка загрузок: %s", DOWNLOAD_DIR)
        # handle_signals=True (по умолчанию) — aiogram сам перехватывает
        # SIGINT/SIGTERM и аккуратно завершает polling, поэтому finally
        # ниже гарантированно отработает и при Ctrl+C, и при остановке
        # через launchd/systemd
        await dp.start_polling(bot)
    except LocalApiServerError as e:
        logger.error("Не удалось поднять Local Bot API Server: %s", e)
        raise
    finally:
        if local_server:
            local_server.stop()


if __name__ == "__main__":
    asyncio.run(main())
