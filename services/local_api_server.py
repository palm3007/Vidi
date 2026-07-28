import logging
import shutil
import socket
import subprocess
import time
from typing import Optional

from config import (
    LOCAL_BOT_API_BINARY,
    LOCAL_BOT_API_DIR,
    LOCAL_BOT_API_HOST,
    LOCAL_BOT_API_PORT,
    TELEGRAM_API_HASH,
    TELEGRAM_API_ID,
)

logger = logging.getLogger(__name__)


class LocalApiServerError(Exception):
    pass


def _binary_available() -> bool:
    return shutil.which(LOCAL_BOT_API_BINARY) is not None


def _port_is_open(host: str, port: int, timeout: float = 0.5) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.connect((host, port))
            return True
        except OSError:
            return False


class LocalApiServer:
    """Управляет процессом telegram-bot-api: поднимает вместе с ботом,
    гасит вместе с ботом. Никакого "сервер продолжает висеть после Ctrl+C"."""

    def __init__(self) -> None:
        self._process: Optional[subprocess.Popen] = None

    def start(self, ready_timeout: float = 20.0) -> None:
        if not _binary_available():
            raise LocalApiServerError(
                f"бинарник '{LOCAL_BOT_API_BINARY}' не найден в PATH — собери "
                "telegram-bot-api (см. INSTALL.md) или укажи полный путь в "
                "LOCAL_BOT_API_BINARY в .env"
            )

        LOCAL_BOT_API_DIR.mkdir(parents=True, exist_ok=True)

        cmd = [
            LOCAL_BOT_API_BINARY,
            f"--api-id={TELEGRAM_API_ID}",
            f"--api-hash={TELEGRAM_API_HASH}",
            "--local",
            f"--http-port={LOCAL_BOT_API_PORT}",
            f"--dir={LOCAL_BOT_API_DIR}",
        ]
        logger.info("Запускаю Local Bot API Server на порту %s", LOCAL_BOT_API_PORT)

        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

        deadline = time.monotonic() + ready_timeout
        while time.monotonic() < deadline:
            if self._process.poll() is not None:
                output = self._process.stdout.read() if self._process.stdout else ""
                raise LocalApiServerError(
                    f"telegram-bot-api упал при старте (код {self._process.returncode}): "
                    f"{output[-500:]}"
                )
            if _port_is_open(LOCAL_BOT_API_HOST, LOCAL_BOT_API_PORT):
                logger.info(
                    "Local Bot API Server готов на %s:%s", LOCAL_BOT_API_HOST, LOCAL_BOT_API_PORT
                )
                return
            time.sleep(0.3)

        self.stop()
        raise LocalApiServerError(
            f"telegram-bot-api не открыл порт {LOCAL_BOT_API_PORT} за {ready_timeout}s"
        )

    def stop(self) -> None:
        if self._process is None or self._process.poll() is not None:
            self._process = None
            return
        logger.info("Останавливаю Local Bot API Server (pid %s)", self._process.pid)
        self._process.terminate()
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            logger.warning("telegram-bot-api не завершился за 10с — добиваю kill()")
            self._process.kill()
            self._process.wait(timeout=5)
        self._process = None
