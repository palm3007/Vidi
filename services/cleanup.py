import asyncio
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)


def wipe_dir(directory: Path) -> None:
    """Полная очистка папки загрузок — вызывается при старте бота,
    на случай если в прошлый раз он упал и не убрал за собой файлы."""
    for item in directory.iterdir():
        try:
            if item.is_file():
                item.unlink()
        except OSError as e:
            logger.warning("Не удалось удалить %s: %s", item, e)


def remove_paths(*paths: Path) -> None:
    for p in paths:
        try:
            if p and p.exists():
                p.unlink()
        except OSError as e:
            logger.warning("Не удалось удалить %s: %s", p, e)


async def periodic_cleanup(directory: Path, max_age_minutes: int, interval_minutes: int) -> None:
    """Фоновая задача: раз в interval_minutes подчищает файлы старше
    max_age_minutes — подстраховка на случай падения бота посреди загрузки."""
    while True:
        await asyncio.sleep(interval_minutes * 60)
        now = time.time()
        cutoff = max_age_minutes * 60
        for item in directory.iterdir():
            try:
                if item.is_file() and (now - item.stat().st_mtime) > cutoff:
                    item.unlink()
                    logger.info("Удалён устаревший файл: %s", item.name)
            except OSError as e:
                logger.warning("Ошибка очистки %s: %s", item, e)
