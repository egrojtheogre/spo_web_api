from sqlmodel import SQLModel, create_engine, Session
from app.config import settings

# SQLite configuration: check_same_thread=False is needed for FastAPI
engine = create_engine(
    settings.DATABASE_URL, 
    echo=True, 
    connect_args={"check_same_thread": False}
)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
