import hashlib
from pathlib import Path
from typing import Tuple, Optional
import pymupdf
import docx
from PIL import Image
import io

class DocumentMediaParser:
    @staticmethod
    def compute_sha256(data_bytes: bytes) -> str:
        return hashlib.sha256(data_bytes).hexdigest()

    @classmethod
    def parse_file(cls, file_bytes: bytes, filename: str, mime_type: str) -> Tuple[str, Optional[str]]:
        """
        Returns:
            Tuple[file_type, extracted_content]
            file_type: 'text' or 'image'
            extracted_content: string for text files, or None for images
        """
        ext = Path(filename).suffix.lower()

        # 1. Plain text formats
        if ext in [".txt", ".md", ".json", ".csv", ".py", ".js", ".html"] or "text/" in mime_type:
            try:
                text = file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                text = file_bytes.decode("latin-1", errors="replace")
            return "text", cls._normalize_text(text)

        # 2. PDF Documents
        elif ext == ".pdf" or mime_type == "application/pdf":
            try:
                doc = pymupdf.open(stream=file_bytes, filetype="pdf")
                pages_text = []
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    text = page.get_text()
                    if text.strip():
                        pages_text.append(f"[Page {page_num + 1}]\n{text.strip()}")
                doc.close()
                extracted = "\n\n".join(pages_text)
                return "text", cls._normalize_text(extracted)
            except Exception as e:
                # Fallback to binary decode error handling
                return "text", f"Error parsing PDF: {str(e)}"

        # 3. Microsoft Word Documents (.docx)
        elif ext == ".docx" or "wordprocessingml" in mime_type:
            try:
                doc = docx.Document(io.BytesIO(file_bytes))
                paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
                extracted = "\n\n".join(paras)
                return "text", cls._normalize_text(extracted)
            except Exception as e:
                return "text", f"Error parsing DOCX: {str(e)}"

        # 4. Images
        elif ext in [".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"] or "image/" in mime_type:
            try:
                # Validate image can be opened
                img = Image.open(io.BytesIO(file_bytes))
                img.verify()
                return "image", None
            except Exception as e:
                raise ValueError(f"Corrupt or invalid image file: {str(e)}")

        else:
            # Fallback treat as text if possible
            try:
                text = file_bytes.decode("utf-8")
                return "text", cls._normalize_text(text)
            except Exception:
                raise ValueError(f"Unsupported file format: {ext} ({mime_type})")

    @staticmethod
    def _normalize_text(text: str) -> str:
        # Standardize newlines and normalize multiple whitespace
        lines = [line.strip() for line in text.splitlines()]
        clean_text = "\n".join([line for line in lines if line])
        return clean_text
