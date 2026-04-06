import os
from functools import lru_cache
from pydantic import BaseModel
from src.settings.app_settings import AppSettings
from src.settings.postgressql_settings import PostgresSQLSettings
from src.settings.indexer_settings import IndexerSettings
from src.settings.clip_settings import CLIPSettings
from src.settings.deepface_settings import DeepFaceSettings

class Settings(BaseModel):
    app_settings: AppSettings = AppSettings()
    db_settings: PostgresSQLSettings = PostgresSQLSettings()
    indexer_settings: IndexerSettings = IndexerSettings()
    clip_settings: CLIPSettings = CLIPSettings()
    deepface_settings: DeepFaceSettings = DeepFaceSettings()

@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    
    # Inject all non-None config attributes directly into os.environ.
    # We guarantee they are uppercase so native libraries (like huggingface) can read them.
    for app_settings in settings.model_dump().values():
        for key, value in app_settings.items():
            if value is not None:
                os.environ[key.upper()] = str(value)

    return settings
