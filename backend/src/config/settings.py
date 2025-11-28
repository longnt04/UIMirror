from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from pathlib import Path

class Settings(BaseSettings):
    FIGMA_CLIENT_ID: str
    FIGMA_CLIENT_SECRET: str
    FIGMA_REDIRECT_URI: str
    SESSION_SECRET: str
    FRONTEND_URL: str = "http://localhost:5173"

    @field_validator('FIGMA_CLIENT_ID', 'FIGMA_CLIENT_SECRET', 'FIGMA_REDIRECT_URI', 'SESSION_SECRET')
    @classmethod
    def validate_required(cls, v: str, info) -> str:
        if not v:
            raise ValueError(f"{info.field_name} is required")
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        extra='ignore'
    )

settings = Settings(_env_file=Path(__file__).parent.parent.parent / '.env')