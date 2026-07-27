"""Central configuration.

Everything configurable lives in environment variables so the same code
runs unchanged in Docker Compose today and in the cloud later (Phase 5).
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    valhalla_url: str = "http://localhost:8002"
    nominatim_url: str = "http://localhost:8080"
    database_url: str = "postgresql+psycopg://routewise:routewise_dev@localhost:5432/routewise"
    request_timeout_s: float = 10.0
    db_init_retries: int = 30


settings = Settings()
