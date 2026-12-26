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
    Protects against directory traversal and overwrites while preserving extensions.
    """
    orig_path = Path(original_name or "file")
    raw_ext = orig_path.suffix.lower()
    safe_ext = re.sub(r'[^a-z0-9.]', '', raw_ext)
    if safe_ext and not safe_ext.startswith('.'):
        safe_ext = f".{safe_ext}"

    clean_stem = secure_filename(orig_path.stem)[:30]
    if not clean_stem:
        clean_stem = "file"

    token = secrets.token_hex(8)
    if prefix:
        return f"{prefix}_{clean_stem}_{token}{safe_ext}"
    return f"{clean_stem}_{token}{safe_ext}"


def decode_text_bytes(file_bytes: bytes) -> str:
    """Decode text/source-code bytes cleanly, supporting UTF-8 BOM, UTF-16, UTF-32, and legacy encodings."""
    if not file_bytes:
        return ""

    if file_bytes.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
        try:
            return file_bytes.decode('utf-32')
        except UnicodeDecodeError:
            pass
    if file_bytes.startswith((b'\xff\xfe', b'\xfe\xff')):
        try:
            return file_bytes.decode('utf-16')
        except UnicodeDecodeError:
            pass
    if file_bytes.startswith(b'\xef\xbb\xbf'):
        try:
            return file_bytes.decode('utf-8-sig')
        except UnicodeDecodeError:
            pass

    for encoding in ('utf-8', 'cp1252'):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

    return file_bytes.decode('latin-1', errors='replace')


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
        # Audio signatures
        '.wav': [b'RIFF'],
        '.mp3': [b'ID3', b'\xff\xfb', b'\xff\xf3', b'\xff\xf2'],
        '.ogg': [b'OggS'],
        '.flac': [b'fLaC'],
        # Video signatures
        '.mp4': [b'ftyp'],
        '.mkv': [b'\x1a\x45\xdf\xa3'],
        '.webm': [b'\x1a\x45\xdf\xa3'],
        '.avi': [b'RIFF'],
        '.mov': [b'ftyp', b'moov', b'mdat', b'wide'],
    }

    if ext in signatures:
        return any(file_bytes.startswith(sig) or (sig in file_bytes[:32]) for sig in signatures[ext])

    # Plain text and Source code formats
    code_extensions = {
        '.txt', '.md', '.json', '.csv', '.xml', '.yaml', '.yml', '.ipynb',
        '.py', '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.java', '.kt', '.kts',
        '.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.cs', '.go', '.rs', '.php',
        '.rb', '.swift', '.dart', '.r', '.scala', '.pl', '.lua', '.vue', '.svelte',
        '.html', '.htm', '.css', '.sql', '.sh', '.ps1', '.bat'
    }
    if ext in code_extensions:
        # Allow UTF-16 / UTF-32 BOM encoded source files
        if file_bytes.startswith((b'\xff\xfe', b'\xfe\xff', b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
            try:
                decode_text_bytes(file_bytes)
                return True
            except Exception:
                return False
        # Reject disguised binary files containing raw NUL bytes
        if b'\x00' in file_bytes:
            return False
        try:
            decode_text_bytes(file_bytes)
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
