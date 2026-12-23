from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    app_name: str = "ConstructAI"
    database_url: str = "sqlite:///./constructai.db"
    jwt_secret_key: str = "local-development-secret-change-me"
    jwt_access_token_minutes: int = 30
    admin_email: str = "admin@example.com"
    admin_password: str = "change-this-before-running"

settings = Settings()
