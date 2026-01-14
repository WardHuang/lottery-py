from __future__ import annotations
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://lottery:lottery@127.0.0.1:5432/lottery_ai")
    timezone: str = os.getenv("APP_TIMEZONE", "Asia/Shanghai")
    enable_scheduler: bool = os.getenv("ENABLE_SCHEDULER", "0") == "1"
    sched_crawl_minutes: int = int(os.getenv("SCHED_CRAWL_MINUTES", "120"))
    sched_analyze_minutes: int = int(os.getenv("SCHED_ANALYZE_MINUTES", "180"))
    model_dir: str = os.getenv("MODEL_DIR", "./models")
    default_game_code: str = os.getenv("DEFAULT_GAME_CODE", "dlt")

settings = Settings()
