from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseSettings):
    GEMINI_API_KEY: str
    DATABASE_URL: str = "sqlite:///./credit_gen.db"
    APP_NAME: str = "Credit-Gen"
    DEBUG: bool = True
    GUPSHUP_APP_NAME: str = ""

    class Config:
        env_file = ".env"

settings = Settings()
