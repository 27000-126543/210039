from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "QM/MM混合模拟平台"
    
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    DATABASE_URL: str = "sqlite:///./qmmm_platform.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672//"
    
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "qmmm-files"
    MINIO_SECURE: bool = False
    
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None
    
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024
    
    QM_DEFAULT_METHOD: str = "B3LYP"
    QM_DEFAULT_BASIS: str = "6-31G(d)"
    ACTIVE_SITE_THRESHOLD: float = 6.0
    
    BOUNDARY_ERROR_THRESHOLD: float = 0.5
    ENERGY_GRADIENT_THRESHOLD: float = 0.0003
    REACTION_BARRIER_THRESHOLD: float = 30.0
    
    CONSECUTIVE_ERROR_LIMIT: int = 3
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
