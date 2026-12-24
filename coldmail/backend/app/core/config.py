from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path
import secrets


class Settings(BaseSettings):
    # App
    app_name: str = "ColdMail"
    debug: bool = False
    secret_key: str = secrets.token_urlsafe(32)
    
    # Database
    database_url: str = "sqlite+aiosqlite:///./coldmail.db"
    
    # Encryption key for credentials (generate once and store in .env)
    encryption_key: str = ""
    
    # Email defaults
    default_daily_limit: int = 40
    warmup_start_limit: int = 5
    warmup_increment: int = 5
    warmup_increment_days: int = 2
    
    # Sending constraints
    send_window_start: int = 9  # 9 AM
    send_window_end: int = 17   # 5 PM
    min_delay_seconds: int = 30
    max_delay_seconds: int = 120
    weekdays_only: bool = True
    
    # Tracking
    tracking_domain: str = "http://localhost:8000"
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
