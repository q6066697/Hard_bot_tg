import os
from dotenv import load_dotenv

load_dotenv()

# Два отдельных бота
USER_BOT_TOKEN = os.getenv("USER_BOT_TOKEN")
ADMIN_BOT_TOKEN = os.getenv("ADMIN_BOT_TOKEN")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/bot_db")

# Telegram ID главных администраторов (через запятую): ADMIN_IDS=123456789,987654321
ADMIN_IDS = set(
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
)

# Интервал опроса воркером очереди экспорта (секунды)
WORKER_POLL_INTERVAL = int(os.getenv("WORKER_POLL_INTERVAL", "5"))
