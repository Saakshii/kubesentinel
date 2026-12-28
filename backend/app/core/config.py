from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "KubeSentinel"
    app_env: str = "development"
    data_mode: str = "demo"
    database_url: str = "sqlite:///./kubesentinel.db"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    kubeconfig_path: str | None = None
    kube_context: str | None = None
    in_cluster: bool = False
    ai_enabled: bool = False
    ai_provider: str = "none"
    embeddings_enabled: bool = False
    qdrant_url: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

