import asyncio
import logging
from typing import Optional

from aiogram import F, Router
from aiogram.types import FSInputFile, InputMediaDocument, InputMediaPhoto, InputMediaVideo, Message

from config import MAX_CONCURRENT_DOWNLOADS, SEND_VIDEO_AS_DOCUMENT
from services.cleanup import remove_paths
from services.downloader import (
    DownloadFailed,
    DownloadResult,
    NotEnoughDiskSpace,
    download_with_size_fallback,
)
from utils.url_detector import detect_platform, extract_url

router = Router()
logger = logging.getLogger(__name__)

_semaphore = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)

_PLATFORM_NAMES = {
    "youtube": "YouTube",
    "tiktok": "TikTok",
    "twitter": "Twitter/X",
    "facebook": "Facebook",
    "instagram": "Instagram",
    "pinterest": "Pinterest",
}


@router.message(F.text)
async def handle_link(message: Message) -> None:
    url = extract_url(message.text)
    if not url:
        await message.answer("Пришли ссылку на видео или фото 🔗")
        return

    platform = detect_platform(url)
    if not platform:
        await message.answer(
            "Эту платформу пока не знаю. Поддерживаю: " + ", ".join(_PLATFORM_NAMES.values())
        )
        return

    status = await message.answer("⏳ Качаю в максимальном качестве...")

    result: Optional[DownloadResult] = None
    async with _semaphore:
        try:
            result = await download_with_size_fallback(url, platform)
            await _send_result(message, result)
            await status.delete()
        except NotEnoughDiskSpace as e:
            await status.edit_text(f"⚠️ {str(e)[:300]}")
        except DownloadFailed as e:
            logger.warning("Download failed for %s: %s", url, e)
            await status.edit_text(f"❌ Не получилось скачать: {str(e)[:300]}")
        except Exception:
            logger.exception("Unexpected error for %s", url)
            await status.edit_text("❌ Что-то пошло не так при скачивании")
        finally:
            if result:
                remove_paths(*(item.path for item in result.items))


async def _send_result(message: Message, result: DownloadResult) -> None:
    items = result.items
    caption = result.title[:1024] if result.title else None

    # Media-группа Telegram не даёт мешать document с photo/video в одном
    # альбоме. Если в результате и фото, и видео, а видео просят слать
    # не-документом — во избежание ошибки отправки всё уходит документами.
    mixed_kinds = len({item.kind for item in items}) > 1
    video_as_doc = SEND_VIDEO_AS_DOCUMENT or mixed_kinds

    if len(items) == 1:
        item = items[0]
        file = FSInputFile(item.path)
        if item.kind == "photo" or video_as_doc:
            # answer_document — Telegram не трогает содержимое файла,
            # в отличие от answer_photo, который пережимает картинку
            await message.answer_document(file, caption=caption)
        else:
            await message.answer_video(file, caption=caption, supports_streaming=True)
        return

    media = []
    for i, item in enumerate(items[:10]):
        file = FSInputFile(item.path)
        item_caption = caption if i == 0 else None
        if item.kind == "photo" or video_as_doc:
            media.append(InputMediaDocument(media=file, caption=item_caption))
        else:
            media.append(InputMediaVideo(media=file, caption=item_caption))
    await message.answer_media_group(media)
