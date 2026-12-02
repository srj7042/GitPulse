import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    backend_url: str = "http://127.0.0.1:8000"
    frontend_url: str = "http://127.0.0.1:5173"
    database_url: str = "sqlite:///./gitpulse_dev.db"

    session_secret: str = ""
    encryption_key: str = ""

    github_app_id: str = ""
    github_app_slug: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    github_private_key: str = ""
    github_private_key_path: str = ""
    github_webhook_secret: str = ""

    session_ttl_seconds: int = 60 * 60 * 24 * 7  # 7 days
    rate_limit_requests_per_minute: int = 180

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cookie_secure(self) -> bool:
        return self.is_production or self.backend_url.startswith("https://")

    def get_session_secret(self) -> str:
        if self.session_secret:
            return self.session_secret
        if self.is_production:
            raise RuntimeError("SESSION_SECRET must be set in production")
        # Ephemeral secret for local dev only if unset
        if not hasattr(self, "_ephemeral_session_secret"):
            object.__setattr__(self, "_ephemeral_session_secret", secrets.token_urlsafe(48))
        return getattr(self, "_ephemeral_session_secret")

    def get_encryption_key(self) -> str:
        if self.encryption_key:
            return self.encryption_key
        if self.is_production:
            raise RuntimeError("ENCRYPTION_KEY must be set in production")
        if not hasattr(self, "_ephemeral_encryption_key"):
            object.__setattr__(self, "_ephemeral_encryption_key", Fernet.generate_key().decode())
        return getattr(self, "_ephemeral_encryption_key")

    def get_github_private_key(self) -> Optional[str]:
        if self.github_private_key:
            return self.github_private_key.replace("\\n", "\n")
        if self.github_private_key_path:
            path = Path(self.github_private_key_path).expanduser().resolve()
            if path.is_file():
                return path.read_text(encoding="utf-8")
        return None

    @property
    def github_configured(self) -> bool:
        return bool(
            self.github_app_id
            and self.github_client_id
            and self.github_client_secret
            and self.get_github_private_key()
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
