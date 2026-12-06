import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем .env из папки, где находится этот файл config.py,
# независимо от того, из какой папки запущен Python.
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TIMEZONE = os.getenv("BOT_TIMEZONE", "Europe/Warsaw")

if not BOT_TOKEN:
    raise ValueError(
        f"Токен не найден. Создай файл .env рядом с bot.py "
        f"и добавь в него строку BOT_TOKEN=... (проверенный путь: {ENV_FILE})"
    )
