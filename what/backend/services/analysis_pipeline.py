"""
VARSA Shield AI — 7-Stage Core Analysis Pipeline
The Heart of VARSA Shield AI:
Stage 1 – File Validation
Stage 2 – Content Extraction
Stage 3 – Content Fingerprinting
Stage 4 – Similarity Comparison
Stage 5 – Potential Match Identification
Stage 6 – Analysis Summary
Stage 7 – Evidence and Reporting

Senior Developer Optimization: Lazy-load heavy ML/CV engines so application boot is instantaneous.
"""
import json
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from flask import current_app

from backend.extensions import db
from backend.models.detection import Detection, DetectionMatch
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.models.user import User

from backend.services.notification_service import NotificationService
from backend.utils.security import calculate_sha256, validate_file_signature


class AnalysisPipeline:
    def __init__(self, app=None):
        self.app = app
        self._text_engine = None
        self._image_engine = None

    @property
    def text_engine(self):
        """Lazy load text similarity engine."""
        if self._text_engine is None:
            from backend.services.text_detection import TextSimilarityEngine
            self._text_engine = TextSimilarityEngine()
        return self._text_engine

    @property
    def image_engine(self):
        """Lazy load image similarity engine."""
        if self._image_engine is None:
            from backend.services.image_detection import ImageSimilarityEngine
            self._image_engine = ImageSimilarityEngine()
        return self._image_engine

    def run_analysis_sync(self, analysis_id: str) -> Dict[str, Any]:
        """Execute full 7-stage pipeline synchronously within active app context."""
        # Lazy imports for execution-stage services
        from backend.services.ocr_service import OCRService
        from backend.services.parser_service import DocumentParser
        from backend.services.evidence_service import EvidenceService
        from backend.services.report_service import ReportGeneratorService

        job = AnalysisJob.query.filter_by(analysis_id=analysis_id).first()
        if not job:
            return {"success": False, "error": f"Job not found: {analysis_id}"}

        detection = db.session.get(Detection, job.detection_id)
        if not detection:
            job.status = 'failed'
            job.error_message = "Associated detection record not found"
            db.session.commit()
            return {"success": False, "error": job.error_message}

        try:
            job.status = 'processing'
            job.started_at = datetime.utcnow()
            db.session.commit()

            # STAGE 1: File Validation
            job.update_stage(1, "Validating file signature and integrity")
            db.session.commit()
            time.sleep(0.3)

            file_path = Path(detection.file_path)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found on disk: {file_path}")

            with open(file_path, 'rb') as f:
                file_bytes = f.read()

            if not validate_file_signature(file_bytes, detection.file_name):
                raise ValueError("File failed security signature validation (corrupted or spoofed format)")

            current_hash = calculate_sha256(file_bytes)
            detection.file_hash = current_hash
            detection.file_size = len(file_bytes)
            db.session.commit()

            # STAGE 2: Content Extraction
            job.update_stage(2, "Extracting textual or visual content")
            db.session.commit()
            time.sleep(0.3)

            extracted_text = ""
            if detection.detection_type == 'text':
                if not detection.extracted_text:
                    parsed = DocumentParser.extract_content(file_bytes, detection.file_name)
                    extracted_text = parsed.get("extracted_text", "")
                    detection.extracted_text = extracted_text
                    detection.word_count = parsed.get("word_count", 0)
                    detection.char_count = parsed.get("char_count", 0)
                else:
                    extracted_text = detection.extracted_text
            else:
                if OCRService.is_available():
                    ocr_res = OCRService.extract_text(file_bytes)
                    if ocr_res.get("success") and ocr_res.get("text"):
                        detection.extracted_text = ocr_res["text"]
                        detection.word_count = ocr_res.get("word_count", 0)
                        detection.char_count = ocr_res.get("char_count", 0)
            db.session.commit()

            # STAGE 3: Content Fingerprinting
            job.update_stage(3, "Generating perceptual fingerprints and cryptographic hashes")
            db.session.commit()
            time.sleep(0.3)

            fingerprints = {}
            if detection.detection_type == 'image':
                fingerprints = self.image_engine.generate_fingerprints_from_bytes(file_bytes)
            else:
                fingerprints = {
                    "shingles_count": len(self.text_engine.get_k_shingles(extracted_text, k=4)),
                    "paragraphs_count": len(self.text_engine.extract_paragraphs(extracted_text))
                }

            # STAGE 4: Similarity Comparison Against Reference Index
            job.update_stage(4, "Comparing submitted content against authorized reference database")
            db.session.commit()
            time.sleep(0.4)

            references = ReferenceContent.query.filter_by(
                content_type=detection.detection_type
            ).all()

            matches_found = []
            max_similarity = 0.0

            threshold = job.similarity_threshold or 0.30

            for ref in references:
                if detection.detection_type == 'text':
                    if not ref.content_text:
                        ref_p = Path(ref.file_path)
                        if ref_p.exists():
                            with open(ref_p, 'rb') as rf:
                                ref_data = rf.read()
                            parsed_ref = DocumentParser.extract_content(ref_data, ref.file_name)
                            ref.content_text = parsed_ref.get("extracted_text", "")
                            db.session.commit()

                    if not ref.content_text:
                        continue

                    comp_res = self.text_engine.compare_documents(
                        extracted_text, ref.content_text, threshold=threshold
                    )

                    score = comp_res["similarity_score"]
                    if score >= (threshold * 100.0) or comp_res["match_type"] != "no_match":
                        matches_found.append({
                            "reference": ref,
                            "similarity_score": score,
                            "match_type": comp_res["match_type"],
                            "matched_content": comp_res["segments"][0]["reference_excerpt"] if comp_res["segments"] else ref.content_text[:400],
                            "original_content": comp_res["segments"][0]["target_excerpt"] if comp_res["segments"] else extracted_text[:400],
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

                elif detection.detection_type == 'image':
                    ref_p = Path(ref.file_path)
                    if not ref_p.exists():
                        continue

                    with open(ref_p, 'rb') as rf:
                        ref_bytes = rf.read()

                    comp_res = self.image_engine.compare_images(
                        target_path_or_bytes=file_bytes,
                        ref_path_or_bytes=ref_bytes,
                        target_phash=fingerprints.get("phash"),
                        ref_phash=ref.image_hash_phash
                    )

                    score = comp_res["similarity_score"]
                    if score >= (threshold * 100.0) or comp_res["match_type"] != "no_match":
                        matches_found.append({
                            "reference": ref,
                            "similarity_score": score,
                            "match_type": comp_res["match_type"],
                            "matched_content": f"Matched reference asset: {ref.file_name} (pHash distance: {comp_res['phash_distance']})",
                            "original_content": f"Target image asset: {detection.file_name}",
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

            # STAGE 5: Potential Match Identification & Ranking
            job.update_stage(5, "Categorizing matches and mapping verified attribution")
            db.session.commit()
            time.sleep(0.3)

            matches_found.sort(key=lambda m: m["similarity_score"], reverse=True)
            DetectionMatch.query.filter_by(detection_id=detection.id).delete()

            for m in matches_found:
                match_row = DetectionMatch(
                    detection_id=detection.id,
                    analysis_id=job.id,
                    reference_id=m["reference"].id,
                    similarity_score=m["similarity_score"],
                    match_type=m["match_type"],
                    matched_content=m["matched_content"],
                    original_content=m["original_content"],
                    comparison_data=m["comparison_data"],
                    review_status='pending'
                )
                db.session.add(match_row)

            # STAGE 6: Analysis Summary & Persistence
            job.update_stage(6, "Persisting forensic telemetry and analysis summary")
            detection.similarity_score = round(max_similarity, 2)
            detection.match_count = len(matches_found)
            detection.status = 'completed'

            results_payload = {
                "total_references_indexed": len(references),
                "potential_matches_found": len(matches_found),
                "peak_similarity_score": round(max_similarity, 2),
                "risk_category": "High Risk" if max_similarity >= 70 else ("Potential Similarity" if max_similarity >= 35 else "No Significant Match"),
                "fingerprints": fingerprints,
                "analysis_completed_at": datetime.utcnow().isoformat()
            }
            job.results_json = json.dumps(results_payload)
            db.session.commit()
            time.sleep(0.3)

            # STAGE 7: Evidence Preservation and Reporting
            job.update_stage(7, "Sealing evidence into Vault & compiling forensic PDF report")
            db.session.commit()

            top_ref = matches_found[0]["reference"] if matches_found else None

            # Preserve Evidence in Vault
            try:
                EvidenceService.preserve_evidence(
                    detection=detection,
                    user_id=detection.user_id,
                    matched_reference=top_ref,
                    similarity_score=max_similarity,
                    notes=f"Automated forensic preservation by VARSA Analysis Job {job.analysis_id}."
                )
            except Exception:
                pass

            # Generate Courtroom-Ready PDF Report
            try:
                ReportGeneratorService.generate_pdf_report(
                    detection=detection,
                    user_id=detection.user_id
                )
            except Exception:
                pass

            # Create in-app notification
            notif_title = f"Analysis Complete: {detection.file_name}"
            if max_similarity >= 70:
                notif_msg = f"High similarity match ({max_similarity:.1f}%) detected against authorized references."
                notif_type = "match_detected"
            elif max_similarity >= 35:
                notif_msg = f"Potential similarity match ({max_similarity:.1f}%) detected."
                notif_type = "match_detected"
            else:
                notif_msg = f"Analysis complete. No significant similarity matches identified."
                notif_type = "analysis_completed"

            NotificationService.create_notification(
                user_id=detection.user_id,
                notification_type=notif_type,
                title=notif_title,
                message=notif_msg,
                link=f"/results/{detection.detection_id}"
            )

            job.status = 'completed'
            job.progress = 100.0
            job.stage_name = 'Analysis Completed'
            job.completed_at = datetime.utcnow()
            db.session.commit()

            return {
                "success": True,
                "analysis_id": job.analysis_id,
                "detection_id": detection.detection_id,
                "similarity_score": detection.similarity_score,
                "matches_count": len(matches_found)
            }

        except Exception as e:
            db.session.rollback()
            job.status = 'failed'
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            detection.status = 'failed'
            db.session.commit()

            NotificationService.create_notification(
                user_id=detection.user_id,
                notification_type="analysis_failed",
                title=f"Analysis Failed: {detection.file_name}",
                message=f"Processing stopped with error: {str(e)}",
                link=f"/analysis/{job.analysis_id}"
            )

            return {"success": False, "error": str(e)}

    def run_analysis_async(self, analysis_id: str):
        """Spawn background worker thread for non-blocking analysis."""
        app = self.app or current_app._get_current_object()

        def worker():
            with app.app_context():
                pipeline = AnalysisPipeline(app)
                pipeline.run_analysis_sync(analysis_id)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        return t
