import os
from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "CopyShield AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Base directories
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOADS_DIR: Path = DATA_DIR / "uploads"
    EVIDENCE_DIR: Path = DATA_DIR / "evidence"
    REPORTS_DIR: Path = DATA_DIR / "reports"
    KEYS_DIR: Path = DATA_DIR / "keys"

    # Database
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'copyshield.db'}"

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "copyshield-super-secret-key-change-in-prod-ed25519")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Detection Engine Thresholds
    TEXT_LEXICAL_THRESHOLD: float = 65.0       # SequenceMatcher / Jaccard
    TEXT_SEMANTIC_THRESHOLD: float = 70.0      # TF-IDF Cosine Similarity
    IMAGE_PHASH_MAX_HAMMING: int = 12          # Perceptual hash bit tolerance (0-64)
    IMAGE_FEATURE_MIN_MATCHES: int = 15        # ORB keypoint descriptor matches

    class Config:
        case_sensitive = True

settings = Settings()

# Ensure directories exist
for folder in [settings.DATA_DIR, settings.UPLOADS_DIR, settings.EVIDENCE_DIR, settings.REPORTS_DIR, settings.KEYS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
