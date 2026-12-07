from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class OAuthProvider(BaseModel):
    client_id: str = ""
    client_secret: SecretStr = SecretStr("")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AREA_",            # AREA_DATABASE_URL, AREA_SECRET_KEY...
        env_file=".env",               # pratique en local, ignoré s'il n'existe pas
        env_file_encoding="utf-8",
        env_nested_delimiter="__",     # AREA_GITHUB__CLIENT_ID
        secrets_dir=None,              # voir note sur les secrets Docker
        extra="ignore",
    )

    # --- App ---
    app_name: str = "AREA"
    environment: Literal["dev", "test", "prod"] = "dev"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[AnyHttpUrl] = []   # JSON dans l'env : '["http://localhost:8081"]'

    # --- Persistance ---
    database_url: PostgresDsn

    # --- Sécurité ---
    secret_key: SecretStr                 # signature JWT : obligatoire, pas de défaut
    access_token_expire_minutes: int = 30
    google: OAuthProvider = OAuthProvider()


@lru_cache
def get_settings() -> Settings:
    return Settings()