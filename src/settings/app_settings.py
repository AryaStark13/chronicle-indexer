from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class AppSettings(BaseSettings):
    hf_token: str | None = Field(default=None, description="Huggingface API Token")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
