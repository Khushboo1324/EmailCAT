from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: str = "development"
    api_prefix: str = "/api"
    project_name: str = "EmailCAT"
    frontend_origin: str = "http://localhost:5173"

    database_url: str = "postgresql+psycopg://emailcat:password@localhost:5432/emailcat"
    redis_url: str = "redis://localhost:6379/0"

    google_client_id: str = "CHANGE_ME"
    google_client_secret: str = "CHANGE_ME"
    google_redirect_uri: str = "http://localhost:5173/oauth/callback"

    encryption_key: str = "change-me"

    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = "change-me"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="EMAILCAT_", extra="ignore")

    @property
    def google_scopes(self) -> list[str]:
        return [
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/userinfo.profile",
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.modify",
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
