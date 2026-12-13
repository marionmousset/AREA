from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, Field, PostgresDsn, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class OAuthProvider(BaseModel):
    client_id: str = ""
    client_secret: SecretStr = SecretStr("")
    authorization_url: str
    token_url: str
    scopes: list[str] = Field(default_factory=list)
    redirect_uri: str | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AREA_",  # AREA_DATABASE_URL, AREA_SECRET_KEY...
        env_file=".env",  # pratique en local, ignoré s'il n'existe pas
        env_file_encoding="utf-8",
        env_nested_delimiter="__",  # AREA_GITHUB__CLIENT_ID
        secrets_dir=None,  # voir note sur les secrets Docker
        extra="ignore",
    )

    # --- App ---
    app_name: str = "AREA"
    environment: Literal["dev", "test", "prod"] = "dev"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[AnyHttpUrl] = []  # JSON dans l'env : '["http://localhost:8081"]'
    poll_interval_seconds: int = Field(default=30, ge=1)

    # --- Persistance ---
    database_url: PostgresDsn

    # --- Sécurité ---
    secret_key: SecretStr  # signature JWT : obligatoire, pas de défaut
    access_token_expire_minutes: int = 420
    public_api_url: AnyHttpUrl = "http://localhost:8000"
    web_url: AnyHttpUrl = "http://localhost:5173"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr = SecretStr("")
    smtp_starttls: bool = True
    email_from: str = "noreply@area.dev"
    google: OAuthProvider = OAuthProvider(
        authorization_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/calendar.events"],
    )
    microsoft: OAuthProvider = OAuthProvider(
        authorization_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
        scopes=["offline_access", "User.Read", "Mail.Read"],
    )
    github: OAuthProvider = OAuthProvider(
        authorization_url="https://github.com/login/oauth/authorize",
        token_url="https://github.com/login/oauth/access_token",
        scopes=["repo"],
    )

    @model_validator(mode="before")
    @classmethod
    def preserve_oauth_provider_defaults(cls, values: object) -> object:
        if not isinstance(values, dict):
            return values

        for field_name in ("google", "microsoft", "github"):
            provider_values = values.get(field_name)
            provider_default = cls.model_fields[field_name].default
            if isinstance(provider_values, dict) and isinstance(provider_default, OAuthProvider):
                values[field_name] = {**provider_default.model_dump(), **provider_values}
        return values

    def oauth_provider(self, service_id: str) -> OAuthProvider | None:
        if service_id == "gmail":
            return self.google.model_copy(
                update={
                    "scopes": [
                        "https://www.googleapis.com/auth/gmail.readonly",
                        "https://www.googleapis.com/auth/gmail.send",
                    ]
                }
            )
        providers = {
            "calendar": self.google,
            "outlook": self.microsoft,
            "github": self.github,
        }
        return providers.get(service_id)


@lru_cache
def get_settings() -> Settings:
    return Settings()
