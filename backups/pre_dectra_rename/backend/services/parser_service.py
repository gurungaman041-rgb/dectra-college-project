"""
VARSA Shield AI — Document & Media Parser Service
Robust extraction from PDF, DOCX, TXT, and Image files.
"""
import io
import re
from pathlib import Path
from typing import Tuple, Dict, Any, Optional
from PIL import Image

try:
    import pymupdf  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class DocumentParser:
    @staticmethod
    def normalize_text(text: str) -> str:
        """Standardize newlines and normalize whitespace."""
        if not text:
            return ""
        lines = [line.strip() for line in text.splitlines()]
        return "\n".join([line for line in lines if line])

    @classmethod
    def parse_text_file(cls, file_bytes: bytes, filename: str) -> str:
        """Parse TXT or plain text format with encoding detection."""
        try:
            return cls.normalize_text(file_bytes.decode('utf-8'))
        except UnicodeDecodeError:
            try:
                return cls.normalize_text(file_bytes.decode('latin-1'))
            except Exception as e:
                raise ValueError(f"Could not decode text file: {e}")

    @classmethod
    def parse_pdf_file(cls, file_bytes: bytes) -> str:
        """Extract all textual content from PDF using PyMuPDF."""
        if not HAS_PYMUPDF:
            raise ImportError("PyMuPDF (fitz) is not installed")

        try:
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")
            pages_text = []
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    pages_text.append(f"[Page {page_num + 1}]\n{text.strip()}")
            doc.close()

            if not pages_text:
                return ""  # Scanned or image-only PDF
            return cls.normalize_text("\n\n".join(pages_text))
        except Exception as e:
            raise ValueError(f"Failed to extract PDF text: {e}")

    @classmethod
    def parse_docx_file(cls, file_bytes: bytes) -> str:
        """Extract paragraphs and tables from DOCX using python-docx."""
        if not HAS_DOCX:
            raise ImportError("python-docx is not installed")

        try:
            doc = docx.Document(io.BytesIO(file_bytes))
            content = []
            for p in doc.paragraphs:
                if p.text.strip():
                    content.append(p.text.strip())

            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([c.text.strip() for c in row.cells if c.text.strip()])
                    if row_text:
                        content.append(row_text)

            return cls.normalize_text("\n\n".join(content))
        except Exception as e:
            raise ValueError(f"Failed to extract DOCX text: {e}")

    @classmethod
    def validate_image_file(cls, file_bytes: bytes) -> Dict[str, Any]:
        """Validate and inspect image dimensions, format, and mode."""
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img.verify()
            # Reopen after verify
            img = Image.open(io.BytesIO(file_bytes))
            return {
                "valid": True,
                "width": img.width,
                "height": img.height,
                "format": img.format,
                "mode": img.mode
            }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }

    @classmethod
    def extract_content(cls, file_path_or_bytes, filename: str) -> Dict[str, Any]:
        """
        Unified extraction dispatcher.
        Returns: {
            "type": "text" | "image",
            "extracted_text": str,
            "word_count": int,
            "char_count": int,
            "metadata": dict
        }
        """
        if isinstance(file_path_or_bytes, (str, Path)):
            with open(file_path_or_bytes, 'rb') as f:
                data = f.read()
        else:
            data = file_path_or_bytes

        ext = Path(filename).suffix.lower()

        # Text types
        if ext in ['.txt', '.md', '.json', '.csv', '.py', '.html']:
            text = cls.parse_text_file(data, filename)
            words = text.split()
            return {
                "type": "text",
                "extracted_text": text,
                "word_count": len(words),
                "char_count": len(text),
                "metadata": {"format": ext[1:].upper()}
            }

        elif ext == '.pdf':
            text = cls.parse_pdf_file(data)
            words = text.split()
            return {
                "type": "text",
                "extracted_text": text,
                "word_count": len(words),
                "char_count": len(text),
                "metadata": {"format": "PDF"}
            }

        elif ext == '.docx':
            text = cls.parse_docx_file(data)
            words = text.split()
            return {
                "type": "text",
                "extracted_text": text,
                "word_count": len(words),
                "char_count": len(text),
                "metadata": {"format": "DOCX"}
            }

        elif ext in ['.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff']:
            info = cls.validate_image_file(data)
            if not info["valid"]:
                raise ValueError(f"Corrupt or invalid image: {info.get('error')}")
            return {
                "type": "image",
                "extracted_text": "",
                "word_count": 0,
                "char_count": 0,
                "metadata": info
            }

        else:
            raise ValueError(f"Unsupported file format: {ext}")
