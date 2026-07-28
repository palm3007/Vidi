#!/usr/bin/env bash
# Проверяет, что все нужные для запуска бота вещи на месте —
# запусти перед первым python main.py, особенно если включаешь
# Local Bot API Server.
#
# Использование: ./check_setup.sh

set -uo pipefail

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
NC='\033[0m'

ok()   { echo -e "  ${GREEN}✓${NC} $1"; }
bad()  { echo -e "  ${RED}✗${NC} $1"; ERRORS=$((ERRORS+1)); }
warn() { echo -e "  ${YELLOW}!${NC} $1"; }

ERRORS=0

echo "Проверка окружения Vidi"
echo "-----------------------------------------"

if [[ ! -f .env ]]; then
    bad ".env не найден (скопируй: cp .env.example .env)"
    echo
    echo "Найдено ошибок: 1"
    exit 1
fi

# shellcheck disable=SC1091
set -a; source .env; set +a

[[ -n "${BOT_TOKEN:-}" && "$BOT_TOKEN" != "123456:ABC-your-telegram-bot-token" ]] \
    && ok "BOT_TOKEN задан" \
    || bad "BOT_TOKEN не задан (или оставлен пример из .env.example)"

if [[ -d venv ]]; then
    ok "venv найден"
else
    bad "venv не создан (python3.12 -m venv venv)"
fi

command -v ffmpeg >/dev/null 2>&1 \
    && ok "ffmpeg найден: $(command -v ffmpeg)" \
    || bad "ffmpeg не найден (brew install ffmpeg)"

if [[ "${USE_LOCAL_BOT_API:-false}" == "true" ]]; then
    echo
    echo "USE_LOCAL_BOT_API=true — проверяю Local Bot API Server:"

    [[ -n "${TELEGRAM_API_ID:-}" ]] \
        && ok "TELEGRAM_API_ID задан" \
        || bad "TELEGRAM_API_ID не задан (получить: https://my.telegram.org/apps)"

    [[ -n "${TELEGRAM_API_HASH:-}" ]] \
        && ok "TELEGRAM_API_HASH задан" \
        || bad "TELEGRAM_API_HASH не задан (получить: https://my.telegram.org/apps)"

    BINARY="${LOCAL_BOT_API_BINARY:-telegram-bot-api}"
    if command -v "$BINARY" >/dev/null 2>&1; then
        ok "бинарник telegram-bot-api найден: $(command -v "$BINARY")"
    elif [[ -x "$BINARY" ]]; then
        ok "бинарник telegram-bot-api найден: $BINARY"
    else
        bad "бинарник '$BINARY' не найден и не исполняемый (запусти build_local_bot_api.sh)"
    fi

    PORT="${LOCAL_BOT_API_PORT:-8081}"
    if lsof -i ":$PORT" >/dev/null 2>&1; then
        warn "порт $PORT уже занят каким-то процессом — бот не сможет его использовать"
        lsof -i ":$PORT" | tail -n +2 | sed 's/^/    /'
    else
        ok "порт $PORT свободен"
    fi

    MAX_MB="${MAX_FILE_SIZE_MB:-50}"
    if [[ "$MAX_MB" -le 50 ]]; then
        warn "MAX_FILE_SIZE_MB=$MAX_MB — при включённом Local Bot API Server обычно ставят 2000"
    else
        ok "MAX_FILE_SIZE_MB=$MAX_MB"
    fi
else
    echo
    echo "USE_LOCAL_BOT_API=false — используется обычный облачный Bot API (лимит 50MB)"
fi

echo
if [[ $ERRORS -eq 0 ]]; then
    echo -e "${GREEN}Всё готово, можно запускать: python main.py${NC}"
else
    echo -e "${RED}Найдено проблем: $ERRORS${NC} — см. отметки ✗ выше"
    exit 1
fi
