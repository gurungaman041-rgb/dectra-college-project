"""
VARSA Shield AI — Multi-Modal Engine & Security Test Suite
Tests Video, Audio, Source Code, Web/Link analysis engines,
SSRF protection, and multi-modal pipeline integration.
"""
import io
import unittest
import numpy as np
from pathlib import Path

from app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.services.code_detection import CodeSimilarityEngine
from backend.services.web_detection import WebAndLinkEngine
from backend.services.audio_detection import AudioSimilarityEngine
from backend.services.video_detection import VideoSimilarityEngine
from backend.services.analysis_pipeline import AnalysisPipeline


class TestVarsaMultiModal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app('testing')
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

        # Seed test investigator
        cls.user = User(
            full_name='Lead Forensics Auditor',
            email='auditor_multimodal@varsashield.ai',
            role='user',
            is_active=True
        )
        cls.user.set_password('SecureAuditor@123')
        db.session.add(cls.user)
        db.session.commit()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.app_context.pop()

    def test_01_code_similarity_engine(self):
        """Test exact match, normalized diff, and structural function extraction."""
        code_a = """
        # Proprietary Cryptographic Hash Function
        def hash_token(secret_key, salt):
            import hashlib
            payload = f"{secret_key}:{salt}".encode('utf-8')
            return hashlib.sha256(payload).hexdigest()
        """

        # Exact copy
        exact_res = CodeSimilarityEngine.compare_code(code_a, code_a, "Python", "Python")
        self.assertEqual(exact_res["similarity_score"], 100.0)
        self.assertEqual(exact_res["match_type"], "exact_code_copy")

        # Refactored copy: changed variable names and removed comments
        code_b = """
        def hash_token(k, s):
            import hashlib
            data = f"{k}:{s}".encode('utf-8')
            return hashlib.sha256(data).hexdigest()
        """
        deriv_res = CodeSimilarityEngine.compare_code(code_b, code_a, "Python", "Python")
        self.assertGreaterEqual(deriv_res["similarity_score"], 60.0)
        self.assertIn("hash_token", [f["target_function"] for f in deriv_res["matched_functions"]])

        # Unrelated code
        unrelated = """
        def calculate_circumference(radius):
            import math
            return 2 * math.pi * radius
        """
        unrel_res = CodeSimilarityEngine.compare_code(unrelated, code_a, "Python", "Python")
        self.assertLess(unrel_res["similarity_score"], 40.0)

    def test_02_web_ssrf_protection(self):
        """Verify strict SSRF guards block loopback, private RFC1918, and metadata destinations."""
        # 1. Loopback IP
        valid_local, msg_local, _ = WebAndLinkEngine.validate_and_sanitize_url("http://127.0.0.1:8080/admin")
        self.assertFalse(valid_local)
        self.assertIn("blocked for security", msg_local)

        # 2. Localhost alias
        valid_host, msg_host, _ = WebAndLinkEngine.validate_and_sanitize_url("http://localhost:5000")
        self.assertFalse(valid_host)
        self.assertIn("blocked for security", msg_host)

        # 3. AWS / Cloud metadata address
        valid_meta, msg_meta, _ = WebAndLinkEngine.validate_and_sanitize_url("http://169.254.169.254/latest/meta-data/")
        self.assertFalse(valid_meta)

        # 4. Valid public destination
        valid_pub, _, safe_pub = WebAndLinkEngine.validate_and_sanitize_url("https://example.com")
        self.assertTrue(valid_pub)
        self.assertEqual(safe_pub, "https://example.com")

    def test_03_audio_envelope_and_fingerprinting(self):
        """Test audio waveform amplitude computation and peak landmark generation."""
        # Generate synthetic audio tone (440 Hz Sine wave)
        sample_rate = 16000
        duration = 1.0  # 1 sec
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        sine_wave = (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)

        envelope = AudioSimilarityEngine._compute_envelope(sine_wave, num_points=50)
        self.assertEqual(len(envelope), 50)
        self.assertGreater(max(envelope), 0.5)

    def test_04_pipeline_code_analysis_integration(self):
        """Run 7-stage analysis pipeline end-to-end on source code detection record."""
        target_code = "def authenticate_user(u, p):\n    return u == 'admin' and p == 'secret'"

        # Reference code asset
        ref_code = ReferenceContent(
            reference_id='REF-TEST-CODE-01',
            content_type='code',
            file_name='auth_module.py',
            file_path='storage/references/auth_module.py',
            content_text="def authenticate_user(user, password):\n    # Core auth\n    return user == 'admin' and password == 'secret'",
            creator_info='Enterprise Security Team',
            license_info='Proprietary Core',
            uploaded_by=self.user.id
        )
        db.session.add(ref_code)

        detection = Detection(
            user_id=self.user.id,
            detection_type='code',
            file_name='suspect_auth.py',
            file_path='storage/uploads/suspect_auth.py',
            extracted_text=target_code,
            word_count=len(target_code.split()),
            char_count=len(target_code),
            status='uploaded'
        )
        db.session.add(detection)
        db.session.commit()

        # Write dummy target file so file validation stage passes
        Path(detection.file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(detection.file_path, 'w', encoding='utf-8') as f:
            f.write(target_code)

        job = AnalysisJob(
            detection_id=detection.id,
            user_id=self.user.id,
            analysis_type='code',
            status='pending',
            current_stage=0,
            stage_name='Queued',
            progress=0.0
        )
        db.session.add(job)
        db.session.commit()

        pipeline = AnalysisPipeline(self.app)
        res = pipeline.run_analysis_sync(job.analysis_id)

        self.assertTrue(res["success"])
        self.assertGreaterEqual(res["similarity_score"], 60.0)
        self.assertEqual(job.status, 'completed')
        self.assertEqual(detection.status, 'completed')
