from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict



class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )
    
    database_url: str
    secret_key: SecretStr
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    max_upload_size_bytes: int = 1024 * 1024 * 5
    posts_per_page:int = 10
    reset_token_expire_minutes: int = 30

    email_host: str = "localhost"
    email_port: int = 587
    email_username: str = ""
    email_password: SecretStr = SecretStr("")
    email_from: str
    email_use_tls: bool = True

    frontend_url: str = "http://localhost:4000"


settings = Settings()