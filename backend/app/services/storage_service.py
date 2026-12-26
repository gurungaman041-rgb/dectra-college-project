from pathlib import Path
from app.core.config import settings
from app.detection.parser import DocumentMediaParser

class StorageService:
    @staticmethod
    def save_upload(file_bytes: bytes, original_filename: str) -> tuple[Path, str]:
        """Saves file with content-addressable or unique prefix and returns (path, sha256)."""
        sha256 = DocumentMediaParser.compute_sha256(file_bytes)
        ext = Path(original_filename).suffix
        safe_name = f"{sha256[:16]}_{original_filename}"
        dest_path = settings.UPLOADS_DIR / safe_name
        
        with open(dest_path, "wb") as f:
            f.write(file_bytes)
            
        return dest_path, sha256

    @staticmethod
    def read_file_bytes(file_path: Path) -> bytes:
        with open(file_path, "rb") as f:
            return f.read()
