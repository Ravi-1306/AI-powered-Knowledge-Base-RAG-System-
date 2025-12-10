from pydantic_settings import BaseSettings
from typing import Literal

class Settings(BaseSettings):
    # LLM Provider Selection
    LLM_PROVIDER: Literal["openai", "gemini"] = "gemini"
    
    # API Keys
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/ragdb"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # S3 (optional)
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    S3_BUCKET_NAME: str = ""
    
    # Application
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    LLM_MODEL: str = "gpt-3.5-turbo"
    GEMINI_MODEL: str = "gemini-pro"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    
    class Config:
        env_file = ".env"

settings = Settings()
