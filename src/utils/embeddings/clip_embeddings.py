from PIL import Image as PilImage
from sentence_transformers import SentenceTransformer

from src.settings.settings import get_settings

# Thread-safe global cache so we only load the heavy ML model once across the runtime.
_clip_model: SentenceTransformer | None = None

def get_clip_model() -> SentenceTransformer:
    global _clip_model
    if _clip_model is None:
        settings = get_settings()
        _clip_model = SentenceTransformer(settings.clip_settings.clip_model_name)
    return _clip_model

def generate_clip_embedding(img: PilImage.Image) -> list[float]:
    """
    Takes an opened Pillow Image structure and natively calculates
    a dense mathematical multi-modal CLIP vector embedding.
    """
    model = get_clip_model()
    return model.encode(img).tolist()
