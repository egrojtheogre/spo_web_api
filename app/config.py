from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    SPOTIPY_CLIENT_ID: Optional[str] = None
    SPOTIPY_CLIENT_SECRET: Optional[str] = None
    SPOTIPY_REDIRECT_URI: str = "http://localhost:8000/callback"
    SPOTIPY_SCOPE: str = "user-read-private user-read-email"
    DATABASE_URL: str = "sqlite:///music_project.db"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
