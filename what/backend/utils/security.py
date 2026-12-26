"""
VARSA Shield AI — Security Utilities
Secure file inspection, hashing, sanitization, and path traversal protection.
"""
import os
import re
import hashlib
import secrets
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import current_app


def calculate_sha256(file_path_or_bytes) -> str:
    """Calculate SHA-256 hash of a file or byte buffer."""
    sha = hashlib.sha256()
    if isinstance(file_path_or_bytes, (str, Path)):
        with open(file_path_or_bytes, 'rb') as f:
            while chunk := f.read(65536):
                sha.update(chunk)
    else:
        sha.update(file_path_or_bytes)
    return sha.hexdigest()


def get_safe_filename(original_name: str, prefix: str = "") -> str:
    """
    Generate an unguessable yet recognizable server-side filename.
    Protects against directory traversal and overwrites.
    """
    clean_name = secure_filename(original_name)
    ext = Path(clean_name).suffix.lower()
    base = Path(clean_name).stem[:30]
    token = secrets.token_hex(8)
    if prefix:
        return f"{prefix}_{base}_{token}{ext}"
    return f"{base}_{token}{ext}"


def is_allowed_file(filename: str, allowed_extensions: set) -> bool:
    """Validate file extension against allowed whitelist."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in allowed_extensions


def validate_file_signature(file_bytes: bytes, filename: str) -> bool:
    """
    Validate magic numbers / file signatures to prevent disguised malicious files.
    """
    ext = Path(filename).suffix.lower()
    if not file_bytes:
        return False

    # Magic numbers
    signatures = {
        '.pdf': [b'%PDF-'],
        '.png': [b'\x89PNG\r\n\x1a\n'],
        '.jpg': [b'\xff\xd8\xff'],
        '.jpeg': [b'\xff\xd8\xff'],
        '.bmp': [b'BM'],
        '.webp': [b'RIFF'],
        '.docx': [b'PK\x03\x04'],  # Zip container
    }

    if ext in signatures:
        return any(file_bytes.startswith(sig) for sig in signatures[ext])

    # Plain text formats
    if ext in ['.txt', '.md', '.json', '.csv']:
        try:
            file_bytes.decode('utf-8')
            return True
        except UnicodeDecodeError:
            try:
                file_bytes.decode('latin-1')
                return True
            except Exception:
                return False

    return True


def sanitize_input(text: str, max_length: int = 100000) -> str:
    """Clean and strip potentially harmful content from user text."""
    if not text:
        return ""
    # Truncate to maximum length
    text = text[:max_length]
    # Remove null bytes
    text = text.replace('\x00', '')
    return text.strip()
