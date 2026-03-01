from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://admin:admin@postgres:5432/url_db"
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    BASE_URL: str = "http://localhost:8000"
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_TOPIC_ANALYTICS: str = "url_clicks"
    INSTANCE_ID: int = 1

    class Config:
        env_file = ".env"

settings = Settings()
