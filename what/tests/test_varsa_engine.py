"""
VARSA Shield AI — Forensic Engine & Pipeline Test Suite
Tests text similarity, image perceptual hashing, 7-stage pipeline, evidence custody, and backups.
"""
import io
import os
import unittest
from pathlib import Path
from PIL import Image, ImageDraw

from app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.models.evidence import EvidenceRecord
from backend.services.text_detection import TextSimilarityEngine
from backend.services.image_detection import ImageSimilarityEngine
from backend.services.analysis_pipeline import AnalysisPipeline
from backend.services.evidence_service import EvidenceService
from backend.services.report_service import ReportGeneratorService
from backend.services.backup_service import BackupService


class TestVarsaForensicEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app('testing')
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.app_context.pop()

    def test_01_text_similarity_algorithms(self):
        """Test exact match, near-duplicate, and unrelated text similarity."""
        engine = TextSimilarityEngine()

        sample_ref = (
            "The Responsible Artificial Intelligence Architecture Framework mandates rigorous transparency, "
            "algorithmic explainability, verifiable data provenance, and intellectual property attribution. "
            "All automated systems deploying neural models must preserve immutable cryptographic audit trails."
        )

        # 1. Exact match
        exact_res = engine.compare_documents(sample_ref, sample_ref)
        self.assertEqual(exact_res["similarity_score"], 100.0)
        self.assertEqual(exact_res["match_type"], "exact")
        self.assertEqual(exact_res["risk_level"], "high")

        # 2. Near-duplicate / partial paraphrase
        derivative_text = (
            "Our framework for Responsible Artificial Intelligence mandates rigorous transparency, "
            "explainability, verifiable data provenance, and proper copyright attribution. "
            "Systems using neural models must preserve cryptographic audit trails."
        )
        deriv_res = engine.compare_documents(derivative_text, sample_ref)
        self.assertGreater(deriv_res["similarity_score"], 40.0)
        self.assertIn(deriv_res["risk_level"], ["medium", "high"])

        # 3. Unrelated text (False positive validation)
        unrelated_text = (
            "The Mediterranean diet emphasizes abundant fruits, vegetables, legumes, nuts, "
            "unrefined cereals, and olive oil as the primary source of dietary lipids. "
            "Fish and poultry are consumed in moderate amounts."
        )
        unrelated_res = engine.compare_documents(unrelated_text, sample_ref)
        self.assertLess(unrelated_res["similarity_score"], 20.0)
        self.assertEqual(unrelated_res["risk_level"], "none")

    def test_02_image_perceptual_hashing(self):
        """Test 2D DCT pHash and difference hashing on identical, resized, and distinct images."""
        engine = ImageSimilarityEngine()

        # Create base test image
        img_a = Image.new('RGB', (200, 200), color=(15, 30, 60))
        draw_a = ImageDraw.Draw(img_a)
        draw_a.rectangle([40, 40, 160, 160], fill=(45, 212, 191))

        buf_a = io.BytesIO()
        img_a.save(buf_a, format='PNG')
        bytes_a = buf_a.getvalue()

        # Same image resized (simulating thumbnail or scaling transformation)
        img_b = img_a.resize((100, 100), Image.Resampling.LANCZOS)
        buf_b = io.BytesIO()
        img_b.save(buf_b, format='JPEG', quality=85)
        bytes_b = buf_b.getvalue()

        # Distinct image (completely different color & geometry)
        img_c = Image.new('RGB', (200, 200), color=(200, 50, 50))
        draw_c = ImageDraw.Draw(img_c)
        draw_c.ellipse([20, 20, 180, 180], fill=(255, 255, 0))
        buf_c = io.BytesIO()
        img_c.save(buf_c, format='PNG')
        bytes_c = buf_c.getvalue()

        # Compare A and B (scaled derivative)
        res_ab = engine.compare_images(bytes_a, bytes_b)
        self.assertLessEqual(res_ab["phash_distance"], 6)  # Very close distance
        self.assertGreater(res_ab["similarity_score"], 75.0)

        # Compare A and C (distinct images)
        res_ac = engine.compare_images(bytes_a, bytes_c)
        self.assertGreater(res_ac["phash_distance"], 15)
        self.assertLess(res_ac["similarity_score"], 40.0)

    def test_03_analysis_pipeline_and_evidence_vault(self):
        """Test full 7-stage pipeline, match recording, evidence sealing, and integrity check."""
        # Create test user
        user = User(full_name='Forensic Investigator', email='tester@varsashield.ai', role='user')
        user.set_password('Tester@12345')
        db.session.add(user)
        db.session.commit()

        # Seed reference
        ref_text = "Digital content integrity and copyright infringement detection requires multi-layered mathematical analysis."
        ref_path = Path(self.app.config['REFERENCE_FOLDER']) / 'test_ref.txt'
        with open(ref_path, 'w', encoding='utf-8') as f:
            f.write(ref_text)

        ref = ReferenceContent(
            reference_id='REF-TEST-001',
            content_type='text',
            file_name='test_ref.txt',
            file_path=str(ref_path),
            file_hash='test_hash',
            file_size=len(ref_text),
            content_text=ref_text,
            indexing_status='indexed',
            uploaded_by=user.id
        )
        db.session.add(ref)
        db.session.commit()

        # Create target detection
        target_path = Path(self.app.config['UPLOAD_FOLDER']) / 'target_doc.txt'
        with open(target_path, 'w', encoding='utf-8') as f:
            f.write(ref_text)  # Exact match to trigger high score

        detection = Detection(
            user_id=user.id,
            detection_type='text',
            file_name='target_doc.txt',
            file_path=str(target_path),
            file_hash='initial_hash',
            file_size=len(ref_text),
            extracted_text=ref_text,
            word_count=len(ref_text.split()),
            char_count=len(ref_text),
            status='uploaded'
        )
        db.session.add(detection)
        db.session.commit()

        # Create Analysis Job
        job = AnalysisJob(
            detection_id=detection.id,
            user_id=user.id,
            analysis_type='text',
            status='pending',
            similarity_threshold=0.20
        )
        db.session.add(job)
        db.session.commit()

        # Run 7-Stage Pipeline Synchronously
        pipeline = AnalysisPipeline(self.app)
        run_res = pipeline.run_analysis_sync(job.analysis_id)

        self.assertTrue(run_res["success"])
        self.assertEqual(detection.status, 'completed')
        self.assertEqual(job.status, 'completed')
        self.assertEqual(job.current_stage, 7)
        self.assertEqual(detection.similarity_score, 100.0)
        self.assertGreaterEqual(detection.match_count, 1)

        # Verify Evidence Vault Sealing
        evidence = EvidenceRecord.query.filter_by(detection_id=detection.id).first()
        self.assertIsNotNone(evidence)
        self.assertTrue(evidence.integrity_verified)

        # Verify Integrity Function
        verify_res = EvidenceService.verify_integrity(evidence, user_id=user.id)
        self.assertTrue(verify_res["verified"])
        self.assertEqual(verify_res["recorded_hash"], verify_res["calculated_hash"])

        # Test Report Generation
        report = ReportGeneratorService.generate_pdf_report(detection, user.id)
        self.assertIsNotNone(report)
        self.assertTrue(Path(report.file_path).exists())
        self.assertGreater(report.file_size, 1000)  # PDF file exists and has size


if __name__ == '__main__':
    unittest.main()
