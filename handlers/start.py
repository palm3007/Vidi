from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

router = Router()

HELP_TEXT = (
    "Привет, это Vidi! Пришли ссылку на видео или фото — скачаю в лучшем "
    "доступном качестве.\n\n"
    "Поддерживаю: YouTube, TikTok, Twitter/X, Facebook, Instagram, Pinterest.\n\n"
    "Просто кинь ссылку сообщением."
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(HELP_TEXT)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
