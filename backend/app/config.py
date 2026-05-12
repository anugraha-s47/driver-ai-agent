from functools import lru_cache
import re
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    google_service_account_file: str | None = None
    google_service_account_json: str | None = None
    google_drive_folder_id: str = ""

    openai_api_key: str | None = None
    groq_api_key: str | None = None
    google_api_key: str | None = None

    llm_provider: Literal["openai", "groq", "gemini"] = "openai"
    llm_model: str | None = None

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def drive_folder_id(self) -> str:
        return extract_drive_folder_id(self.google_drive_folder_id)


def extract_drive_folder_id(value: str | None) -> str:
    if not value:
        return ""

    cleaned = value.strip()
    match = re.search(r"/folders/([A-Za-z0-9_-]+)", cleaned)
    if match:
        return match.group(1)

    return cleaned


@lru_cache
def get_settings() -> Settings:
    return Settings()
