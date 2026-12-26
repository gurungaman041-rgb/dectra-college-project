"""
DECTRA — Configuration Module
"""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / 'storage'

# Load environment variables from .env (real OS environment variables take precedence)
try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=BASE_DIR / '.env', override=False)
except ImportError:
    pass


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('DECTRA_SECRET_KEY') or os.environ.get('VARSA_SECRET_KEY') or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{BASE_DIR / "storage" / "varsa_shield.db"}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # DECTRA AI (API keys loaded exclusively from environment / .env; never sent to frontend)
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
    GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY', '')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
    DECTRA_AI_PROVIDER = os.environ.get('DECTRA_AI_PROVIDER', 'gemini')
    DECTRA_AI_MODEL = os.environ.get('DECTRA_AI_MODEL', 'gemini-3.5-flash-lite')

    # File uploads
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    UPLOAD_FOLDER = str(STORAGE_DIR / 'uploads')
    REFERENCE_FOLDER = str(STORAGE_DIR / 'references')
    EVIDENCE_FOLDER = str(STORAGE_DIR / 'evidence')
    REPORT_FOLDER = str(STORAGE_DIR / 'reports')
    BACKUP_FOLDER = str(STORAGE_DIR / 'backups')
    MALWARE_QUARANTINE_FOLDER = str(STORAGE_DIR / 'malware_quarantine')
    MALWARE_REPORT_FOLDER = str(STORAGE_DIR / 'malware_reports')
    STORAGE_DIR = str(STORAGE_DIR)

    # Virus & Malware Detection settings
    MAX_MALWARE_SCAN_SIZE = 25 * 1024 * 1024  # 25 MB
    ALLOWED_MALWARE_EXTENSIONS = {
        'exe', 'dll', 'pdf', 'docx', 'xlsx', 'zip', 'rar',
        'js', 'py', 'html', 'bat', 'ps1', 'apk'
    }
    VIRUSTOTAL_API_KEY = os.environ.get('VIRUSTOTAL_API_KEY', '')

    ALLOWED_TEXT_EXTENSIONS = {'txt', 'pdf', 'docx'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp'}
    ALLOWED_CODE_EXTENSIONS = {
        'py', 'js', 'jsx', 'mjs', 'cjs', 'ts', 'tsx', 'java', 'kt', 'kts',
        'c', 'cpp', 'cc', 'cxx', 'h', 'hpp', 'cs', 'go', 'rs', 'php', 'rb',
        'swift', 'dart', 'r', 'scala', 'pl', 'lua', 'vue', 'svelte',
        'html', 'htm', 'css', 'sql', 'sh', 'ps1', 'bat', 'json', 'xml', 'yaml', 'yml', 'md', 'txt', 'ipynb'
    }
    ALLOWED_REFERENCE_EXTENSIONS = {
        'txt', 'pdf', 'docx', 'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp',
        'py', 'js', 'jsx', 'mjs', 'cjs', 'ts', 'tsx', 'java', 'kt', 'kts',
        'c', 'cpp', 'cc', 'cxx', 'h', 'hpp', 'cs', 'go', 'rs', 'php', 'rb',
        'swift', 'dart', 'r', 'scala', 'pl', 'lua', 'vue', 'svelte',
        'html', 'htm', 'css', 'sql', 'sh', 'ps1', 'bat', 'json', 'xml', 'yaml', 'yml', 'md', 'ipynb'
    }

    # Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600  # 1 hour

    # Rate limiting
    RATELIMIT_DEFAULT = "200 per hour"
    RATELIMIT_LOGIN = "10 per minute"

    # Analysis
    DEFAULT_SIMILARITY_THRESHOLD = 0.30
    MAX_ANALYSIS_WORKERS = 3
    ANALYSIS_TIMEOUT = 300  # 5 minutes

    # Evidence
    EVIDENCE_RETENTION_DAYS = 365
    HASH_ALGORITHM = 'sha256'

    # OCR
    TESSERACT_CMD = os.environ.get('TESSERACT_CMD', 'tesseract')
    OCR_LANGUAGES = 'eng'


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
