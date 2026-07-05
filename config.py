from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8'
    )

    database_url: str
    postgresql_test_database_url: str
    postgresql_admin_database_url: str
    
    secret_key: SecretStr
    algorithm: str
    access_token_expire_minutes: int = 30

    dummy_hash: str

    task_per_page: int


    reset_token_expire_minutes: int = 60 

    mail_server: str = "localhost"
    mail_port: int = 587
    mail_username: str = ""
    mail_password: SecretStr = SecretStr("")
    mail_from: str = "noreply@example.com"
    mail_use_tls: bool = True

    frontend_url: str = "http://localhost:8000"


settings = Settings()