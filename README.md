# Project Configuration: Spotify Web API Data Siphon

## Tech Stack
- **Language:** Python 3.11+
- **Framework:** FastAPI (running via Uvicorn)
- **Spotify Library:** Spotipy
- **Database:** SQLite (using SQLModel or SQLAlchemy)

## Rules of Engagement
1. **Phased Execution:** Stick strictly to the current phase. Do not generate code for future phases until the current phase is fully verified.
2. **Current Goal:** Phase 1 (Auth Setup). Establish the OAuth 2.0 flow and print the `access_token` and `refresh_token` to the console.
3. **Environment:** Local development. Use SQLite as a single-file database (`music_project.db`).