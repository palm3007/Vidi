#!/usr/bin/env bash
# Автоматическая сборка telegram-bot-api (Local Bot API Server) под macOS.
# Готовой формулы Homebrew под этот бинарник нет — собираем из исходников.
#
# Использование:
#   chmod +x build_local_bot_api.sh
#   ./build_local_bot_api.sh
#
# После успешной сборки бинарник будет здесь:
#   ./telegram-bot-api/bin/telegram-bot-api
#
# Путь к нему нужно вписать в .env → LOCAL_BOT_API_BINARY

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

log()  { echo -e "${GREEN}==>${NC} ${BOLD}$1${NC}"; }
fail() { echo -e "${RED}Ошибка:${NC} $1" >&2; exit 1; }

if [[ "$(uname)" != "Darwin" ]]; then
    fail "Этот скрипт только для macOS. Для других ОС — см. INSTALL.md, глава 11.2."
fi

command -v brew >/dev/null 2>&1 || fail \
    "Homebrew не найден. Поставь с https://brew.sh и запусти скрипт заново."

if ! xcode-select -p >/dev/null 2>&1; then
    log "Command Line Tools для Xcode не найдены — запускаю установку"
    xcode-select --install
    fail "Установи Command Line Tools в открывшемся окне и запусти скрипт заново."
fi

log "Ставлю зависимости сборки (gperf, cmake, openssl)"
brew install gperf cmake openssl

REPO_DIR="telegram-bot-api"

if [[ -d "$REPO_DIR" ]]; then
    log "Папка $REPO_DIR уже есть — обновляю"
    cd "$REPO_DIR"
    git pull
    git submodule update --init --recursive
else
    log "Клонирую tdlib/telegram-bot-api (вместе с сабмодулем td — это TDLib, займёт время)"
    git clone --recursive https://github.com/tdlib/telegram-bot-api.git
    cd "$REPO_DIR"
fi

log "Настраиваю сборку через cmake"
rm -rf build
mkdir build
cd build

OPENSSL_PREFIX="$(brew --prefix openssl)"

cmake -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX:PATH=../.. \
      -DOPENSSL_ROOT_DIR="$OPENSSL_PREFIX" \
      ..

JOBS="$(sysctl -n hw.ncpu)"
log "Компилирую (используя $JOBS ядер — это может занять 20-40+ минут)"
cmake --build . --target install -- -j"$JOBS"

cd ../..

BINARY_PATH="$(pwd)/$REPO_DIR/bin/telegram-bot-api"

if [[ -x "$BINARY_PATH" ]]; then
    log "Готово! Бинарник собран:"
    echo "  $BINARY_PATH"
    echo
    echo "Впиши этот путь в .env:"
    echo "  LOCAL_BOT_API_BINARY=$BINARY_PATH"
else
    fail "Сборка завершилась, но бинарник не найден по ожидаемому пути: $BINARY_PATH"
fi
