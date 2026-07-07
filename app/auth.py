from spotipy.oauth2 import SpotifyOAuth
import spotipy
from datetime import datetime
from fastapi import HTTPException
from sqlmodel import Session, select

from app.config import settings
from app.models import SpotifyToken

def get_spotify_oauth() -> SpotifyOAuth:
    if not settings.SPOTIPY_CLIENT_ID or not settings.SPOTIPY_CLIENT_SECRET:
        raise ValueError(
            "SPOTIPY_CLIENT_ID or SPOTIPY_CLIENT_SECRET is not configured in the environment (.env file)."
        )
    return SpotifyOAuth(
        client_id=settings.SPOTIPY_CLIENT_ID,
        client_secret=settings.SPOTIPY_CLIENT_SECRET,
        redirect_uri=settings.SPOTIPY_REDIRECT_URI,
        scope=settings.SPOTIPY_SCOPE,
        show_dialog=True
    )

def get_spotify_client(db: Session) -> spotipy.Spotify:
    # Retrieve the latest token from SQLite
    token_record = db.exec(select(SpotifyToken)).first()
    if not token_record:
        raise HTTPException(
            status_code=401, 
            detail="Spotify authentication required. Please login via the home page first."
        )
    
    # Check expiration and refresh if necessary (with a 60-second buffer)
    current_ts = int(datetime.utcnow().timestamp())
    if token_record.expires_at - current_ts < 60:
        try:
            sp_oauth = get_spotify_oauth()
            token_info = sp_oauth.refresh_access_token(token_record.refresh_token)
            
            # Update SQLite database record
            token_record.access_token = token_info["access_token"]
            if "refresh_token" in token_info:
                token_record.refresh_token = token_info["refresh_token"]
            token_record.expires_at = token_info["expires_at"]
            token_record.created_at = datetime.utcnow()
            
            db.add(token_record)
            db.commit()
            db.refresh(token_record)
        except Exception as e:
            raise HTTPException(
                status_code=401, 
                detail=f"Failed to refresh Spotify session: {str(e)}"
            )
            
    return spotipy.Spotify(auth=token_record.access_token)
