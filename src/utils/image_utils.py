import argparse
import asyncio
import colorsys
from pathlib import Path
from typing import Any

from PIL import Image as PilImage
from PIL import ImageOps
from PIL import ImageDraw

from sqlalchemy import select
from deepface import DeepFace

from src.database.core import AsyncSessionLocal
from src.database.image import Image
from src.database.face import Face
from src.database.user import User

def draw_bboxes(image_path: str, bboxes: list[dict[str, Any]]) -> PilImage.Image:
    """
    Draws a list of Bounding Boxes onto an image and returns the annotated Image.
    Uses aesthetically distinct neon colors so it's easy for the user to see.
    """
    img = PilImage.open(image_path)
    img = ImageOps.exif_transpose(img).convert("RGBA")
    draw = ImageDraw.Draw(img)
    
    # Dynamically scale the border width based on image size so huge 4k images don't have tiny borders
    outline_width = max(3, int(max(img.size) * 0.003)) 
    
    for i, bb in enumerate(bboxes):
        # Generate mathematically distinct, highly-visible neon colors for every unique face
        # using the golden ratio to offset the Hue value.
        hue = (i * 0.618033988749895) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.9, 0.95)
        box_color = (int(r * 255), int(g * 255), int(b * 255), 220)
        
        x = bb.get("x", 0)
        y = bb.get("y", 0)
        w = bb.get("w", 0)
        h = bb.get("h", 0)
        
        # Deepface format is [x, y, width, height], PIL needs [x_start, y_start, x_end, y_end]
        draw.rectangle([x, y, x + w, y + h], outline=box_color, width=outline_width)
        
        # Deepface also maps eyes, if we have them we should draw tiny red markers to see the orientation!
        left_eye = bb.get("left_eye")
        if left_eye and isinstance(left_eye, (list, tuple)) and len(left_eye) == 2:
            ex, ey = left_eye
            draw.ellipse([ex-4, ey-4, ex+4, ey+4], fill=(255, 50, 50, 255))
            
        right_eye = bb.get("right_eye")
        if right_eye and isinstance(right_eye, (list, tuple)) and len(right_eye) == 2:
            rx, ry = right_eye
            draw.ellipse([rx-4, ry-4, rx+4, ry+4], fill=(255, 50, 50, 255))

    # Re-convert to standard RGB structure to prevent OS rendering issues with Alpha channels
    return img.convert("RGB")

async def show_annotated_image(image_id: str | None = None, image_path: str | None = None) -> None:
    """
    Attempts to fetch an image from the database. If no UUID/path is provided, grabs the last processed image.
    If a path is provided but it's not in the DB, it runs DeepFace on-the-spot without caching it.
    """
    bboxes = []
    file_path = None
    
    async with AsyncSessionLocal() as session:
        if image_id:
            result = await session.execute(
                select(Image).where(Image.id == image_id)
            )
            image_record = result.scalar_one_or_none()
            if not image_record:
                raise ValueError(f"❌ Error: Image with UUID {image_id} does not exist in the Database.")
                
            file_path = image_record.file_path
            
            # Fetch the Faces
            faces_result = await session.execute(
                select(Face).where(Face.image_id == image_record.id)
            )
            faces = faces_result.scalars().all()
            bboxes = [f.bbox for f in faces if f.bbox is not None]

        elif image_path:
            file_path = image_path
            if not Path(file_path).exists():
                raise FileNotFoundError(f"❌ Target image file does not exist on disk at: {file_path}")
            
            result = await session.execute(
                select(Image).where(Image.file_path == image_path)
            )
            image_record = result.scalar_one_or_none()
            
            if image_record:
                faces_result = await session.execute(
                    select(Face).where(Face.image_id == image_record.id)
                )
                faces = faces_result.scalars().all()
                bboxes = [f.bbox for f in faces if f.bbox is not None]
                print(f"✨ Found existing database record for {image_path}...")
            else:
                print(f"⚠️ Path not found in database. Running DeepFace extraction on-the-fly...")
                try:
                    # Run DeepFace synchronously in the async loop (blocking is fine for a one-off utility)
                    df_results = DeepFace.represent(
                        img_path=str(file_path),
                        model_name="Facenet512",
                        enforce_detection=False
                    )
                    for face in df_results:
                        if face.get("face_confidence", 0) > 0.8:
                            bboxes.append(face.get("facial_area", {}))
                except Exception as e:
                    print(f"❌ DeepFace processing failed: {e}")
                    return

        else:
            # Grab the ABSOLUTE most recently indexed image as a default testing feature
            result = await session.execute(
                select(Image).order_by(Image.created_at.desc()).limit(1)
            )
            image_record = result.scalar_one_or_none()
            if not image_record:
                print("❌ No images found in database. You must run the indexer first!")
                return
        
            file_path = image_record.file_path
            
            faces_result = await session.execute(
                select(Face).where(Face.image_id == image_record.id)
            )
            faces = faces_result.scalars().all()
            bboxes = [f.bbox for f in faces if f.bbox is not None]
            
    if not Path(file_path).exists():
        print(f"❌ Image file not found natively on disk at: {file_path}")
        return

    print(f"✨ Rendering {len(bboxes)} faces in {file_path}...")
    annotated_img = draw_bboxes(file_path, bboxes)
    
    # Opens natively on MacOS Preview since User OS is Mac
    annotated_img.show(title=f"Annotated Faces: {Path(file_path).name}")
    print("✅ Opened in native Image Viewer successfully!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="View Deepface Annotated Bounding Boxes")
    
    # Automatically enforce that only ONE of these arguments can be actively sent
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--image_id", type=str, default=None, help="Specific UUID of an image in the database.")
    group.add_argument("--image_path", type=str, default=None, help="Specific raw disk path. Checked dynamically.")
    
    args = parser.parse_args()
    
    asyncio.run(show_annotated_image(args.image_id, args.image_path))
