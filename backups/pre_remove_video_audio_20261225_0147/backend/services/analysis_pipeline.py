"""
VARSA Shield AI — 7-Stage Core Analysis Pipeline
Multi-Modal Forensic Pipeline supporting:
- Text & Documents (TF-IDF, Shingles, Paragraph Alignment)
- Visual Images (pHash, dHash, HSV Correlation, ORB)
- Video Analysis (Keyframe Perceptual Sequences, Timeline Matching)
- Audio & Music (Acoustic Landmark Fingerprinting, FFT, Waveform Cross-Correlation)
- Source Code (Normalized Tokens, Python AST, Duplicate Function Detection, Line Diff)
- Website & Link Forensics (SSRF-Safe Ingest, DOM Content, Domain Graph)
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
from backend.utils.security import calculate_sha256, validate_file_signature, decode_text_bytes


class AnalysisPipeline:
    def __init__(self, app=None):
        self.app = app
        self._text_engine = None
        self._image_engine = None
        self._video_engine = None
        self._audio_engine = None
        self._code_engine = None
        self._web_engine = None

    @property
    def text_engine(self):
        if self._text_engine is None:
            from backend.services.text_detection import TextSimilarityEngine
            self._text_engine = TextSimilarityEngine()
        return self._text_engine

    @property
    def image_engine(self):
        if self._image_engine is None:
            from backend.services.image_detection import ImageSimilarityEngine
            self._image_engine = ImageSimilarityEngine()
        return self._image_engine

    @property
    def video_engine(self):
        if self._video_engine is None:
            from backend.services.video_detection import VideoSimilarityEngine
            self._video_engine = VideoSimilarityEngine()
        return self._video_engine

    @property
    def audio_engine(self):
        if self._audio_engine is None:
            from backend.services.audio_detection import AudioSimilarityEngine
            self._audio_engine = AudioSimilarityEngine()
        return self._audio_engine

    @property
    def code_engine(self):
        if self._code_engine is None:
            from backend.services.code_detection import CodeSimilarityEngine
            self._code_engine = CodeSimilarityEngine()
        return self._code_engine

    @property
    def web_engine(self):
        if self._web_engine is None:
            from backend.services.web_detection import WebAndLinkEngine
            self._web_engine = WebAndLinkEngine()
        return self._web_engine

    def run_analysis_sync(self, analysis_id: str) -> Dict[str, Any]:
        """Execute full 7-stage pipeline synchronously within active app context."""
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
            job.update_stage(1, "Validating file signature and cryptographic integrity")
            db.session.commit()
            time.sleep(0.2)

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
            job.update_stage(2, f"Extracting {detection.detection_type} forensic telemetry")
            db.session.commit()
            time.sleep(0.2)

            extracted_text = detection.extracted_text or ""
            video_meta = {}
            audio_meta = {}

            if detection.detection_type == 'text':
                if not extracted_text:
                    parsed = DocumentParser.extract_content(file_bytes, detection.file_name)
                    extracted_text = parsed.get("extracted_text", "")
                    detection.extracted_text = extracted_text
                    detection.word_count = parsed.get("word_count", 0)
                    detection.char_count = parsed.get("char_count", 0)
            elif detection.detection_type == 'image':
                if OCRService.is_available():
                    ocr_res = OCRService.extract_text(file_bytes)
                    if ocr_res.get("success") and ocr_res.get("text"):
                        detection.extracted_text = ocr_res["text"]
                        detection.word_count = ocr_res.get("word_count", 0)
                        detection.char_count = ocr_res.get("char_count", 0)
            elif detection.detection_type == 'video':
                video_meta = self.video_engine.extract_metadata(str(file_path))
                if not video_meta.get("valid", False) or video_meta.get("frame_count", 0) <= 0:
                    raise ValueError(f"Corrupted or invalid video file: {video_meta.get('error', 'Unable to decode frames')}")
                detection.extracted_text = f"VIDEO ASSET: {detection.file_name} | Res: {video_meta.get('resolution')} | Duration: {video_meta.get('duration_formatted')} | Codec: {video_meta.get('codec')}"
                detection.word_count = video_meta.get("frame_count", 0)
                detection.char_count = int(video_meta.get("duration_sec", 0))
            elif detection.detection_type == 'audio':
                audio_meta = self.audio_engine.extract_metadata_and_waveform(str(file_path))
                detection.extracted_text = f"AUDIO ASSET: {detection.file_name} | Format: {audio_meta.get('format')} | Duration: {audio_meta.get('duration_formatted')} | Sample Rate: {audio_meta.get('sample_rate')} Hz"
            elif detection.detection_type == 'code':
                if not extracted_text:
                    extracted_text = decode_text_bytes(file_bytes).replace('\x00', '')
                    detection.extracted_text = extracted_text
                    detection.word_count = len(extracted_text.split())
                    detection.char_count = len(extracted_text)

            db.session.commit()

            # STAGE 3: Content Fingerprinting
            job.update_stage(3, f"Generating {detection.detection_type} perceptual fingerprints & landmarks")
            db.session.commit()
            time.sleep(0.2)

            fingerprints = {}
            if detection.detection_type == 'image':
                fingerprints = self.image_engine.generate_fingerprints_from_bytes(file_bytes)
            elif detection.detection_type == 'video':
                kfs = self.video_engine.extract_keyframes_and_hashes(str(file_path))
                fingerprints = {
                    "keyframes_count": len(kfs),
                    "video_metadata": video_meta,
                    "keyframe_hashes": [k["phash"] for k in kfs[:8]]
                }
            elif detection.detection_type == 'audio':
                afp = self.audio_engine.generate_acoustic_fingerprint(str(file_path))
                fingerprints = {
                    "landmarks_count": afp["landmarks_count"],
                    "duration_sec": afp["duration_sec"],
                    "waveform": afp["waveform"]
                }
            elif detection.detection_type == 'code':
                lang = self.code_engine.detect_language(detection.file_name, extracted_text)
                fingerprints = {
                    "language": lang,
                    "lines_count": len(extracted_text.splitlines()),
                    "tokens_count": len(self.code_engine.tokenize_identifier_normalized(extracted_text, lang)),
                    "functions": [f["name"] for f in self.code_engine.extract_functions(extracted_text, lang)]
                }
            else:
                fingerprints = {
                    "shingles_count": len(self.text_engine.get_k_shingles(extracted_text, k=4)),
                    "paragraphs_count": len(self.text_engine.extract_paragraphs(extracted_text))
                }

            # STAGE 4: Similarity Comparison Against Reference Index
            job.update_stage(4, "Comparing submitted content against authorized reference database")
            db.session.commit()
            time.sleep(0.3)

            if detection.detection_type == 'code' and not current_app.config.get('TESTING'):
                try:
                    from backend.utils.seed_data import ensure_public_code_corpus
                    ensure_public_code_corpus()
                except Exception:
                    pass

            # Query relevant references
            if detection.detection_type in ('website', 'link'):
                references = ReferenceContent.query.filter(
                    ReferenceContent.content_type.in_([detection.detection_type, 'text', 'website', 'link'])
                ).all()
            elif detection.detection_type == 'video':
                references = ReferenceContent.query.filter(
                    ReferenceContent.content_type.in_(['video', 'image'])
                ).all()
            else:
                references = ReferenceContent.query.filter_by(
                    content_type=detection.detection_type
                ).all()

            matches_found = []
            max_similarity = 0.0
            threshold = job.similarity_threshold or 0.30
            search_scope = None

            for ref in references:
                ref_p = Path(ref.file_path)

                if detection.detection_type == 'text':
                    if not ref.content_text and ref_p.exists():
                        with open(ref_p, 'rb') as rf:
                            parsed_ref = DocumentParser.extract_content(rf.read(), ref.file_name)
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
                            "matched_content": comp_res["segments"][0]["reference_excerpt"] if comp_res.get("segments") else ref.content_text[:400],
                            "original_content": comp_res["segments"][0]["target_excerpt"] if comp_res.get("segments") else extracted_text[:400],
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

                elif detection.detection_type == 'image':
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

                elif detection.detection_type == 'video':
                    if not ref_p.exists():
                        continue
                    if ref.content_type == 'image':
                        with open(ref_p, 'rb') as rf:
                            ref_img_bytes = rf.read()
                        comp_res = self.video_engine.compare_video_against_image(
                            video_path=str(file_path),
                            ref_image_path_or_bytes=ref_img_bytes,
                            ref_phash=ref.image_hash_phash,
                            threshold=threshold
                        )
                        score = comp_res["similarity_score"]
                        if score >= (threshold * 100.0) or comp_res["match_type"] != "no_match":
                            matches_found.append({
                                "reference": ref,
                                "similarity_score": score,
                                "match_type": comp_res["match_type"],
                                "matched_content": f"Matched reference image: {ref.file_name} in video keyframes (min Hamming distance: {comp_res.get('min_phash_distance', 64)} bits)",
                                "original_content": f"Target video: {detection.file_name} at timestamp {comp_res.get('best_match_timestamp', '00:00')}",
                                "comparison_data": json.dumps(comp_res, default=str)
                            })
                            if score > max_similarity:
                                max_similarity = score
                    else:
                        comp_res = self.video_engine.compare_videos(
                            str(file_path), str(ref_p), threshold=threshold
                        )
                        score = comp_res["similarity_score"]
                        if score >= (threshold * 100.0) or comp_res["match_type"] != "no_match":
                            matches_found.append({
                                "reference": ref,
                                "similarity_score": score,
                                "match_type": comp_res["match_type"],
                                "matched_content": f"Matched reference video: {ref.file_name} ({comp_res.get('matched_frames', 0)} frames matched)",
                                "original_content": f"Target video: {detection.file_name}",
                                "comparison_data": json.dumps(comp_res, default=str)
                            })
                            if score > max_similarity:
                                max_similarity = score

                elif detection.detection_type == 'audio':
                    if not ref_p.exists():
                        continue
                    comp_res = self.audio_engine.compare_audio(
                        str(file_path), str(ref_p), threshold=threshold
                    )
                    score = comp_res["similarity_score"]
                    if score >= (threshold * 100.0) or comp_res["match_type"] != "no_match":
                        matches_found.append({
                            "reference": ref,
                            "similarity_score": score,
                            "match_type": comp_res["match_type"],
                            "matched_content": f"Matched reference track: {ref.file_name} ({comp_res.get('matched_landmarks_count', 0)} acoustic landmarks)",
                            "original_content": f"Target audio: {detection.file_name}",
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

                elif detection.detection_type == 'code':
                    if not ref.content_text and ref_p.exists():
                        with open(ref_p, 'rb') as rf:
                            ref.content_text = decode_text_bytes(rf.read()).replace('\x00', '')
                        db.session.commit()

                    if not ref.content_text:
                        continue

                    target_lang = self.code_engine.detect_language(detection.file_name, extracted_text)
                    ref_lang = self.code_engine.detect_language(ref.file_name, ref.content_text)

                    comp_res = self.code_engine.compare_code(
                        extracted_text, ref.content_text, target_lang=target_lang, reference_lang=ref_lang, threshold=threshold
                    )
                    score = comp_res["similarity_score"]
                    if score >= (threshold * 100.0) and comp_res.get("detection_status_code") != "no_match":
                        comp_res["source_origin"] = "local_corpus"
                        comp_res["source_platform"] = self._infer_source_platform(ref.source_url, ref.description)
                        comp_res["repository_name"] = ref.description or ref.file_name
                        comp_res["source_url"] = ref.source_url or ""
                        comp_res["creator_info"] = ref.creator_info or "Unknown"
                        comp_res["license_info"] = ref.license_info or "Unspecified"
                        comp_res["reference_file_name"] = ref.file_name

                        sections = comp_res.get("matched_sections") or []
                        matched_excerpt = sections[0]["reference_snippet"] if sections else ref.content_text[:600]
                        target_excerpt = sections[0]["target_snippet"] if sections else extracted_text[:600]

                        matches_found.append({
                            "reference": ref,
                            "similarity_score": score,
                            "match_type": comp_res["match_type"],
                            "matched_content": matched_excerpt,
                            "original_content": target_excerpt,
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

                elif detection.detection_type in ('website', 'link'):
                    if not ref.content_text and ref_p.exists():
                        with open(ref_p, 'r', encoding='utf-8', errors='replace') as rf:
                            ref.content_text = rf.read()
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
                            "matched_content": ref.content_text[:400],
                            "original_content": extracted_text[:400],
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

            # Previous user submissions check for Source Code modality (same user only for privacy)
            previous_submissions_checked = 0
            if detection.detection_type == 'code':
                prev_detections = Detection.query.filter(
                    Detection.user_id == detection.user_id,
                    Detection.detection_type == 'code',
                    Detection.id != detection.id,
                    Detection.status == 'completed'
                ).order_by(Detection.created_at.asc(), Detection.id.asc()).all()

                seen_prev_hashes = set()
                seen_prev_norm = set()
                target_lang = self.code_engine.detect_language(detection.file_name, extracted_text)

                for prev_det in prev_detections:
                    if previous_submissions_checked >= 50:
                        break

                    if prev_det.file_hash and prev_det.file_hash in seen_prev_hashes:
                        continue

                    prev_code = prev_det.extracted_text or ""
                    if not prev_code and prev_det.file_path:
                        prev_path = Path(prev_det.file_path)
                        if prev_path.exists():
                            try:
                                with open(prev_path, 'rb') as pf:
                                    prev_code = decode_text_bytes(pf.read()).replace('\x00', '')
                            except Exception:
                                prev_code = ""

                    if not prev_code or not prev_code.strip():
                        continue

                    prev_lang = self.code_engine.detect_language(prev_det.file_name, prev_code)
                    prev_norm = self.code_engine.normalize_code_tokens(prev_code, prev_lang)
                    if prev_norm and prev_norm in seen_prev_norm:
                        continue

                    if prev_det.file_hash:
                        seen_prev_hashes.add(prev_det.file_hash)
                    if prev_norm:
                        seen_prev_norm.add(prev_norm)
                    previous_submissions_checked += 1

                    comp_res = self.code_engine.compare_code(
                        extracted_text, prev_code, target_lang=target_lang, reference_lang=prev_lang, threshold=threshold
                    )
                    score = comp_res["similarity_score"]
                    if score >= (threshold * 100.0) and comp_res.get("detection_status_code") != "no_match":
                        comp_res["source_origin"] = "previous_detection"
                        comp_res["source_platform"] = "Previous Submission"
                        comp_res["repository_name"] = f"Previously Submitted: {prev_det.file_name}"
                        comp_res["source_url"] = f"/results/{prev_det.detection_id}"
                        comp_res["creator_info"] = "Earlier Submission in Your Workspace"
                        comp_res["license_info"] = "Internal Detection History"
                        comp_res["reference_file_name"] = prev_det.file_name
                        comp_res["reference_sha256"] = prev_det.file_hash or ""

                        sections = comp_res.get("matched_sections") or []
                        matched_excerpt = sections[0]["reference_snippet"] if sections else prev_code[:600]
                        target_excerpt = sections[0]["target_snippet"] if sections else extracted_text[:600]

                        matches_found.append({
                            "reference": None,
                            "similarity_score": score,
                            "match_type": comp_res["match_type"],
                            "matched_content": matched_excerpt,
                            "original_content": target_excerpt,
                            "comparison_data": json.dumps(comp_res)
                        })
                        if score > max_similarity:
                            max_similarity = score

            # Online HTTPS public code search for Source Code modality
            if detection.detection_type == 'code':
                from backend.services.online_code_search import OnlineCodeSearchService
                job_settings = {}
                if job.settings_json:
                    try:
                        job_settings = json.loads(job.settings_json)
                    except Exception:
                        job_settings = {}

                if "enable_online_search" in job_settings:
                    enable_online = bool(job_settings["enable_online_search"])
                else:
                    enable_online = not bool(current_app.config.get('TESTING'))
                target_source_url = (job_settings.get("target_source_url") or "").strip() or None

                target_lang = self.code_engine.detect_language(detection.file_name, extracted_text)
                online_res = OnlineCodeSearchService.search_online_sources(
                    target_code=extracted_text,
                    target_lang=target_lang,
                    threshold=threshold,
                    enable_online=enable_online,
                    target_source_url=target_source_url
                )

                seen_urls = {
                    (m["reference"].source_url or "").strip()
                    for m in matches_found
                    if m.get("reference") and m["reference"].source_url
                }
                for om in online_res.get("matches", []):
                    src_url = (om.get("source_url") or "").strip()
                    if src_url and src_url in seen_urls:
                        continue
                    if src_url:
                        seen_urls.add(src_url)

                    comp_res = om["comparison"]
                    comp_res["source_origin"] = om.get("source_origin", "online_https")
                    comp_res["source_platform"] = om.get("source_platform", "Public Web")
                    comp_res["repository_name"] = om.get("repository_name", om.get("reference_file_name", "Online Code"))
                    comp_res["source_url"] = src_url
                    comp_res["creator_info"] = om.get("creator_info", "Public Author")
                    comp_res["license_info"] = om.get("license_info", "Public Repository")
                    comp_res["reference_file_name"] = om.get("reference_file_name", "remote_source")

                    sections = comp_res.get("matched_sections") or []
                    ref_code = om.get("reference_code", "")
                    matched_excerpt = sections[0]["reference_snippet"] if sections else ref_code[:600]
                    target_excerpt = sections[0]["target_snippet"] if sections else extracted_text[:600]

                    score = comp_res["similarity_score"]
                    matches_found.append({
                        "reference": None,
                        "similarity_score": score,
                        "match_type": comp_res["match_type"],
                        "matched_content": matched_excerpt,
                        "original_content": target_excerpt,
                        "comparison_data": json.dumps(comp_res)
                    })
                    if score > max_similarity:
                        max_similarity = score

                search_scope = {
                    "local_corpus_checked": len(references),
                    "previous_submissions_checked": previous_submissions_checked,
                    "online_search_enabled": enable_online,
                    "target_source_url": target_source_url,
                    "sources_status": online_res.get("sources_status", []),
                    "limitation_notice": online_res.get("limitation_notice", "")
                }

            # STAGE 5: Potential Match Identification & Ranking
            job.update_stage(5, "Categorizing matches and mapping verified attribution")
            db.session.commit()
            time.sleep(0.2)

            matches_found.sort(key=lambda m: m["similarity_score"], reverse=True)
            DetectionMatch.query.filter_by(detection_id=detection.id).delete()

            for m in matches_found:
                match_row = DetectionMatch(
                    detection_id=detection.id,
                    analysis_id=job.id,
                    reference_id=m["reference"].id if m.get("reference") else None,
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

            originality_score = round(max(0.0, 100.0 - max_similarity), 2)
            has_confirmed = False
            for m in matches_found:
                try:
                    c_data = json.loads(m["comparison_data"]) if m.get("comparison_data") else {}
                except Exception:
                    c_data = {}
                if c_data.get("detection_status_code") == "confirmed_match":
                    has_confirmed = True
                    break
            if detection.detection_type == 'code':
                if has_confirmed:
                    overall_detection_status = "Confirmed Match"
                    risk_category = "High Risk"
                elif matches_found:
                    overall_detection_status = "Possible Similarity"
                    risk_category = "Potential Similarity"
                else:
                    overall_detection_status = "No Significant Match"
                    risk_category = "No Significant Match"
            else:
                overall_detection_status = (
                    "Confirmed Match" if max_similarity >= 70
                    else ("Possible Similarity" if max_similarity >= 35 else "No Significant Match")
                )
                risk_category = "High Risk" if max_similarity >= 70 else ("Potential Similarity" if max_similarity >= 35 else "No Significant Match")

            results_payload = {
                "detection_type": detection.detection_type,
                "total_references_indexed": len(references),
                "potential_matches_found": len(matches_found),
                "peak_similarity_score": round(max_similarity, 2),
                "originality_score": originality_score,
                "detection_status": overall_detection_status,
                "risk_category": risk_category,
                "search_scope": search_scope,
                "fingerprints": fingerprints,
                "analysis_completed_at": datetime.utcnow().isoformat()
            }
            job.results_json = json.dumps(results_payload, default=str)
            db.session.commit()
            time.sleep(0.2)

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
            except Exception as rep_err:
                current_app.logger.warning(f"PDF report generation skipped/failed: {rep_err}")

            # Create in-app notification
            notif_title = f"Analysis Complete: {detection.file_name}"
            if overall_detection_status == "Confirmed Match":
                notif_msg = f"Confirmed match ({max_similarity:.1f}%) detected against indexed sources."
                notif_type = "match_detected"
            elif overall_detection_status == "Possible Similarity":
                notif_msg = f"Possible similarity ({max_similarity:.1f}%) detected; manual review recommended."
                notif_type = "match_detected"
            else:
                notif_msg = "Analysis complete. No significant similarity matches identified."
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

    @staticmethod
    def _infer_source_platform(source_url: Optional[str], description: Optional[str] = None) -> str:
        """Infer source website or repository platform from URL or description."""
        url_l = (source_url or "").lower()
        desc_l = (description or "").lower()
        if "github.com" in url_l or "github" in desc_l:
            return "GitHub"
        if "stackoverflow.com" in url_l or "stackexchange.com" in url_l or "stack overflow" in desc_l:
            return "Stack Overflow"
        if "pypi.org" in url_l:
            return "PyPI"
        if "docs.python.org" in url_l or "readthedocs" in url_l:
            return "Official Documentation"
        if url_l.startswith("http"):
            import urllib.parse
            return urllib.parse.urlparse(source_url).netloc or "Public Website"
        return "Authorized Local Corpus"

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
