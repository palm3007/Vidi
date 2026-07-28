# Vidi — руководство по установке и запуску

Пошаговая инструкция: с нуля до работающего бота, который качает видео и
фото по ссылке и живёт как фоновый сервис. Инструкция кросс-платформенная
— команды для macOS, Linux и Windows собраны отдельно там, где они
отличаются (системные зависимости, активация виртуального окружения,
фоновый запуск).

---

## Глава 1. Что понадобится

| Компонент | Зачем |
|---|---|
| macOS / Linux / Windows | целевые платформы (везде есть свои команды) |
| Менеджер пакетов ОС | Homebrew (macOS), apt/dnf/pacman (Linux), winget (Windows) |
| Python 3.12+ | сам бот написан на Python |
| ffmpeg | склеивает отдельные потоки видео и аудио в один файл |
| git (опционально) | чтобы клонировать проект вместо скачивания ZIP |
| Токен от @BotFather | учётные данные твоего бота в Telegram |

На macOS удобнее всего ставить пакеты через Homebrew — если ещё не стоит,
одна команда с официального сайта `brew.sh`. На Linux и Windows
используются их штатные менеджеры (apt/dnf/pacman и winget соответственно)
— они есть по умолчанию, ставить ничего дополнительно не нужно.

---

## Глава 2. Системные зависимости

### macOS

```bash
brew install python@3.12 ffmpeg
```

### Linux

Debian / Ubuntu / Mint:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip ffmpeg git
```

Fedora / RHEL:

```bash
sudo dnf install python3 python3-pip ffmpeg git
```

Arch / Manjaro:

```bash
sudo pacman -S python python-pip ffmpeg git
```

### Windows 10 / 11

Удобнее всего через winget в PowerShell (**от имени администратора**):

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
winget install Git.Git
```

Либо вручную: установи Python 3.12+ с `python.org` (при установке
обязательно поставь галочку **«Add Python to PATH»**) и распакуй ffmpeg
с `ffmpeg.org`, добавив путь к папке `bin` в системную переменную `PATH`.
После установки **перезапусти терминал**, чтобы изменения `PATH` вступили
в силу.

### Проверка, что всё встало

```bash
python3 --version    # macOS / Linux — должно показать 3.12.x
ffmpeg -version      # должно показать версию ffmpeg
```

На Windows вместо `python3` — `python`:

```powershell
python --version
ffmpeg -version
```

**Зачем нужен именно ffmpeg.** Когда yt-dlp качает видео в максимальном
качестве, часто оказывается, что видеодорожка и аудиодорожка лежат на
сервере отдельными файлами (так устроено у YouTube для высоких
разрешений). ffmpeg сшивает их в один mp4 после скачивания. Без него
бот либо не сможет получить лучшее качество, либо упадёт с ошибкой.

---

## Глава 3. Распаковка проекта

Получить код можно двумя способами.

**Вариант А — клонировать через git** (удобнее для обновлений):

```bash
cd ~/Projects        # macOS / Linux — или любая другая папка
git clone https://github.com/palm3007/Vidi.git
cd Vidi
```

На Windows то же самое в PowerShell/cmd (папку выбери любую, например
`Documents\Projects`):

```powershell
git clone https://github.com/palm3007/Vidi.git
cd Vidi
```

**Вариант Б — скачать ZIP** и распаковать:

```bash
cd ~/Projects
unzip ~/Downloads/Vidi.zip   # macOS / Linux
cd Vidi
```

На Windows — распакуй ZIP в проводнике и открой папку в терминале.

Структура проекта:

```
Vidi/
├── main.py                 # точка входа
├── config.py                # все настройки, читает .env
├── handlers/                 # обработчики сообщений бота
│   ├── start.py               # /start, /help
│   └── download.py            # приём ссылки → скачивание → отправка
├── services/
│   ├── downloader.py           # обёртка над yt-dlp + фолбэк для Pinterest
│   └── cleanup.py               # удаление файлов после отправки
├── utils/
│   └── url_detector.py           # определение платформы по ссылке
├── requirements.txt
├── .env.example
├── build_local_bot_api.sh    # автосборка Local Bot API Server (глава 11)
├── check_setup.sh             # проверка готовности перед запуском
└── com.egor.vidi.plist.example
```

---

## Глава 4. Виртуальное окружение и зависимости

Виртуальное окружение изолирует зависимости бота от остальной системы —
чтобы `pip install` для этого проекта не конфликтовал с другими твоими
Python-проектами (например, BANANA VPN).

```bash
python3.12 -m venv venv      # macOS
python3 -m venv venv         # Linux
source venv/bin/activate     # macOS / Linux
```

```powershell
python -m venv venv          # Windows
venv\Scripts\activate        # Windows (cmd или PowerShell)
```

После активации в начале строки терминала появится `(venv)` — это
значит, что все дальнейшие команды `python` и `pip` работают внутри
изолированного окружения, а не в системном Python.

```bash
pip install -r requirements.txt
```

Внутри `requirements.txt`:

```
aiogram>=3.7.0,<4.0.0   # фреймворк для Telegram-ботов
yt-dlp                   # движок скачивания
python-dotenv>=1.0.0     # чтение настроек из .env
requests>=2.31.0         # запросы для фолбэка Pinterest
```

---

## Глава 5. Получение токена бота

1. В Telegram открой `@BotFather`
2. Команда `/newbot` (или используй уже существующего бота, если он есть)
3. Следуй инструкциям — в конце BotFather выдаст токен вида
   `123456789:AAHk...`
4. Сохрани его — он понадобится на следующем шаге

---

## Глава 6. Настройка `.env`

```bash
cp .env.example .env
```

Открой `.env` любым редактором и впиши токен:

```dotenv
BOT_TOKEN=123456789:AAHk...тот_самый_токен
```

Остальные параметры можно оставить по умолчанию для первого запуска.
Разбор, что каждый из них значит:

| Параметр | По умолчанию | Что делает |
|---|---|---|
| `MAX_FILE_SIZE_MB` | 50 | лимит Telegram Bot API на файлы от ботов |
| `MAX_CONCURRENT_DOWNLOADS` | 3 | сколько ссылок качается одновременно |
| `DOWNLOAD_DIR` | downloads | папка для временных файлов |
| `CLEANUP_INTERVAL_MINUTES` | 10 | как часто чистятся "осиротевшие" файлы |
| `FILE_MAX_AGE_MINUTES` | 15 | после какого возраста файл считается осиротевшим |
| `MIN_FREE_DISK_MB` | 500 | ниже этого порога новые загрузки не стартуют |
| `COOKIES_FILE` | пусто | путь к cookies.txt для приватных FB/Instagram-постов |
| `SEND_VIDEO_AS_DOCUMENT` | true | слать видео файлом (true) или плеером (false) |

---

## Глава 7. Первый запуск

```bash
source venv/bin/activate   # macOS / Linux — если ещё не активировано
python main.py
```

```powershell
venv\Scripts\activate      # Windows — если ещё не активировано
python main.py
```

В терминале должна появиться строка вида:

```
2026-07-27 12:00:00 | INFO | __main__ | Бот запущен, папка загрузок: /.../downloads
```

Это значит, что бот подключился к Telegram и слушает сообщения (`aiohttp`
polling). Открой чат со своим ботом в Telegram, отправь `/start`, затем
кинь любую ссылку на видео с YouTube или TikTok — если всё настроено
верно, через несколько секунд придёт файл.

Остановить бота — `Ctrl+C` в терминале.

---

## Глава 8. Как это устроено (коротко)

- Ссылка распознаётся по домену (`utils/url_detector.py`)
- Скачивание идёт через `yt-dlp` в формате "лучшее видео + лучшее аудио",
  склеенное ffmpeg-ом; для Pinterest есть отдельный запасной путь на
  случай, если yt-dlp не справился
- Если итоговый файл больше 50MB — бот автоматически перекачивает в
  720p, чтобы уложиться в лимит Telegram
- После отправки файла в чат он сразу удаляется с диска; плюс фоновая
  задача каждые 10 минут подчищает файлы, которые могли остаться после
  сбоя — так бот не забивает память на Маке при долгой работе

---

## Глава 9. Запуск как фоновый сервис (переживает перезагрузку)

Пока бот запущен командой `python main.py` в открытом терминале, он
остановится при закрытии терминала или перезагрузке. Чтобы этого не
происходило, бот оформляют как фоновый сервис — способ зависит от ОС:
`launchd` на macOS, `systemd` на Linux и Планировщик задач на Windows.

### macOS — `launchd`

**Шаг 1.** Скопируй пример конфига:

```bash
cp com.egor.vidi.plist.example ~/Library/LaunchAgents/com.egor.vidi.plist
```

**Шаг 2.** Открой скопированный файл и замени все вхождения
`/ПОЛНЫЙ/ПУТЬ/К/Vidi` на реальный абсолютный путь до
папки проекта. Узнать его можно командой:

```bash
pwd   # выполнить внутри папки Vidi
```

**Шаг 3.** Загрузи сервис:

```bash
launchctl load ~/Library/LaunchAgents/com.egor.vidi.plist
```

Теперь бот стартует автоматически при входе в систему и перезапускается,
если упадёт (`KeepAlive: true`). Логи пишутся в `bot.log` и
`bot_error.log` внутри папки проекта.

Проверить, что сервис запущен:

```bash
launchctl list | grep socialbot
```

Остановить сервис:

```bash
launchctl unload ~/Library/LaunchAgents/com.egor.vidi.plist
```

### Linux — `systemd`

**Шаг 1.** Узнай абсолютный путь до папки проекта:

```bash
pwd   # выполнить внутри папки Vidi
```

**Шаг 2.** Создай файл сервиса (нужны права root):

```bash
sudo nano /etc/systemd/system/vidi.service
```

Содержимое:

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

Замени оба `/ПОЛНЫЙ/ПУТЬ/К/Vidi` на реальный путь из шага 1.

**Шаг 3.** Включи и запусти сервис:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vidi
```

Проверить статус:

```bash
systemctl status vidi
```

Смотреть логи в реальном времени:

```bash
journalctl -u vidi -f
```

Остановить / перезапустить / отключить автозапуск:

```bash
sudo systemctl stop vidi
sudo systemctl restart vidi
sudo systemctl disable vidi
```

### Windows — Планировщик задач (Task Scheduler)

**Шаг 1.** Узнай путь до папки проекта (например, `C:\Users\Имя\Documents\Vidi`).

**Шаг 2.** Открой Task Scheduler (`taskschd.msc`) → **Create Task...**

**Шаг 3.** Настрой:

- **General**: имя `Vidi`, включи **«Run whether user is logged on or not»**
  и **«Run with highest privileges»**.
- **Triggers** → New: **«At log on»** (или «At startup», если хочется
  запуск до входа в систему).
- **Actions** → New → **«Start a program»**:
  - **Program/script**:
    `C:\ПОЛНЫЙ\ПУТЬ\К\Vidi\venv\Scripts\python.exe`
  - **Add arguments**: `main.py`
  - **Start in**: `C:\ПОЛНЫЙ\ПУТЬ\К\Vidi`
- **Conditions**: сними галочку «Start the task only if the computer is
  on AC power» (на ноутбуках иначе бот не запустится от батареи).
- **Settings**: включи **«If the task fails, restart every»** (например,
  1 минута, до 3 раз) — аналог `Restart=on-failure`.

**Шаг 4.** OK — Windows спросит пароль учётной записи (нужен для
«Run whether user is logged on or not»).

Логи бота пишутся в `bot.log` и `bot_error.log` внутри папки проекта
(то же, что и на macOS/Linux).

Управлять задачей из командной строки:

```powershell
schtasks /Run /TN Vidi       # запустить
schtasks /End /TN Vidi       # остановить
schtasks /Query /TN Vidi     # статус
```

Как альтернатива — утилита [NSSM](https://nssm.cc/), которая оборачивает
Python-процесс в настоящую Windows-службу (`nssm install vidi ...`).

---

## Глава 10. Обслуживание

**Обновление yt-dlp.** Соцсети регулярно меняют защиту от скачивания,
и yt-dlp чинят под это почти каждую неделю. Раз в 1–2 недели:

```bash
source venv/bin/activate    # macOS / Linux
pip install -U yt-dlp
```

На Windows — `venv\Scripts\activate` вместо `source venv/bin/activate`.

Если бот вдруг перестал качать с какой-то одной платформы — начинай
проверку именно отсюда.

**Cookies для приватных постов.** Facebook и Instagram иногда требуют
логин даже для формально публичного контента. Экспортируй cookies из
браузера расширением вроде "Get cookies.txt LOCALLY", укажи путь в
`.env` → `COOKIES_FILE=./cookies.txt`. Файл уже добавлен в `.gitignore`.

---

## Глава 11. Local Bot API Server — снимаем лимит в 50MB

Обычный (облачный) Bot API принимает от ботов файлы только до 50MB.
Свой собственный Bot API сервер снимает это ограничение — до 2000MB
(2GB) на файл. Бот умеет сам поднимать и гасить этот сервер вместе с
собой, но сам бинарник нужно один раз собрать — готовой Homebrew-формулы
под него нет.

### 11.1. Получить api_id и api_hash

Это не токен бота, а данные обычного Telegram-приложения:

1. Зайди на `https://my.telegram.org/apps` под своим обычным аккаунтом
2. Заполни форму создания приложения (название и описание — любые)
3. Получишь `api_id` (число) и `api_hash` (строка) — сохрани их

### 11.2. Собрать telegram-bot-api

В комплекте есть скрипт `build_local_bot_api.sh`, который делает всё
это сам: ставит зависимости, клонирует репозиторий, собирает бинарник.
Компиляция C++ — не быстрая штука (на M5 ориентировочно 20-40 минут),
но делается один раз.

```bash
chmod +x build_local_bot_api.sh
./build_local_bot_api.sh
```

В конце скрипт выведет полный путь до собранного бинарника — его нужно
будет вписать в `.env` (см. следующий шаг).

**Что скрипт делает внутри** (если захочешь повторить руками или что-то
не заведётся):

```bash
xcode-select --install        # если ещё не стоят Command Line Tools
brew install gperf cmake openssl

git clone --recursive https://github.com/tdlib/telegram-bot-api.git
cd telegram-bot-api
rm -rf build && mkdir build && cd build

cmake -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX:PATH=../.. \
      -DOPENSSL_ROOT_DIR=$(brew --prefix openssl) \
      ..

cmake --build . --target install
```

Эту последовательность команд я проверил вживую: `git clone --recursive`
и шаг `cmake configure` (разрешение зависимостей, submodule td, флаги)
отрабатывают чисто — я прогнал их у себя в песочнице на Ubuntu, дошёл
до стадии реальной компиляции и остановил её осознанно (там всего 1
процессорное ядро, компиляция TDLib заняла бы часы; на твоём M5 ядер
намного больше, и по документации/опыту сообщества это 20-40 минут).
Сама компиляция под macOS у меня физически не проверялась — если
что-то не соберётся именно в твоей связке версий Xcode/cmake, на
`https://tdlib.github.io/telegram-bot-api/build.html?os=macOS` есть
генератор точных команд под выбранную ОС и компилятор (для тебя: macOS
→ Apple Silicon → clang → Bash).

После сборки бинарник появится в `telegram-bot-api/bin/telegram-bot-api`.

**Linux** — скрипт `build_local_bot_api.sh` так не пройдёт (он
завязан на Homebrew и macOS), собираем руками. На Debian/Ubuntu:

```bash
sudo apt update
sudo apt install gperf cmake libssl-dev zlib1g-dev g++ git

git clone --recursive https://github.com/tdlib/telegram-bot-api.git
cd telegram-bot-api
rm -rf build && mkdir build && cd build

cmake -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX:PATH=../.. \
      ..

cmake --build . --target install -- -j"$(nproc)"
```

На Fedora зависимости —
`sudo dnf install gperf cmake openssl-devel zlib-devel gcc-c++ git`,
на Arch — `sudo pacman -S gperf cmake openssl zlib gcc git`. Остальные
шаги те же. После сборки бинарник в `telegram-bot-api/bin/telegram-bot-api`.

**Windows** — нативная сборка из исходников заметно сложнее (нужен
Visual Studio с CMake и OpenSSL, обычно через [vcpkg](https://vcpkg.io/)).
Три варианта попроще:

1. Точный набор команд под Windows + MSVC генерирует
   `https://tdlib.github.io/telegram-bot-api/build.html?os=Windows`.
2. **WSL (Windows Subsystem for Linux)** — собрать внутри Ubuntu по
   инструкции для Linux выше, бинарник отлично работает из WSL.
3. Не собирать вовсе — оставить стандартный облачный Bot API с лимитом
   50 МБ (бот автоматически откатывается в 720p для больших файлов).

Проверь, что бинарник видно:

```bash
/полный/путь/до/telegram-bot-api/bin/telegram-bot-api --help
```

Дальше — либо укажи полный путь до бинарника в `.env` через
`LOCAL_BOT_API_BINARY`, либо положи его в `/usr/local/bin` (или другую
папку из `$PATH`), тогда сработает вариант по умолчанию.

### 11.3. Включить в боте

В `.env`:

```dotenv
USE_LOCAL_BOT_API=true
TELEGRAM_API_ID=твой_api_id
TELEGRAM_API_HASH=твой_api_hash
LOCAL_BOT_API_BINARY=/полный/путь/до/telegram-bot-api/bin/telegram-bot-api
MAX_FILE_SIZE_MB=2000
```

`MAX_FILE_SIZE_MB=2000` поднимает и внутренний лимит бота для
автоматического отката в 720p — иначе бот продолжит подрезать видео
под старый 50MB-порог, даже несмотря на снятый лимит Telegram.

### 11.4. Как это работает

При `python main.py`:

1. Бот запускает `telegram-bot-api` как дочерний процесс
   (`services/local_api_server.py`)
2. Ждёт, пока сервер откроет порт (по умолчанию 8081) — если не открыл
   за 20 секунд или сразу упал, бот не стартует и покажет причину
3. Дальше все запросы идут через `http://127.0.0.1:8081` вместо
   `api.telegram.org`
4. При остановке бота (`Ctrl+C`, `launchctl unload`, падение с
   исключением) — дочерний процесс сервера гарантированно завершается
   вместе с ним (`finally` в `main.py`), никаких зависших процессов

### 11.5. Проверка

Перед первым запуском удобно прогнать проверочный скрипт — он смотрит
`.env` и говорит прямо, чего не хватает:

```bash
chmod +x check_setup.sh
./check_setup.sh
```

Дальше обычный запуск:

```bash
python main.py
```

В логе должно появиться:

```
... Запускаю Local Bot API Server на порту 8081
... Local Bot API Server готов на 127.0.0.1:8081
... Работаю через Local Bot API Server: http://127.0.0.1:8081
```

Если вместо этого ошибка — самые частые причины: бинарник не найден
(проверь `LOCAL_BOT_API_BINARY`), порт занят другим процессом
(`lsof -i :8081`), или неверные `api_id`/`api_hash`.

---

## Глава 12. Возможные проблемы

| Симптом | Вероятная причина | Что делать |
|---|---|---|
| `RuntimeError: BOT_TOKEN не задан` | пустой или отсутствующий `.env` | проверь, что `.env` существует и содержит `BOT_TOKEN=...` |
| Бот не отвечает вообще | не активировано `venv` или не установлены зависимости | macOS/Linux: `source venv/bin/activate && pip install -r requirements.txt`; Windows: `venv\Scripts\activate && pip install -r requirements.txt` |
| Ошибка при склейке видео | не установлен ffmpeg | macOS: `brew install ffmpeg`; Linux: `sudo apt install ffmpeg` (или `dnf`/`pacman`); Windows: `winget install Gyan.FFmpeg` |
| "Не получилось скачать" на конкретной платформе | yt-dlp устарел | `pip install -U yt-dlp` |
| "Не получилось скачать" только на приватных FB/Instagram-постах | нужны cookies | см. главу 10 |
| "Свободно всего N MB на диске" | закончилось место | освободи место или подними `MIN_FREE_DISK_MB` не стоит — это защитный порог, а не причина |
| Бот останавливается при закрытии терминала | запущен не как фоновый сервис | см. главу 9 (launchd / systemd / Task Scheduler) |
| `бинарник не найден в PATH` | не собран/не указан путь к telegram-bot-api | см. главу 11.2, проверь `LOCAL_BOT_API_BINARY` в `.env` |
| `telegram-bot-api не открыл порт ... за 20s` | порт занят или неверные api_id/api_hash | macOS/Linux: `lsof -i :8081`; Windows: `netstat -ano \| findstr :8081`; перепроверь `TELEGRAM_API_ID`/`TELEGRAM_API_HASH` |
| Видео всё равно режется до 720p при включённом Local Bot API Server | `MAX_FILE_SIZE_MB` не поднят | выстави `MAX_FILE_SIZE_MB=2000` в `.env` (глава 11.3) |
