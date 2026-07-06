from spotipy.oauth2 import SpotifyOAuth
from app.config import settings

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
