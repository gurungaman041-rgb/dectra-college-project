"""
VARSA Shield AI — File Handler Utility
Local storage management for uploads, references, evidence, and reports.
"""
import os
import shutil
from pathlib import Path
from flask import current_app
from backend.utils.security import get_safe_filename, calculate_sha256


class FileHandler:
    @staticmethod
    def save_upload(file_storage, folder_key='UPLOAD_FOLDER', prefix='upl') -> tuple:
        """
        Save an uploaded FileStorage object safely.
        Returns (saved_filename, full_path, file_hash, file_size).
        """
        target_dir = Path(current_app.config[folder_key])
        target_dir.mkdir(parents=True, exist_ok=True)

        original_name = file_storage.filename or 'unnamed_file'
        safe_name = get_safe_filename(original_name, prefix=prefix)
        dest_path = target_dir / safe_name

        file_storage.save(str(dest_path))
        file_size = dest_path.stat().st_size
        file_hash = calculate_sha256(dest_path)

        return safe_name, str(dest_path), file_hash, file_size

    @staticmethod
    def save_raw_text(text: str, filename: str = 'pasted_text.txt', prefix='txt') -> tuple:
        """Save pasted raw text into storage/uploads."""
        target_dir = Path(current_app.config['UPLOAD_FOLDER'])
        target_dir.mkdir(parents=True, exist_ok=True)

        safe_name = get_safe_filename(filename, prefix=prefix)
        dest_path = target_dir / safe_name

        data = text.encode('utf-8')
        with open(dest_path, 'wb') as f:
            f.write(data)

        file_size = len(data)
        file_hash = calculate_sha256(data)

        return safe_name, str(dest_path), file_hash, file_size

    @staticmethod
    def copy_to_evidence(source_path: str, evidence_id: str) -> tuple:
        """
        Archive a file into the immutable Evidence Vault.
        Returns (evidence_dest_path, sha256_hash).
        """
        src = Path(source_path)
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        evidence_dir = Path(current_app.config['EVIDENCE_FOLDER'])
        evidence_dir.mkdir(parents=True, exist_ok=True)

        dest_name = f"EVD_{evidence_id}_{src.name}"
        dest_path = evidence_dir / dest_name

        shutil.copy2(src, dest_path)
        file_hash = calculate_sha256(dest_path)

        return str(dest_path), file_hash

    @staticmethod
    def read_file_bytes(file_path: str) -> bytes:
        """Read bytes from local file."""
        with open(file_path, 'rb') as f:
            return f.read()

    @staticmethod
    def safe_delete(file_path: str) -> bool:
        """Safely delete a file if it exists."""
        try:
            p = Path(file_path)
            if p.exists() and p.is_file():
                p.unlink()
                return True
        except Exception:
            pass
        return False
