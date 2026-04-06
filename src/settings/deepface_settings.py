from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class DeepFaceSettings(BaseSettings):
    face_recognition_model: str = Field(default="Facenet512", description="The neural net architecture calculating embedding vectors.")
    confidence_threshold: float = Field(default=0.8, description="Minimum deepface detection confidence to successfully save a face.")
    enforce_detection: bool = Field(default=False, description="Whether to aggressively fail if zero faces are found.")
    detector_backend: str = Field(default="retinaface", description="The backend architecture parsing image geometry for bounding boxes.")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
