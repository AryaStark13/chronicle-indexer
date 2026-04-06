from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class CLIPSettings(BaseSettings):
    clip_model_name: str = Field(default="clip-ViT-B-32", description="The default sentence-transformer model utilized for generic image extraction.")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
