"""
VARSA Shield AI — Video Analysis Module End-to-End Test Suite
Validates video file validation, upload constraints, corrupt video detection,
keyframe extraction, perceptual hashing, video-to-video comparison,
video-to-image comparison, pipeline execution, database persistence, and UI rendering.
"""
import os
import io
import cv2
import shutil
import tempfile
import unittest
import numpy as np
from pathlib import Path
from PIL import Image
import imagehash

from app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.models.evidence import EvidenceRecord
from backend.services.video_detection import VideoSimilarityEngine
from backend.services.analysis_pipeline import AnalysisPipeline


class TestVarsaVideoE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app('testing')
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

        # Temporary directory for synthetic video assets
        cls.temp_dir = tempfile.mkdtemp(prefix='varsa_video_test_')
        
        # 1. Generate Reference Video (2 seconds, 10 fps = 20 frames, 320x240)
        cls.ref_video_path = os.path.join(cls.temp_dir, 'reference_master.mp4')
        cls._create_synthetic_video(cls.ref_video_path, text="VARSA MASTER SHIELD", num_frames=20)

        # 2. Generate Duplicate Video (Identical visual sequence)
        cls.dup_video_path = os.path.join(cls.temp_dir, 'duplicate_target.mp4')
        cls._create_synthetic_video(cls.dup_video_path, text="VARSA MASTER SHIELD", num_frames=20)

        # 3. Generate Unrelated Video (Green vertical bars, different pattern)
        cls.unrelated_video_path = os.path.join(cls.temp_dir, 'unrelated_target.mp4')
        cls._create_synthetic_video(cls.unrelated_video_path, text="DIFFERENT ASSET UNRELATED", color=(0, 0, 180), num_frames=20, pattern='bars')

        # 4. Generate Corrupted Video (Invalid stream data)
        cls.corrupted_video_path = os.path.join(cls.temp_dir, 'corrupted_sample.mp4')
        with open(cls.corrupted_video_path, 'wb') as f:
            # MP4 box with garbage payload
            f.write(b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42' + b'\xff\x00\xfe\x01' * 50)

        # 5. Generate Zero-Byte Video
        cls.empty_video_path = os.path.join(cls.temp_dir, 'empty_sample.mp4')
        with open(cls.empty_video_path, 'wb') as f:
            pass

        # 6. Generate Reference Image that appears in the reference video
        cls.ref_image_path = os.path.join(cls.temp_dir, 'reference_seal.png')
        img = Image.new('RGB', (320, 240), color=(18, 25, 45))
        img.save(cls.ref_image_path)
        cls.ref_image_phash = str(imagehash.phash(img))

        # Seed test user
        cls.user = User(
            full_name='Video Forensics Investigator',
            email='video_auditor@varsashield.ai',
            role='user',
            is_active=True
        )
        cls.user.set_password('Investigator@2026')
        db.session.add(cls.user)
        db.session.commit()

        # Seed Reference Content records
        cls.ref_content_video = ReferenceContent(
            reference_id='REF-VID-MASTER-001',
            content_type='video',
            file_name='reference_master.mp4',
            file_path=cls.ref_video_path,
            creator_info='VARSA Media Productions',
            license_info='All Rights Reserved (Proprietary Master)',
            source_url='https://varsashield.ai/assets/master.mp4',
            uploaded_by=cls.user.id
        )
        cls.ref_content_img = ReferenceContent(
            reference_id='REF-IMG-SEAL-002',
            content_type='image',
            file_name='reference_seal.png',
            file_path=cls.ref_image_path,
            image_hash_phash=cls.ref_image_phash,
            creator_info='VARSA Legal Registry',
            license_info='Official Seal TM',
            source_url='https://varsashield.ai/assets/seal.png',
            uploaded_by=cls.user.id
        )
        db.session.add(cls.ref_content_video)
        db.session.add(cls.ref_content_img)
        db.session.commit()

    @classmethod
    def _create_synthetic_video(cls, output_path: str, text: str, color=(45, 25, 18), num_frames=20, pattern='circle'):
        width, height = 320, 240
        fps = 10.0
        # Use mp4v fourcc
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        for i in range(num_frames):
            frame = np.full((height, width, 3), color, dtype=np.uint8)
            if pattern == 'circle':
                circle_x = int(30 + (i * 12)) % width
                cv2.circle(frame, (circle_x, 120), 25, (0, 217, 255), -1)
                cv2.putText(frame, text, (15, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            else:
                for x in range(0, width, 40):
                    cv2.rectangle(frame, (x, 0), (x + 20, height), (0, 180, 0), -1)
                cv2.putText(frame, text, (15, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)
            out.write(frame)
        
        out.release()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_dir, ignore_errors=True)
        db.session.remove()
        db.drop_all()
        cls.app_context.pop()

    def setUp(self):
        self.client = self.app.test_client()
        # Log in as test investigator
        with self.client:
            self.client.post('/auth/login', data={
                'email': 'video_auditor@varsashield.ai',
                'password': 'Investigator@2026'
            }, follow_redirects=True)

    def test_01_video_metadata_extraction(self):
        """Verify OpenCV extracts frame count, resolution, duration, and codec from valid video."""
        meta = VideoSimilarityEngine.extract_metadata(self.ref_video_path)
        self.assertTrue(meta["valid"], f"Metadata extraction failed: {meta.get('error')}")
        self.assertGreaterEqual(meta["frame_count"], 15)
        self.assertEqual(meta["width"], 320)
        self.assertEqual(meta["height"], 240)
        self.assertEqual(meta["resolution"], "320x240")
        self.assertGreater(meta["duration_sec"], 0)

    def test_02_video_metadata_corrupted_handling(self):
        """Verify robust error response on corrupt, empty, and nonexistent video files."""
        corrupt_meta = VideoSimilarityEngine.extract_metadata(self.corrupted_video_path)
        self.assertFalse(corrupt_meta["valid"])
        self.assertIn("error", corrupt_meta)

        empty_meta = VideoSimilarityEngine.extract_metadata(self.empty_video_path)
        self.assertFalse(empty_meta["valid"])
        self.assertIn("empty", empty_meta["error"].lower())

        nonexistent_meta = VideoSimilarityEngine.extract_metadata("nonexistent_stream.mp4")
        self.assertFalse(nonexistent_meta["valid"])

    def test_03_keyframe_extraction_and_hashing(self):
        """Verify keyframe subsampling computes valid pHash and dHash strings."""
        kfs = VideoSimilarityEngine.extract_keyframes_and_hashes(self.ref_video_path, max_frames=8)
        self.assertGreater(len(kfs), 0)
        for kf in kfs:
            self.assertIn("phash", kf)
            self.assertIn("dhash", kf)
            self.assertIn("timestamp_sec", kf)
            self.assertEqual(len(kf["phash"]), 16)  # 64-bit hex hash

    def test_04_video_to_video_comparison(self):
        """Compare identical/duplicate video against master reference; verify >= 85% match."""
        res_dup = VideoSimilarityEngine.compare_videos(self.dup_video_path, self.ref_video_path)
        self.assertGreaterEqual(res_dup["similarity_score"], 85.0)
        self.assertIn(res_dup["match_type"], ["duplicate_video", "substantial_video_segment"])
        self.assertEqual(res_dup["risk_level"], "high")
        self.assertGreater(res_dup["matched_frames"], 0)
        self.assertGreater(len(res_dup["matched_intervals"]), 0)

        # Unrelated video comparison
        res_unrel = VideoSimilarityEngine.compare_videos(self.unrelated_video_path, self.ref_video_path)
        self.assertLess(res_unrel["similarity_score"], 40.0)
        self.assertEqual(res_unrel["match_type"], "no_match")

    def test_05_video_to_image_comparison(self):
        """Compare video keyframes against an authorized reference still image."""
        res_img = VideoSimilarityEngine.compare_video_against_image(
            video_path=self.ref_video_path,
            ref_image_path_or_bytes=self.ref_image_path,
            ref_phash=self.ref_image_phash
        )
        self.assertIn("similarity_score", res_img)
        self.assertIn("min_phash_distance", res_img)
        self.assertIn("best_match_timestamp", res_img)
        self.assertIn("matched_intervals", res_img)

    def test_06_video_upload_rejections(self):
        """Verify Flask upload rejects empty files, invalid extensions, and corrupted videos."""
        # 1. Invalid extension
        with open(self.ref_video_path, 'rb') as f:
            resp = self.client.post('/detection/video', data={
                'video_file': (io.BytesIO(f.read()), 'exploit.exe')
            }, follow_redirects=True)
            self.assertIn(b'Invalid video format', resp.data)

        # 2. Empty file
        resp_empty = self.client.post('/detection/video', data={
            'video_file': (io.BytesIO(b''), 'empty.mp4')
        }, follow_redirects=True)
        self.assertIn(b'empty', resp_empty.data.lower())

        # 3. Corrupted video
        with open(self.corrupted_video_path, 'rb') as f:
            resp_corrupt = self.client.post('/detection/video', data={
                'video_file': (io.BytesIO(f.read()), 'corrupt_upload.mp4')
            }, follow_redirects=True)
            self.assertTrue(
                b'corrupt' in resp_corrupt.data.lower() or b'header validation failed' in resp_corrupt.data.lower(),
                "Corrupted video was not rejected by endpoint"
            )

    def test_07_full_video_pipeline_and_evidence_vault(self):
        """Execute end-to-end 7-stage pipeline on duplicate video, verifying DB, Evidence Vault & UI."""
        # 1. Upload valid duplicate video via endpoint
        with open(self.dup_video_path, 'rb') as vf:
            upload_resp = self.client.post('/detection/video', data={
                'video_file': (io.BytesIO(vf.read()), 'suspect_infringing_clip.mp4')
            }, follow_redirects=False)
            self.assertEqual(upload_resp.status_code, 302)
            redirect_url = upload_resp.headers['Location']

        # Retrieve newly created detection & job
        detection = Detection.query.filter_by(detection_type='video').order_by(Detection.id.desc()).first()
        self.assertIsNotNone(detection)
        self.assertEqual(detection.detection_type, 'video')
        self.assertGreater(detection.word_count, 0)  # Contains frame count

        job = AnalysisJob.query.filter_by(detection_id=detection.id).first()
        self.assertIsNotNone(job)

        # 2. Run 7-stage pipeline
        pipeline = AnalysisPipeline()
        res = pipeline.run_analysis_sync(job.analysis_id)
        self.assertTrue(res.get("success", False), f"Video analysis pipeline did not complete successfully: {res.get('error')}")

        # 3. Verify Database Persistence
        db.session.refresh(detection)
        db.session.refresh(job)
        self.assertEqual(job.status, 'completed')
        self.assertEqual(job.current_stage, 7)
        self.assertEqual(job.progress, 100.0)
        self.assertGreaterEqual(detection.similarity_score, 75.0)

        # Verify Detection Matches
        matches = detection.matches.all()
        self.assertGreater(len(matches), 0, "No reference matches recorded in database")

        # Verify Evidence Vault Sealing
        evidence = EvidenceRecord.query.filter_by(detection_id=detection.id).first()
        self.assertIsNotNone(evidence, "Evidence was not sealed in Evidence Vault")
        self.assertIsNotNone(evidence.original_file_hash)
        self.assertEqual(evidence.evidence_status, 'preserved')

        # 4. Verify Frontend Results Page Renders Video Interval Matches
        results_resp = self.client.get(f'/results/{detection.detection_id}')
        self.assertEqual(results_resp.status_code, 200)
        self.assertIn(b'Matched Video Sequence Keyframe Intervals', results_resp.data)
        self.assertIn(b'Hamming Distance', results_resp.data)

        # 5. Verify Video Detection Workspace GET route
        workspace_resp = self.client.get('/detection/video')
        self.assertEqual(workspace_resp.status_code, 200)
        self.assertIn(b'video_preview_box', workspace_resp.data)
        self.assertIn(b'video_player_element', workspace_resp.data)


if __name__ == '__main__':
    unittest.main()
