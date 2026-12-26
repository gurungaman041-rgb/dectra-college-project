"""
VARSA Shield AI — OCR Service
Optical Character Recognition for scanned documents and embedded text in images.
Graceful degradation if Tesseract binary is not installed locally.
"""
import io
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image, ImageEnhance, ImageFilter

logger = logging.getLogger(__name__)

try:
    import pytesseract
    HAS_PYTESSERACT = True
except ImportError:
    HAS_PYTESSERACT = False


class OCRService:
    @staticmethod
    def is_available() -> bool:
        """Check if pytesseract and Tesseract engine are available."""
        if not HAS_PYTESSERACT:
            return False
        try:
            # Quick version check
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    @classmethod
    def preprocess_image(cls, img: Image.Image) -> Image.Image:
        """Enhance image contrast and sharpness for superior OCR accuracy."""
        # Convert to grayscale
        gray = img.convert('L')
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(gray)
        enhanced = enhancer.enhance(1.8)
        # Apply slight sharpening filter
        sharpened = enhanced.filter(ImageFilter.SHARPEN)
        return sharpened

    @classmethod
    def extract_text(cls, image_path_or_bytes, lang: str = 'eng') -> Dict[str, Any]:
        """
        Extract text from image using OCR.
        Returns dictionary with text, word_count, success status, and error details.
        """
        if not HAS_PYTESSERACT:
            return {
                "success": False,
                "text": "",
                "word_count": 0,
                "char_count": 0,
                "confidence": 0.0,
                "error": "pytesseract library not available"
            }

        try:
            if isinstance(image_path_or_bytes, (str, Path)):
                img = Image.open(image_path_or_bytes)
            else:
                img = Image.open(io.BytesIO(image_path_or_bytes))

            # Preprocess
            processed_img = cls.preprocess_image(img)

            # Perform OCR
            text = pytesseract.image_to_string(processed_img, lang=lang)
            clean_text = text.strip()

            words = clean_text.split()
            word_count = len(words)
            char_count = len(clean_text)

            return {
                "success": True,
                "text": clean_text,
                "word_count": word_count,
                "char_count": char_count,
                "error": None
            }
        except Exception as e:
            logger.warning(f"OCR extraction encountered an error: {e}")
            return {
                "success": False,
                "text": "",
                "word_count": 0,
                "char_count": 0,
                "error": str(e)
            }
