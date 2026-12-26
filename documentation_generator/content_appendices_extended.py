"""
VARSA Shield AI — Documentation Generator Content Module (Extended Code Listings & Test Suites)
Extracts authentic source code from the project workspace and packages it into
comprehensive academic code references for Appendix C and Chapter 13.
"""
from pathlib import Path

BASE_DIR = Path(r"c:\Users\aman roman\OneDrive\Desktop\what")


def get_file_content(relative_path):
    p = BASE_DIR / relative_path
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    return f"# File not found: {relative_path}"


TEXT_DETECTION_CODE = get_file_content("backend/services/text_detection.py")
IMAGE_DETECTION_CODE = get_file_content("backend/services/image_detection.py")
EVIDENCE_SERVICE_CODE = get_file_content("backend/services/evidence_service.py")
REPORT_SERVICE_CODE = get_file_content("backend/services/report_service.py")
BACKUP_SERVICE_CODE = get_file_content("backend/services/backup_service.py")
TEST_AUTH_CODE = get_file_content("tests/test_varsa_auth.py")
TEST_ENGINE_CODE = get_file_content("tests/test_varsa_engine.py")

EXTENDED_APPENDIX_SECTIONS = [
    {
        "num": "17.5.1",
        "heading": "Text Similarity Engine Implementation Source (`text_detection.py`)",
        "body": (
            "The `TextSimilarityEngine` class implements the complete multi-algorithm textual comparison pipeline. "
            "It integrates Scikit-Learn TF-IDF vectorization with sublinear term frequency scaling, word-level k-shingling "
            "($k=4$), Jaccard set containment, Ratcliff-Obershelp lexical alignment via Python's difflib SequenceMatcher, "
            "and multi-paragraph excerpt matching.\n\n"
            "Listing 17.2 contains the complete source code of `backend/services/text_detection.py`."
        ),
        "code": {
            "caption": "Listing 17.2: Complete Source Code — `backend/services/text_detection.py`",
            "code": TEXT_DETECTION_CODE
        }
    },
    {
        "num": "17.5.2",
        "heading": "Visual Perceptual Hashing & Feature Matching Implementation (`image_detection.py`)",
        "body": (
            "The `ImageSimilarityEngine` class provides the visual forensic capability of VARSA Shield AI. It implements "
            "64-bit 2D Discrete Cosine Transform Perceptual Hashing (pHash), Gradient Difference Hashing (dHash), Average Hashing (aHash), "
            "Hamming distance bit-counting, OpenCV HSV color space histogram correlation matrices, and ORB (Oriented FAST and Rotated BRIEF) "
            "rotational keypoint matching.\n\n"
            "Listing 17.3 contains the complete source code of `backend/services/image_detection.py`."
        ),
        "code": {
            "caption": "Listing 17.3: Complete Source Code — `backend/services/image_detection.py`",
            "code": IMAGE_DETECTION_CODE
        }
    },
    {
        "num": "17.5.3",
        "heading": "Cryptographic Evidence Vault & Digital Signature Implementation (`evidence_service.py`)",
        "body": (
            "The `EvidenceService` class governs tamper-evident file preservation, chunked 64KB SHA-256 bit-level hashing, "
            "RFC 8785 canonical JSON manifest serialization, asymmetric Ed25519 digital signature signing and verification, "
            "and append-only chain of custody logging.\n\n"
            "Listing 17.4 contains the complete source code of `backend/services/evidence_service.py`."
        ),
        "code": {
            "caption": "Listing 17.4: Complete Source Code — `backend/services/evidence_service.py`",
            "code": EVIDENCE_SERVICE_CODE
        }
    },
    {
        "num": "17.5.4",
        "heading": "ReportLab Forensic PDF Dossier Compiler Implementation (`report_service.py`)",
        "body": (
            "The `ReportGeneratorService` class programmatically compiles certified, multi-page forensic dossiers using ReportLab. "
            "It generates dynamic verification QR codes, color-coded risk determination banners, target asset specifications, "
            "reference match attributions, side-by-side diff excerpts, and statutory legal disclaimers.\n\n"
            "Listing 17.5 contains the complete source code of `backend/services/report_service.py`."
        ),
        "code": {
            "caption": "Listing 17.5: Complete Source Code — `backend/services/report_service.py`",
            "code": REPORT_SERVICE_CODE
        }
    },
    {
        "num": "17.5.5",
        "heading": "SQLite Hot Online Backup Service Implementation (`backup_service.py`)",
        "body": (
            "The `BackupService` class interfaces with SQLite's native C-level Online Backup API (`src_conn.backup(dst_conn)`), "
            "allowing transaction-safe live database snapshots without service interruption or table locking. It also generates "
            "companion JSON metadata files with SHA-256 checksums and manages point-in-time state restoration.\n\n"
            "Listing 17.6 contains the complete source code of `backend/services/backup_service.py`."
        ),
        "code": {
            "caption": "Listing 17.6: Complete Source Code — `backend/services/backup_service.py`",
            "code": BACKUP_SERVICE_CODE
        }
    },
    {
        "num": "17.5.6",
        "heading": "Authentication Test Suite Source Code (`tests/test_varsa_auth.py`)",
        "body": (
            "The authentication test suite verifies user registration, duplicate email rejection, session cookie lifecycles, "
            "invalid password rejection, unauthenticated route redirection, and role-based access control.\n\n"
            "Listing 17.7 contains the complete source code of `tests/test_varsa_auth.py`."
        ),
        "code": {
            "caption": "Listing 17.7: Complete Source Code — `tests/test_varsa_auth.py`",
            "code": TEST_AUTH_CODE
        }
    },
    {
        "num": "17.5.7",
        "heading": "Forensic Engine & Full Pipeline Test Suite Source Code (`tests/test_varsa_engine.py`)",
        "body": (
            "The forensic engine test suite verifies exact verbatim text matches, paraphrased text matches, unrelated text rejection, "
            "image resizing invariance, lossy compression tolerance, end-to-end 7-stage pipeline execution, evidence sealing, "
            "and ReportLab PDF dossier generation.\n\n"
            "Listing 17.8 contains the complete source code of `tests/test_varsa_engine.py`."
        ),
        "code": {
            "caption": "Listing 17.8: Complete Source Code — `tests/test_varsa_engine.py`",
            "code": TEST_ENGINE_CODE
        }
    }
]
