# godin_app/settings.py
from pydantic import BaseModel
import os

class Settings(BaseModel):
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    app_env: str = os.getenv("APP_ENV", "dev")

def get_settings() -> Settings:
    # lee del entorno en cada llamada (útil en dev)
    return Settings()
