from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
PROJECT_ROOT=Path(__file__).resolve().parents[2]
class Settings(BaseSettings):
    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'wardrobe.db'}"
    jwt_secret: str = 'dev-secret-change-me'
    ml_service_url: str = 'http://localhost:8001'
    upload_dir: str = str(PROJECT_ROOT / 'uploads')
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / '.env'), extra='ignore')
settings=Settings()
