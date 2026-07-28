# Vidi

Telegram-бот: кидаешь ссылку — получаешь видео/фото в максимальном доступном
качестве. YouTube, TikTok, Twitter/X, Facebook, Instagram, Pinterest.

## Как это устроено

- Качает через **yt-dlp** (YouTube/TikTok/Twitter/Facebook/Instagram) +
  отдельный фолбэк для Pinterest-картинок (поднимает разрешение до
  `/originals/` — максимум, что отдаёт сам Pinterest).
- **Не копит файлы на диске.** После отправки в Telegram файл удаляется
  сразу (`finally`), плюс фоновая задача каждые `CLEANUP_INTERVAL_MINUTES`
  минут подчищает "осиротевшие" файлы (если бот упал посреди загрузки),
  плюс проверка свободного места на диске перед стартом каждой загрузки
  и во время неё (если место кончается по пути — прерывает, а не ждёт
  забитого диска).
- Ограничение параллельных загрузок (`MAX_CONCURRENT_DOWNLOADS`, по
  умолчанию 3) — чтобы несколько ссылок одновременно не создали пиковую
  нагрузку на диск и CPU.
- Фото отправляются как `document`, а не `photo` — если отправить как
  `photo`, Telegram сам пережмёт картинку, и до "максимального качества"
  уже не дотянет.

## Установка

Для работы нужен **Python 3.12+** и **ffmpeg** (ffmpeg склеивает отдельные
потоки видео и аудио в один файл — без него не получится максимальное
качество на YouTube/TikTok).

### 1. Скачать код

Либо клонируй через git, либо скачай ZIP с GitHub и распакуй:

```bash
git clone https://github.com/palm3007/Vidi.git
cd Vidi
```

### 2. Поставить системные зависимости и собрать окружение

Команды зависят от ОС. Дальше везде считаем, что ты уже в папке `Vidi`.

**Linux (Debian / Ubuntu / Mint):**

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip ffmpeg
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fedora / RHEL:

```bash
sudo dnf install python3 python3-pip ffmpeg
```

Arch / Manjaro:

```bash
sudo pacman -S python python-pip ffmpeg
```

**Windows 10 / 11:**

Сначала поставь Python и ffmpeg. Удобнее всего через winget в PowerShell
(запусти **от имени администратора**):

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Либо вручную: установи Python 3.12+ с `python.org` (при установке
обязательно поставь галочку **«Add Python to PATH»**) и распакуй ffmpeg
с `ffmpeg.org`, добавив путь к папке `bin` в системную переменную `PATH`.
После этого **перезапусти терминал**, чтобы изменения вступили в силу.

Дальше — в `cmd` или PowerShell из папки проекта:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

**macOS (Apple Silicon):**

```bash
brew install python@3.12 ffmpeg
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 3. Вписать токен бота

Впиши токен от @BotFather в `.env` → `BOT_TOKEN=...`

## Запуск

Активируй виртуальное окружение (если ещё не активировано) и запусти бота:

```bash
# Linux / macOS
source venv/bin/activate
python main.py
```

```powershell
# Windows
venv\Scripts\activate
python main.py
```

В терминале должна появиться строка вида:

```
... | INFO | __main__ | Бот запущен, папка загрузок: .../downloads
```

Открой чат со своим ботом, отправь `/start`, затем кинь ссылку на видео
с YouTube/TikTok/Twitter — через несколько секунд придёт файл.
Остановить бота — `Ctrl+C` в терминале.

## Лимит Telegram на размер файла

Обычный (облачный) Bot API принимает от ботов файлы **до 50 МБ**. Если
видео в максимальном качестве весит больше — бот сам перекачает его в
720p, чтобы уложиться в лимит, и пометит это в подписи.

Если нужно реально без ограничений (до 2 ГБ) — бот умеет сам поднимать
и гасить [Local Bot API Server](https://github.com/tdlib/telegram-bot-api)
вместе с собой (`USE_LOCAL_BOT_API=true` в `.env`). Полная инструкция —
`INSTALL.md`, глава 11 (сборка бинарника, получение `api_id`/`api_hash`,
настройка).

## Чтобы бот жил как сервис (пережил перезапуск/выход из сессии)

Пока бот запущен командой `python main.py` в открытом терминале, он
остановится при закрытии терминала или перезагрузке. Штатный способ
сделать его фоновым зависит от ОС.

**macOS — `launchd`.** В комплекте пример: `com.egor.vidi.plist.example`.

1. Скопируй его в `~/Library/LaunchAgents/com.egor.vidi.plist`
2. Замени все `/ПОЛНЫЙ/ПУТЬ/К/Vidi` на реальный путь
3. `launchctl load ~/Library/LaunchAgents/com.egor.vidi.plist`

**Linux — `systemd` (на примере Ubuntu/Debian).**

Создай `/etc/systemd/system/vidi.service`:

```ini
[Unit]
Description=Vidi Telegram bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/ПОЛНЫЙ/ПУТЬ/К/Vidi
ExecStart=/ПОЛНЫЙ/ПУТЬ/К/Vidi/venv/bin/python main.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Замени `/ПОЛНЫЙ/ПУТЬ/К/Vidi` на реальный путь (`pwd` внутри папки), затем:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vidi
```

Проверка — `systemctl status vidi`, логи — `journalctl -u vidi -f`.

**Windows** — Планировщик задач (Task Scheduler): создай задачу с
действием «Запуск программы», в качестве программы укажи
`C:\ПОЛНЫЙ\ПУТЬ\К\Vidi\venv\Scripts\python.exe`, а аргумента — `main.py`,
рабочую папку — путь к проекту; включи «Run whether user is logged on
or not». Как альтернатива — утилита [NSSM](https://nssm.cc/) для запуска
как настоящей службы.

Полный разбор (включая сборку Local Bot API Server, который снимает
лимит 50 МБ) — в `INSTALL.md`.

## Обязательно: обновляй yt-dlp

Соцсети регулярно меняют вёрстку и защиту — yt-dlp чинят под это почти
каждую неделю. Раз в 1-2 недели: `pip install -U yt-dlp`. Если бот вдруг
перестал качать с какой-то одной платформы — начинай отсюда.

## Ограничения

- **Facebook/Instagram**: приватные посты (нужен логин) не скачаются без
  cookies. Экспортируй cookies из браузера (расширение вроде
  "Get cookies.txt LOCALLY") в файл и укажи путь в `.env` →
  `COOKIES_FILE=./cookies.txt`.
- **Pinterest**: фолбэк-парсер картинок — самописный (у Pinterest нет
  official API для этого). Если Pinterest поменяет вёрстку страницы,
  этот кусок может сломаться в отличие от yt-dlp, который чинит команда
  разработчиков.
- Ссылки на плейлисты/доски/каналы не поддерживаются — только отдельные
  видео/посты/пины.
