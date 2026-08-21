import os
import io
import logging
from typing import Tuple, Optional
from PIL import Image, ImageOps
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile

logger = logging.getLogger(__name__)

def optimize_and_convert_to_webp(
    image_file,
    max_size: Tuple[int, int] = (1200, 1200),
    quality: int = 85,
) -> ContentFile:
    """
    Takes an uploaded image file (JPEG, PNG, etc.), strips EXIF data for privacy,
    resizes within bounding box while preserving aspect ratio, and converts to modern WebP.
    """
    try:
        img = Image.open(image_file)
        
        # Handle EXIF orientation
        img = ImageOps.exif_transpose(img)

        # Convert RGBA to RGB with white background if not already RGB
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            alpha = img.convert("RGBA")
            bg = Image.new("RGB", alpha.size, (255, 255, 255))
            bg.paste(alpha, mask=alpha.split()[3])  # 3 is the alpha channel
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")

        # Resize if larger than max dimensions
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        # Save to WebP in-memory buffer
        buffer = io.BytesIO()
        img.save(buffer, format="WEBP", quality=quality, optimize=True)
        buffer.seek(0)

        # Build output filename with .webp extension
        base_name = os.path.splitext(getattr(image_file, "name", "image"))[0]
        webp_name = f"{base_name}.webp"

        return ContentFile(buffer.getvalue(), name=webp_name)
    except Exception as e:
        logger.error(f"Failed to optimize image: {e}")
        # If conversion fails, return original content
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        return image_file


def generate_thumbnail(
    image_file,
    size: Tuple[int, int] = (150, 150),
    quality: int = 80,
) -> ContentFile:
    """
    Generates a square cropped thumbnail in WebP format.
    """
    try:
        img = Image.open(image_file)
        img = ImageOps.exif_transpose(img)

        if img.mode != "RGB":
            img = img.convert("RGB")

        # Smart square crop (fit to center)
        thumb = ImageOps.fit(img, size, Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        thumb.save(buffer, format="WEBP", quality=quality, optimize=True)
        buffer.seek(0)

        base_name = os.path.splitext(getattr(image_file, "name", "thumb"))[0]
        thumb_name = f"{base_name}_thumb.webp"

        return ContentFile(buffer.getvalue(), name=thumb_name)
    except Exception as e:
        logger.error(f"Failed to generate thumbnail: {e}")
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        return image_file
