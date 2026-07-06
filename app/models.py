from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime

class SpotifyToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    access_token: str
    refresh_token: str
    expires_at: int  # Unix timestamp
    scope: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
