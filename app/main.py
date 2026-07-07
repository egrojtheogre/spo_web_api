import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select
from datetime import datetime

from app.config import settings
from app.database import init_db, get_session
from app.models import SpotifyToken
from app.auth import get_spotify_oauth, get_spotify_client
from pydantic import BaseModel
from typing import List, Optional

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the SQLite database tables on startup
    init_db()
    yield

app = FastAPI(
    title="Spotify Web API Data Siphon",
    description="Phase 1: OAuth Setup and Token Capture",
    version="1.0.0",
    lifespan=lifespan
)

# Common HTML Template Wrapper for premium dark UI styling
def render_page(title: str, body_content: str) -> HTMLResponse:
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0b0f19;
            --card-bg: rgba(255, 255, 255, 0.03);
            --border-color: rgba(255, 255, 255, 0.08);
            --spotify-green: #1DB954;
            --spotify-green-hover: #1ed760;
            --text-primary: #ffffff;
            --text-secondary: #a0aec0;
            --accent-red: #f56565;
            --accent-green: #48bb78;
        }}

        body {{
            margin: 0;
            padding: 0;
            font-family: 'Outfit', sans-serif;
            background: radial-gradient(circle at top right, #1a2236 0%, var(--bg-color) 60%);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow-x: hidden;
        }}

        .container {{
            width: 100%;
            max-width: 500px;
            padding: 20px;
            box-sizing: border-box;
        }}

        .card {{
            background: var(--card-bg);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid var(--border-color);
            border-radius: 24px;
            padding: 40px;
            text-align: center;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }}

        .card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 24px 48px rgba(29, 185, 84, 0.1);
        }}

        .logo-container {{
            display: inline-block;
            margin-bottom: 25px;
        }}

        .logo-circle {{
            width: 80px;
            height: 80px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--spotify-green) 0%, #117a36 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 2.2rem;
            box-shadow: 0 8px 16px rgba(29, 185, 84, 0.3);
            color: #000;
        }}

        h1 {{
            font-size: 2rem;
            font-weight: 800;
            margin: 0 0 10px 0;
            letter-spacing: -0.5px;
            background: linear-gradient(135deg, #fff 0%, #b3c5ff 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}

        p {{
            color: var(--text-secondary);
            font-size: 1.05rem;
            line-height: 1.6;
            margin: 0 0 30px 0;
        }}

        .btn {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: var(--spotify-green);
            color: #000;
            text-decoration: none;
            padding: 16px 32px;
            border-radius: 50px;
            font-weight: 600;
            font-size: 1.1rem;
            transition: all 0.2s ease;
            cursor: pointer;
            border: none;
            width: 100%;
            box-sizing: border-box;
            box-shadow: 0 4px 12px rgba(29, 185, 84, 0.2);
        }}

        .btn:hover {{
            background: var(--spotify-green-hover);
            transform: scale(1.02);
            box-shadow: 0 6px 20px rgba(29, 185, 84, 0.4);
        }}

        .alert {{
            background: rgba(245, 101, 101, 0.1);
            border: 1px solid rgba(245, 101, 101, 0.2);
            border-radius: 16px;
            padding: 16px;
            margin-bottom: 30px;
            text-align: left;
        }}

        .alert-title {{
            color: var(--accent-red);
            font-weight: 600;
            margin: 0 0 6px 0;
            font-size: 1rem;
        }}

        .alert-body {{
            color: var(--text-secondary);
            font-size: 0.9rem;
            line-height: 1.5;
            margin: 0;
        }}

        .terminal-block {{
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 16px;
            margin-top: 25px;
            text-align: left;
            font-family: 'Consolas', 'Courier New', Courier, monospace;
            font-size: 0.85rem;
            color: var(--accent-green);
            max-height: 150px;
            overflow-y: auto;
            word-break: break-all;
        }}
        
        .footer {{
            margin-top: 25px;
            font-size: 0.8rem;
            color: #4a5568;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            {body_content}
        </div>
    </div>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.get("/", response_class=HTMLResponse)
def home():
    # Check if credentials are set
    missing_creds = not settings.SPOTIPY_CLIENT_ID or not settings.SPOTIPY_CLIENT_SECRET
    
    if missing_creds:
        body = """
            <div class="logo-container">
                <div class="logo-circle">⚠️</div>
            </div>
            <h1>Configuration Needed</h1>
            <p>Your Spotify Application credentials are missing.</p>
            <div class="alert">
                <div class="alert-title">Steps to Resolve:</div>
                <p class="alert-body">
                    1. Duplicate <code>.env.example</code> and rename it to <code>.env</code>.<br>
                    2. Register an app in the <a href="https://developer.spotify.com/dashboard" target="_blank" style="color: #1DB954;">Spotify Developer Dashboard</a>.<br>
                    3. Populate <code>SPOTIPY_CLIENT_ID</code> and <code>SPOTIPY_CLIENT_SECRET</code> in your <code>.env</code> file.
                </p>
            </div>
            <button class="btn" style="background: #4a5568; cursor: not-allowed; color: #cbd5e0;" disabled>Login with Spotify</button>
        """
    else:
        body = """
            <div class="logo-container">
                <div class="logo-circle">♫</div>
            </div>
            <h1>Spotify API Siphon</h1>
            <p>Phase 1: OAuth Token Capture. Connect your Spotify developer app below to exchange permissions for OAuth access and refresh tokens.</p>
            <a href="/login" class="btn">Connect Spotify Account</a>
            <div class="footer">Redirecting to Spotify OAuth Page</div>
        """
    return render_page("Spotify API Siphon - Home", body)


@app.get("/login")
def login():
    try:
        sp_oauth = get_spotify_oauth()
        auth_url = sp_oauth.get_authorize_url()
        return RedirectResponse(auth_url)
    except ValueError as e:
        body = f"""
            <div class="logo-container">
                <div class="logo-circle">⚠️</div>
            </div>
            <h1>Configuration Error</h1>
            <p>{str(e)}</p>
            <a href="/" class="btn" style="background: #4a5568; color: #fff;">Back to Home</a>
        """
        return render_page("Error - Config Missing", body)


@app.get("/callback", response_class=HTMLResponse)
def callback(code: str = Query(None), error: str = Query(None), db: Session = Depends(get_session)):
    if error:
        body = f"""
            <div class="logo-container">
                <div class="logo-circle">❌</div>
            </div>
            <h1>Authorization Denied</h1>
            <p>Spotify OAuth returned an error: <strong>{error}</strong></p>
            <a href="/" class="btn" style="background: #4a5568; color: #fff;">Try Again</a>
        """
        return render_page("Authorization Denied", body)

    if not code:
        body = """
            <div class="logo-container">
                <div class="logo-circle">❓</div>
            </div>
            <h1>Invalid Callback</h1>
            <p>No authorization code was returned from Spotify.</p>
            <a href="/" class="btn" style="background: #4a5568; color: #fff;">Back to Home</a>
        """
        return render_page("Invalid Callback", body)

    try:
        sp_oauth = get_spotify_oauth()
        token_info = sp_oauth.get_access_token(code, as_dict=True)
    except Exception as e:
        body = f"""
            <div class="logo-container">
                <div class="logo-circle">❌</div>
            </div>
            <h1>Token Exchange Failed</h1>
            <p>Failed to swap authorization code for token: <code>{str(e)}</code></p>
            <a href="/" class="btn" style="background: #4a5568; color: #fff;">Try Again</a>
        """
        return render_page("Exchange Failed", body)

    if not token_info:
        body = """
            <div class="logo-container">
                <div class="logo-circle">❌</div>
            </div>
            <h1>Token Acquisition Empty</h1>
            <p>Received empty token information from Spotify.</p>
            <a href="/" class="btn" style="background: #4a5568; color: #fff;">Back to Home</a>
        """
        return render_page("Empty Token", body)

    access_token = token_info.get("access_token")
    refresh_token = token_info.get("refresh_token")
    expires_at = token_info.get("expires_at")
    scope = token_info.get("scope")

    # 1. Print tokens to console as explicitly requested in requirements
    print("\n" + "="*80)
    print("SPOTIFY OAUTH AUTHENTICATION SUCCESSFUL")
    print(f"Time:          {datetime.now().isoformat()}")
    print(f"Access Token:  {access_token}")
    print(f"Refresh Token: {refresh_token}")
    print(f"Expires At:    {expires_at} (Unix timestamp)")
    print(f"Scope:         {scope}")
    print("="*80 + "\n")

    # 2. Store tokens in single-file SQLite database
    # Clear older tokens to keep only the active credentials
    db.exec(select(SpotifyToken)).all()
    # We can truncate the table or just add the new one. Let's delete existing tokens first
    # to maintain a single token setup.
    db.query(SpotifyToken).delete()
    
    db_token = SpotifyToken(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=expires_at,
        scope=scope
    )
    db.add(db_token)
    db.commit()
    db.refresh(db_token)

    body = f"""
        <div class="logo-container">
            <div class="logo-circle">✓</div>
        </div>
        <h1 style="color: var(--accent-green);">Success!</h1>
        <p>Spotify OAuth authentication completed successfully.</p>
        <div class="terminal-block">
            <strong>Tokens Saved to SQLite:</strong><br>
            • Database: <code>music_project.db</code><br>
            • Table: <code>spotifytoken</code><br>
            • ID: <code>{db_token.id}</code><br><br>
            <strong>Printed to Console:</strong><br>
            • Access Token: <code>{access_token[:20]}...</code><br>
            • Refresh Token: <code>{refresh_token[:20]}...</code>
        </div>
        <div style="margin-top: 30px;">
            <p style="font-size: 0.9rem; color: var(--text-secondary);">You can close this tab now. The tokens have been captured.</p>
        </div>
    """
    return render_page("Authentication Successful", body)


class TrackInfo(BaseModel):
    name: str
    artist: str
    album: str
    album_artwork: Optional[str] = None


@app.get("/api/v1/spotify/top-tracks", response_model=List[TrackInfo])
def get_top_tracks(db: Session = Depends(get_session)):
    """
    Fetches the user's top 20 tracks from Spotify.
    """
    # 1. Obtain authenticated Spotify client (automatically handles refreshes)
    sp = get_spotify_client(db)
    
    # 2. Fetch top 20 tracks
    try:
        results = sp.current_user_top_tracks(limit=20)
    except Exception as e:
        raise HTTPException(
            status_code=502, 
            detail=f"Failed to fetch top tracks from Spotify Web API: {str(e)}"
        )
    
    # 3. Format track data
    tracks = []
    for item in results.get("items", []):
        # Extract artist names joined by comma
        artists = ", ".join([artist["name"] for artist in item.get("artists", [])])
        
        # Extract the largest album artwork if available
        album_images = item.get("album", {}).get("images", [])
        artwork_url = album_images[0]["url"] if album_images else None
        
        tracks.append(
            TrackInfo(
                name=item.get("name"),
                artist=artists,
                album=item.get("album", {}).get("name"),
                album_artwork=artwork_url
            )
        )
    
    return tracks

@app.get("/dashboard", response_class=HTMLResponse)
def view_dashboard(db: Session = Depends(get_session)):
    """
    Renders a stunning, grid-based dashboard showcasing your top tracks.
    """
    try:
        # Reuse your internal logic to get clean tracks data
        tracks_list = get_top_tracks(db)
    except Exception as e:
        return render_page("Error", f"<h1>Could not siphon music</h1><p>{str(e)}</p>")

    # Build the inner HTML grid card layout dynamically
    grid_items_html = ""
    for idx, track in enumerate(tracks_list, start=1):
        artwork = track.album_artwork or "https://via.placeholder.com/150"
        
        grid_items_html += f"""
        <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); border-radius: 16px; padding: 16px; text-align: left; display: flex; align-items: center; gap: 16px;">
            <span style="font-size: 1.2rem; font-weight: 800; color: var(--spotify-green); min-width: 24px;">#{idx}</span>
            <img src="{artwork}" style="width: 60px; height: 60px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.3);" />
            <div style="overflow: hidden; white-space: nowrap; text-overflow: ellipsis;">
                <div style="font-weight: 600; font-size: 1.05rem; color: #fff; text-overflow: ellipsis; overflow: hidden;">{track.name}</div>
                <div style="font-size: 0.9rem; color: var(--text-secondary); text-overflow: ellipsis; overflow: hidden;">{track.artist}</div>
                <div style="font-size: 0.75rem; color: #4a5568; text-overflow: ellipsis; overflow: hidden;">{track.album}</div>
            </div>
        </div>
        """

    # Create the parent wrapper framework structure
    dashboard_body = f"""
        <div style="text-align: left; margin-bottom: 30px;">
            <h1 style="margin-bottom: 5px;">Your Audio Profile</h1>
            <p style="margin-bottom: 20px;">Siphoned straight from your Spotify accounts database snapshot.</p>
        </div>
        
        <div style="display: flex; flex-direction: column; gap: 12px; max-height: 500px; overflow-y: auto; padding-right: 8px; text-align: left;">
            {grid_items_html}
        </div>
        
        <a href="/" style="margin-top: 25px;" class="btn">Re-authenticate System</a>
    """
    
    return render_page("Your Music Profile Dashboard", dashboard_body)