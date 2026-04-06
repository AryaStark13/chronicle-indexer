import numpy as np
import logging
from typing import Any
from deepface import DeepFace

from src.settings.settings import get_settings

logger = logging.getLogger(__name__)

def extract_faces(img_bgr: np.ndarray) -> list[dict[str, Any]]:
    """
    Scans the visual BGR matrix with the globally configured DeepFace Detector Backend,
    aligns the crops natively, and computes vector face embeddings dynamically.
    Returns structurally guaranteed dictionaries containing bounding boxes and vectors.
    """
    deepface_settings = get_settings().deepface_settings
    
    faces_data: list[dict[str, Any]] = []
    
    try:
        df_results = DeepFace.represent(
            img_path=img_bgr,
            model_name=deepface_settings.face_recognition_model,
            detector_backend=deepface_settings.detector_backend,
            enforce_detection=deepface_settings.enforce_detection
        )
        
        for face in df_results:
            if face.get("face_confidence", 0) > deepface_settings.confidence_threshold:
                faces_data.append({
                    "bbox": face.get("facial_area", {}),
                    "embedding": face.get("embedding", [])
                })
    except Exception as e:
        logger.warning(f"DeepFace processing failed dynamically: {e}")
        
    return faces_data
