import os

# Postgres in Docker: postgresql+psycopg://user:password@db:5432/travel
# Local development falls back to a SQLite file.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./travel.db")
