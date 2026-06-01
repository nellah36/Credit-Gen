from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# credit-gen/ and repo root (Cred-Gen/) — supports .env in either location
BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

load_dotenv(ROOT_DIR / ".env")
load_dotenv(BASE_DIR / ".env", override=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GEMINI_API_KEY: str = ""
    DATABASE_URL: str = "sqlite:///./credit_gen.db"
    APP_NAME: str = "Credit-Gen"
    DEBUG: bool = True

    # Gupshup WhatsApp
    GUPSHUP_APP_NAME: str = ""
    GUPSHUP_API_KEY: str = ""
    GUPSHUP_SOURCE_NUMBER: str = ""  # WABA business number, e.g. 919876543210


settings = Settings()
