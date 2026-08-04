from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "LexiGuard AI"
    cors_origins: str = "http://localhost:3000"
    data_dir: Path = Path(__file__).parents[1] / "data"
    gemini_api_key: str | None = None

    @property
    def allowed_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
