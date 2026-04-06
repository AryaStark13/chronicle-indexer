import asyncio
import logging
import os
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.settings.settings import get_settings

settings = get_settings()

from PIL import Image as PilImage
from PIL import ImageOps
import numpy as np

from src.utils.embeddings.clip_embeddings import generate_clip_embedding
from src.utils.embeddings.face_embeddings import extract_faces

from tqdm import tqdm

from sqlalchemy.exc import SQLAlchemyError

from src.database.core import AsyncSessionLocal
from src.database.user import User
from src.database.image import Image
from src.database.face import Face

# Configure logging
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Constants
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

def discover_images(base_dir: Path, indexed_paths: set[str]):
    """Recursively discover image files, yielding them progressively."""
    if not base_dir.exists():
        logger.warning(f"Directory {base_dir} does not exist.")
        return

    for root, _, files in os.walk(base_dir):
        for file in files:
            path = Path(root) / file
            if path.suffix.lower() in ALLOWED_EXTENSIONS:
                if str(path) in indexed_paths:
                    continue
                yield path

def extract_metadata(image_path: Path) -> dict[str, Any]:
    """Extract width, height, aspect ratio, and EXIF timestamp from an image."""
    result: dict[str, Any] = {
        "width": None,
        "height": None,
        "aspect_ratio": None,
        "timestamp": None
    }
    
    with PilImage.open(image_path) as img:
        # Respect EXIF rotation dynamically if it exists
        img = ImageOps.exif_transpose(img)
        
        width, height = img.size
        result["width"] = width
        result["height"] = height
        if height > 0:
            result["aspect_ratio"] = width / height
        
        # Extract EXIF date (DateTimeOriginal is tag 36867)
        exif_data = img.getexif()
        date_str = None
        if exif_data is not None:
            date_str = exif_data.get(36867)
            
        if date_str and isinstance(date_str, str):
            try:
                # EXIF format is usually YYYY:MM:DD HH:MM:SS
                dt = datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S")
                result["timestamp"] = dt.replace(tzinfo=timezone.utc)
            except ValueError:
                logger.warning(f"Failed to parse EXIF date '{date_str}' for {image_path}")

    # Fallback to file creation/modification time if EXIF is missing
    if not result["timestamp"]:
        ctime = os.path.getctime(image_path)
        dt = datetime.fromtimestamp(ctime, tz=timezone.utc)
        result["timestamp"] = dt
        
    return result

def extract_ai_embeddings(image_path: Path) -> dict[str, Any]:
    """Run CLIP and DeepFace extraction."""
    # CLIP
    with PilImage.open(image_path) as img:
        # Respect EXIF rotation dynamically if it exists
        img = ImageOps.exif_transpose(img)
        if img.mode != "RGB":
            img = img.convert("RGB")
            
        clip_emb = generate_clip_embedding(img)
        
        # DeepFace internally binds to OpenCV, which reads memory natively as BGR arrays.
        img_array = np.array(img)
        img_bgr = img_array[:, :, ::-1] # Swaps RGB matrix cleanly mapping to BGR
    
    # DeepFace
    faces_data = extract_faces(img_bgr)
        
    return {
        "clip_embedding": clip_emb,
        "faces": faces_data
    }

async def process_single_image(image_path: Path) -> tuple[bool, int, str]:
    """Process a single image, run extractions, and commit to database. Returns (success, faces_count, error)."""
    logger.debug(f"Processing {image_path}")
    
    try:
        # Run CPU-bound extraction tasks in a thread pool
        metadata = await asyncio.to_thread(extract_metadata, image_path)
        ai_data = await asyncio.to_thread(extract_ai_embeddings, image_path)
        
        async with AsyncSessionLocal() as session:
            try:
                # Create Image record
                new_image = Image(
                    file_path=str(image_path),
                    width=metadata["width"],
                    height=metadata["height"],
                    aspect_ratio=metadata["aspect_ratio"],
                    timestamp=metadata["timestamp"],
                    clip_embedding=ai_data["clip_embedding"]
                )
                session.add(new_image)
                await session.flush() # Flush to get new_image.id assigned
                
                # Create related Face records
                faces_count = len(ai_data["faces"])
                for face_data in ai_data["faces"]:
                    new_face = Face(
                        image_id=new_image.id,
                        user_id=None, # Remains null until identity mapping
                        bbox=face_data["bbox"],
                        face_embedding=face_data["embedding"]
                    )
                    session.add(new_face)
                    
                await session.commit()
                logger.debug(f"Successfully committed index for {image_path}")
                return True, faces_count, ""
                
            except SQLAlchemyError as db_err:
                await session.rollback()
                logger.error(f"Database error for {image_path}: {db_err}")
                return False, 0, f"Database Error: {db_err}"
                
    except Exception as e:
        logger.error(f"Failed to process image {image_path}: {e}")
        return False, 0, str(e)

async def main() -> None:
    """Main runner function."""
    parser = argparse.ArgumentParser(description="Chronicle Image Indexer")
    parser.add_argument("--limit", type=int, default=None, help="Max number of new images to index (default: All images recursively)")
    args = parser.parse_args()

    # Path to the actual repository root (image-indexing)
    project_root = os.getcwd()
    base_dir_setting = settings.indexer_settings.base_image_dir
    pilot_images_dir = Path(base_dir_setting)
    if not pilot_images_dir.is_absolute():
        pilot_images_dir = project_root / pilot_images_dir
    
    logger.info(f"Scanning for images in {pilot_images_dir}")
    
    # Fetch already indexed images to safely skip them
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(Image.file_path))
        indexed_paths = set(row[0] for row in result.all())
        logger.info(f"Found {len(indexed_paths)} already indexed images in the database.")

    generator = discover_images(pilot_images_dir, indexed_paths)
    success_count = 0
    fail_count = 0
    total_faces = 0
    error_log = []
    
    with tqdm(total=args.limit, desc="Indexing Images", unit="img") as pbar:
        for img_path in generator:
            if args.limit is not None and success_count >= args.limit:
                break
                
            pbar.set_postfix({"file": img_path.name})
            success, faces_extracted, err_msg = await process_single_image(img_path)
            
            if success:
                success_count += 1
                total_faces += faces_extracted
                pbar.update(1)
            else:
                fail_count += 1
                error_log.append(f"{img_path.name}: {err_msg}")
                
    # Terminal Execution Summary
    print("\n" + "="*50)
    print("🎯 INDEXER RUN SUMMARY")
    print("="*50)
    print(f"✅ Successfully Indexed:  {success_count} images")
    print(f"🤖 Total Faces Found:     {total_faces} faces")
    print(f"❌ Failed to Process:     {fail_count} images")
    
    if error_log:
        print("\n⚠️  ERRORS ENCOUNTERED:")
        for err in error_log[:10]:
            print(f"  - {err}")
        if len(error_log) > 10:
            print(f"  ... and {len(error_log) - 10} more errors muted.")
    print("="*50 + "\n")

if __name__ == "__main__":
    asyncio.run(main())


