from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://urlshortener:urlpassword@localhost:5432/shorturldb"
    REDIS_URL: str = "redis://localhost:6379"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC: str = "url_clicks"
    INSTANCE_ID: int = 1
    
    # Cache expiration in seconds
    CACHE_EXPIRATION: int = 3600

    class Config:
        env_file = ".env"

settings = Settings()
