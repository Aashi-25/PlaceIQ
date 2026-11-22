"""
config.py — Central settings loaded from .env

Uses pydantic-settings to read environment variables.
Copy .env.example → .env and fill in your Supabase credentials.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    All config is pulled from environment variables (or .env file).
    pydantic-settings automatically reads a .env file in the working directory.
    """

    # Supabase project URL — used to initialise the Supabase Python client
    SUPABASE_URL: str

    # Supabase anonymous (public) key — safe to expose in frontend,
    # but we also need it server-side for the client init
    SUPABASE_ANON_KEY: str

    # Supabase service-role key — SECRET, never expose to the browser.
    # We use this to create a server-side Supabase client that can call
    # supabase.auth.get_user(token) to verify JWTs from the frontend.
    SUPABASE_SERVICE_KEY: str

    # Direct Postgres connection string for SQLAlchemy ORM access.
    # We use SQLAlchemy (not Supabase client) for data tables because it
    # gives us full ORM power (joins, transactions, migrations).
    DATABASE_URL: str

    # CORS configuration — comma-separated allowed origins from environment
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # AI Chatbot (Gemini API)
    GEMINI_API_KEY: str = ""

    # Email / SMTP Notifications
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    SMTP_FROM: str = "notifications@placeiq.edu"
    SMTP_ENABLED: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",       # look for .env in cwd
        env_file_encoding="utf-8",
        case_sensitive=True,   # match env var names exactly
    )


# Singleton — import this wherever you need settings
settings = Settings()
