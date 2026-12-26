import sys
import io
import json
import unittest
from pathlib import Path
from PIL import Image, ImageDraw

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

# Ensure root app has path extended to backend/app if imported
try:
    import app
    if not hasattr(app, '__path__'):
        app.__path__ = [str(backend_path / "app")]
except Exception:
    pass

from app.detection.text_detector import TextSimilarityDetector
from app.detection.image_detector import ImageCopyrightDetector
from app.evidence.crypto_signer import crypto_signer, CryptoSignerService
from app.evidence.pdf_generator import PDFReportGenerator
from app.evidence.bundle_service import EvidenceBundleService
from app.core.config import settings

def test_text_similarity():
    print("\n[TEST 1] Testing Text Similarity Engine...")
    detector = TextSimilarityDetector()

    original_text = (
        "Artificial intelligence and neural network systems have radically changed software development. "
        "Engineers now leverage deep learning models with multi-head attention to analyze large codebases. "
        "Verifiable content provenance and cryptographic content fingerprinting provide forensic evidence "
        "to protect authorial intellectual property against unauthorized automated replication."
    )

    copied_text = (
        "Artificial intelligence and neural network systems have radically changed software development. "
        "Engineers now leverage deep learning models with multi-head attention to analyze large codebases. "
        "Verifiable content provenance and cryptographic content fingerprinting provide forensic evidence "
        "to protect authorial intellectual property against unauthorized automated replication."
    )

    unrelated_text = (
        "Marine biology focuses on the study of aquatic organisms in coral reefs and open oceans. "
        "Photosynthetic phytoplankton produce oxygen and form the fundamental baseline of the oceanic food web."
    )

    # 1. Exact match test
    result_copy = detector.compare_documents(copied_text, original_text)
    print(f" -> Exact Copy Score: {result_copy['overall_similarity_score']}% (Risk: {result_copy['risk_level']})")
    assert result_copy["overall_similarity_score"] >= 90.0, "Expected >=90% similarity for identical text"
    assert result_copy["risk_level"] == "high", "Expected HIGH risk level"
    assert len(result_copy["evidence_segments"]) > 0, "Expected segment excerpts"

    # 2. Unrelated text test
    result_unrelated = detector.compare_documents(unrelated_text, original_text)
    print(f" -> Unrelated Text Score: {result_unrelated['overall_similarity_score']}% (Risk: {result_unrelated['risk_level']})")
    assert result_unrelated["overall_similarity_score"] < 25.0, "Expected <25% similarity for unrelated text"
    assert result_unrelated["risk_level"] == "low", "Expected LOW risk level"
    print(" -> Text Similarity Engine: PASSED")

def test_image_perceptual_hashing():
    print("\n[TEST 2] Testing Image Perceptual Hashing Engine...")
    
    # 1. Create synthetic original image (gradient + shape)
    img_a = Image.new("RGB", (200, 200), color=(30, 60, 120))
    draw_a = ImageDraw.Draw(img_a)
    draw_a.rectangle([40, 40, 160, 160], fill=(220, 180, 50), outline=(255, 255, 255))
    draw_a.ellipse([60, 60, 140, 140], fill=(200, 50, 50))
    
    buf_a = io.BytesIO()
    img_a.save(buf_a, format="PNG")
    bytes_a = buf_a.getvalue()

    # 2. Create modified copy (scaled to 150x150, slightly compressed JPEG)
    img_b = img_a.resize((150, 150), Image.Resampling.BILINEAR)
    buf_b = io.BytesIO()
    img_b.save(buf_b, format="JPEG", quality=85)
    bytes_b = buf_b.getvalue()

    # 3. Create completely different image (green noise/stripes)
    img_c = Image.new("RGB", (200, 200), color=(10, 150, 50))
    draw_c = ImageDraw.Draw(img_c)
    draw_c.line([(0, 0), (200, 200)], fill=(255, 255, 0), width=10)
    buf_c = io.BytesIO()
    img_c.save(buf_c, format="PNG")
    bytes_c = buf_c.getvalue()

    fps_a = ImageCopyrightDetector.generate_all_fingerprints(bytes_a)
    fps_b = ImageCopyrightDetector.generate_all_fingerprints(bytes_b)
    fps_c = ImageCopyrightDetector.generate_all_fingerprints(bytes_c)

    res_modified = ImageCopyrightDetector.compare_images(bytes_b, bytes_a, fps_b["phash"], fps_a["phash"])
    print(f" -> Modified Copy Hamming Distance: {res_modified['hamming_distance']} (Score: {res_modified['overall_similarity_score']}%, Risk: {res_modified['risk_level']})")
    assert res_modified["hamming_distance"] <= settings.IMAGE_PHASH_MAX_HAMMING, f"Expected Hamming <= {settings.IMAGE_PHASH_MAX_HAMMING} for compressed copy, got {res_modified['hamming_distance']}"
    assert res_modified["overall_similarity_score"] >= 75.0, "Expected >=75% for compressed copy"

    res_diff = ImageCopyrightDetector.compare_images(bytes_c, bytes_a, fps_c["phash"], fps_a["phash"])
    print(f" -> Different Image Hamming Distance: {res_diff['hamming_distance']} (Score: {res_diff['overall_similarity_score']}%, Risk: {res_diff['risk_level']})")
    assert res_diff["hamming_distance"] > 12, "Expected Hamming > 12 for different images"
    print(" -> Image Perceptual Hashing Engine: PASSED")

def test_cryptographic_evidence_verification():
    print("\n[TEST 3] Testing Cryptographic Evidence & Tamper Detection...")
    v_code = crypto_signer.generate_verification_code()
    
    target_asset = {
        "id": "asset-test-001",
        "filename": "original_manifesto.pdf",
        "file_type": "text",
        "sha256_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "file_size_bytes": 1024
    }

    envelope = crypto_signer.create_signed_evidence_manifest(
        scan_id="scan-001",
        verification_code=v_code,
        target_asset=target_asset,
        matches=[{"similarity_score": 94.2}],
        overall_score=94.2,
        risk_level="high"
    )

    # 1. Authentic Manifest Verification
    is_valid, msg = CryptoSignerService.verify_manifest(
        manifest=envelope["manifest"],
        signature_b64=envelope["digital_signature_b64"],
        public_key_pem=envelope["public_key_pem"]
    )
    print(f" -> Authentic Verification Result: {is_valid} ({msg})")
    assert is_valid is True, "Authentic manifest must verify successfully"

    # 2. Tampered Manifest Detection
    tampered_manifest = json.loads(json.dumps(envelope["manifest"]))
    tampered_manifest["audit_evaluation"]["overall_similarity_score"] = 12.0 # Attacker tampers with score!
    
    is_tampered_valid, tampered_msg = CryptoSignerService.verify_manifest(
        manifest=tampered_manifest,
        signature_b64=envelope["digital_signature_b64"],
        public_key_pem=envelope["public_key_pem"]
    )
    print(f" -> Tampered Manifest Caught: is_valid={is_tampered_valid}")
    assert is_tampered_valid is False, "Tampered manifest MUST FAIL verification"
    print(" -> Cryptographic Evidence Engine: PASSED")

def test_pdf_report_and_bundle_generation():
    print("\n[TEST 4] Testing Forensic PDF Report & ZIP Bundle Assembly...")
    v_code = "CS-TEST-9988-1122"
    test_pdf_path = settings.REPORTS_DIR / f"Test_Report_{v_code}.pdf"

    dummy_manifest = {
        "timestamp_utc": "2026-11-06T18:00:00Z",
        "public_key_fingerprint": "A1B2C3D4E5F67890",
        "target_asset": {
            "filename": "research_draft.docx",
            "file_type": "TEXT",
            "file_size_bytes": 48210,
            "sha256_hash": "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a"
        },
        "audit_evaluation": {
            "overall_similarity_score": 88.5,
            "risk_level": "high"
        },
        "matches": [
            {
                "similarity_score": 88.5,
                "detection_method": "Hybrid Lexical + Vector Alignment",
                "evidence_segments": [
                    {
                        "target_excerpt": "The development of neural architectures has accelerated generative workflows.",
                        "reference_excerpt": "The development of neural architectures has accelerated generative workflows."
                    }
                ]
            }
        ]
    }

    PDFReportGenerator.generate_report(
        output_path=test_pdf_path,
        verification_code=v_code,
        manifest_data=dummy_manifest,
        signature_b64="DUMMY_BASE64_SIGNATURE_FOR_TESTING==",
        verification_url=f"http://127.0.0.1:8000/#verify?code={v_code}"
    )

    assert test_pdf_path.exists(), "PDF report must exist on disk"
    assert test_pdf_path.stat().st_size > 5000, "PDF report must have non-trivial size"
    print(f" -> Forensic PDF Report Generated: {test_pdf_path.name} ({test_pdf_path.stat().st_size:,} bytes)")

    # Test ZIP bundle assembly
    zip_path = EvidenceBundleService.create_evidence_zip_package(
        verification_code=v_code,
        manifest_data=dummy_manifest,
        manifest_sha256="4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
        signature_b64="DUMMY_SIG==",
        public_key_pem="-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEA\n-----END PUBLIC KEY-----",
        pdf_report_path=test_pdf_path,
        chain_of_custody=[{"action": "test_bundle"}]
    )

    assert zip_path.exists(), "Evidence ZIP package must exist"
    assert zip_path.stat().st_size > 1000, "ZIP bundle must contain packaged files"
    print(f" -> Sealed Evidence ZIP Bundle Created: {zip_path.name} ({zip_path.stat().st_size:,} bytes)")
    print(" -> PDF Report & Bundle Service: PASSED")

class TestCopyShield(unittest.TestCase):
    def test_01_text_similarity(self):
        test_text_similarity()

    def test_02_image_perceptual_hashing(self):
        test_image_perceptual_hashing()

    def test_03_cryptographic_evidence_verification(self):
        test_cryptographic_evidence_verification()

    def test_04_pdf_report_and_bundle_generation(self):
        test_pdf_report_and_bundle_generation()


if __name__ == "__main__":
    print("=" * 60)
    print("  RUNNING COPYSHIELD AI SENIOR ARCHITECT TEST SUITE")
    print("=" * 60)
    unittest.main()
