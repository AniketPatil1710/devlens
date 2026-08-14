from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    github_pat: str = ""
    openai_api_key: str = ""
    cache_db_path: str = "devlens_cache.db"
    cache_freshness_hours: float = 1.0
    max_repos: int = 30
    max_commits_per_repo: int = 300
    # Comma-separated list — dev defaults cover the local Vite/CRA ports;
    # a deployed frontend origin (e.g. https://devlens.vercel.app) must be
    # added here (via the CORS_ORIGINS env var) or the browser blocks every
    # cross-origin request to the deployed backend.
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    # Applies to /analyze and /analyze/{username}/ask — both trigger a paid
    # OpenAI call on a cache miss and draw on the shared GitHub PAT's rate
    # limit (5,000 req/hour, shared across every visitor once deployed).
    rate_limit: str = "10/minute"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
