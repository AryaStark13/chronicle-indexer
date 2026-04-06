from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class IndexerSettings(BaseSettings):
    base_image_dir: str = Field(default="../pilot_images", description="Base directory to scan for images from root directory of the project")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
