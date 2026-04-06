from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class PostgresSQLSettings(BaseSettings):
    POSTGRES_USER: str = Field("chronicle_user", description="Database username")
    POSTGRES_PASSWORD: str = Field("chronicle_pass", description="Database password")
    POSTGRES_DB: str = Field("chronicle", description="Database name")
    POSTGRES_HOST: str = Field("localhost", description="Database host")
    POSTGRES_PORT: int = Field(5436, description="Database port")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def database_url(self) -> str:
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
