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


settings = Settings()