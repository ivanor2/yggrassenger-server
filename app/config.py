
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional
from pydantic import ConfigDict

class Settings(BaseSettings):

    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "admin"
    POSTGRES_DB: str = "messenger_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: Optional[str] = None

    # JWT
    SECRET_KEY: str = "your-super-secret-key-min-32-characters-long-change-this"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Yggdrasil
    YGGDRASIL_ENABLED: bool = True
    YGGDRASIL_ADMIN: str = "tcp://127.0.0.1:9002"

    # Application
    APP_HOST: str = "::"
    APP_PORT: int = 8000

    model_config = ConfigDict(
        env_file=".env",
        extra="ignore"
    )

    @property
    def db_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()