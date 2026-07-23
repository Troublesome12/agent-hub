"""
Centralized settings. Everything that differs between environments (local,
staging, production) is read from env vars here -- nothing environment
specific is hardcoded elsewhere in the app.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./agenthub.db"

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    gemini_api_key: str = ""
    # Set to "auto" to try models in fallback order when quota/rate limits hit.
    gemini_model: str = "auto"
    # Optional comma-separated override of the fallback chain (used with auto, or appended after gemini_model).
    gemini_model_fallbacks: str = ""

    cors_origins: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def gemini_model_chain(self) -> list[str]:
        default_chain = (
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite",
        )

        custom = [
            m.strip() for m in self.gemini_model_fallbacks.split(",") if m.strip()
        ]

        if self.gemini_model.lower() == "auto":
            return custom or list(default_chain)

        chain = [self.gemini_model.strip()]
        chain.extend(m for m in custom if m not in chain)
        return chain

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
