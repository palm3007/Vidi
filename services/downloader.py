import asyncio
import logging
import re
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Literal, Optional

import requests
import yt_dlp

from config import COOKIES_FILE, DOWNLOAD_DIR, MAX_FILE_SIZE_BYTES, MIN_FREE_DISK_MB

logger = logging.getLogger(__name__)

IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "gif"}


class NotEnoughDiskSpace(Exception):
    pass


class DownloadFailed(Exception):
    pass


@dataclass
class MediaItem:
    path: Path
    kind: Literal["video", "photo"]


@dataclass
class DownloadResult:
    items: List[MediaItem] = field(default_factory=list)
    title: str = ""


def _free_disk_mb() -> float:
    return shutil.disk_usage(DOWNLOAD_DIR).free / (1024 * 1024)


def _check_disk_space() -> None:
    free_mb = _free_disk_mb()
    if free_mb < MIN_FREE_DISK_MB:
        raise NotEnoughDiskSpace(f"свободно всего {free_mb:.0f}MB на диске, загрузку отменил")


def _progress_hook(d: dict) -> None:
    # Подстраховка: если место кончается прямо во время скачивания —
    # прерываем, а не ждём, пока диск забьётся под ноль.
    if d.get("status") == "downloading" and _free_disk_mb() < MIN_FREE_DISK_MB:
        raise NotEnoughDiskSpace("место на диске закончилось во время загрузки — прервал")


def _make_opts(uid: str, max_height: Optional[int]) -> dict:
    fmt = "bestvideo+bestaudio/best"
    if max_height:
        fmt = f"bestvideo[height<={max_height}]+bestaudio/best[height<={max_height}]"

    opts = {
        "format": fmt,
        "outtmpl": str(DOWNLOAD_DIR / f"{uid}_%(id)s.%(ext)s"),
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "restrictfilenames": True,
        "retries": 3,
        "socket_timeout": 30,
        "progress_hooks": [_progress_hook],
    }
    if COOKIES_FILE:
        opts["cookiefile"] = COOKIES_FILE
    return opts


def _collect_paths(info: dict, ydl: "yt_dlp.YoutubeDL") -> List[Path]:
    paths: List[Path] = []
    requested = info.get("requested_downloads")
    if requested:
        for r in requested:
            fp = r.get("filepath") or r.get("_filename")
            if fp and Path(fp).exists():
                paths.append(Path(fp))

    if not paths:
        fp = Path(ydl.prepare_filename(info))
        if fp.exists():
            paths.append(fp)
        else:
            mp4_guess = fp.with_suffix(".mp4")
            if mp4_guess.exists():
                paths.append(mp4_guess)

    return paths


def _run_yt_dlp(url: str, max_height: Optional[int] = None) -> DownloadResult:
    uid = uuid.uuid4().hex[:8]
    opts = _make_opts(uid, max_height)

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if info is None:
            raise DownloadFailed("yt-dlp не вернул информацию о ссылке")

        paths = _collect_paths(info, ydl)
        if not paths:
            raise DownloadFailed("файл не найден после загрузки")

        items = [
            MediaItem(
                path=p,
                kind="photo" if p.suffix.lstrip(".").lower() in IMAGE_EXTS else "video",
            )
            for p in paths
        ]
        return DownloadResult(items=items, title=info.get("title") or "")


def _pinterest_fallback(url: str) -> DownloadResult:
    """Фолбэк на случай, если yt-dlp не справился: тянем HTML страницы пина
    и поднимаем разрешение картинки до /originals/ — это максимальный
    размер, который Pinterest вообще отдаёт по этому пину."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    }
    resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
    resp.raise_for_status()

    matches = re.findall(
        r'https://i\.pinimg\.com/(?:\d+x\d*|originals)/[^\s"\'\\]+?\.(?:jpg|jpeg|png|webp)',
        resp.text,
    )
    if not matches:
        raise DownloadFailed("не нашёл картинку на странице Pinterest")

    best_url = re.sub(r"/\d+x\d*/", "/originals/", matches[0])
    ext = best_url.rsplit(".", 1)[-1]
    uid = uuid.uuid4().hex[:8]
    out_path = DOWNLOAD_DIR / f"{uid}_pinterest.{ext}"

    img = requests.get(best_url, headers=headers, timeout=20, stream=True)
    img.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in img.iter_content(65536):
            f.write(chunk)

    return DownloadResult(items=[MediaItem(path=out_path, kind="photo")], title="Pinterest")


async def _download(url: str, platform: str, max_height: Optional[int] = None) -> DownloadResult:
    _check_disk_space()
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(None, _run_yt_dlp, url, max_height)
    except NotEnoughDiskSpace:
        raise
    except Exception as e:
        if platform == "pinterest":
            logger.info("yt-dlp не справился с Pinterest (%s), пробую фолбэк", e)
            return await loop.run_in_executor(None, _pinterest_fallback, url)
        raise DownloadFailed(str(e)) from e


async def download_with_size_fallback(url: str, platform: str) -> DownloadResult:
    result = await _download(url, platform)

    total = sum(item.path.stat().st_size for item in result.items if item.path.exists())
    only_photos = all(item.kind == "photo" for item in result.items)

    if total <= MAX_FILE_SIZE_BYTES or only_photos:
        return result

    logger.info("Файл весит %d байт — больше лимита Telegram, качаю в 720p", total)
    for item in result.items:
        item.path.unlink(missing_ok=True)

    downgraded = await _download(url, platform, max_height=720)
    note = "\n\n⚠️ Понижено до 720p — лимит Telegram Bot API для ботов 50MB"
    downgraded.title = (downgraded.title or "") + note
    return downgraded
