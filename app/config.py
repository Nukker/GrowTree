from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


class Settings(BaseSettings):
    """Application settings. Override via environment variables or a .env file."""

    app_name: str = "GrowTree"
    database_url: str = f"sqlite:///{DATA_DIR / 'growtree.db'}"

    # JWT
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Path to built frontend static files (mounted if it exists)
    frontend_dist: str = str(BASE_DIR / "frontend" / "dist")

    model_config = SettingsConfigDict(env_file=".env", env_prefix="GROWTREE_")


settings = Settings()
