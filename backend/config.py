from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    github_pat: str = ""
    openai_api_key: str = ""
    cache_db_path: str = "devlens_cache.db"
    cache_freshness_hours: float = 1.0
    max_repos: int = 30
    max_commits_per_repo: int = 300

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
