from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env.local")


class Settings(BaseSettings):
    app_name: str = "糖护问答 API"
    environment: str = "development"
    llm_provider: str = "fake"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5.6-terra"
    openai_base_url: str = "https://api.openai.com/v1"
    web_origins: str = "http://localhost:3000,http://localhost:3001"

    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [item.strip() for item in self.web_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
