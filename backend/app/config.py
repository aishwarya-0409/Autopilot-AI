from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AutoPilot AI API"
    api_prefix: str = "/api/v1"
    database_url: str
    celery_broker_url: str
    celery_result_backend: str
    openai_api_key: str = ""
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
