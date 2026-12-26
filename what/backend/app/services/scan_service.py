from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.db_models import (
    Asset, ScanJob, Match, MatchEvidenceSegment, EvidencePackage, ChainOfCustodyLog, Fingerprint
)
from app.detection.text_detector import TextSimilarityDetector
from app.detection.image_detector import ImageCopyrightDetector
from app.evidence.crypto_signer import crypto_signer
from app.evidence.pdf_generator import PDFReportGenerator
from app.evidence.bundle_service import EvidenceBundleService
from app.services.storage_service import StorageService

text_detector = TextSimilarityDetector()

class ScanService:
    @classmethod
    def execute_scan(cls, db: Session, scan_id: str, host_base_url: str = "http://localhost:8000") -> ScanJob:
        scan_job = db.query(ScanJob).filter(ScanJob.id == scan_id).first()
        if not scan_job:
            raise ValueError(f"Scan job {scan_id} not found")

        target_asset = scan_job.target_asset
        if not target_asset:
            scan_job.status = "failed"
            scan_job.error_message = "Target asset missing"
            db.commit()
            return scan_job

        scan_job.status = "processing"
        db.commit()

        try:
            target_path = Path(target_asset.storage_path)
            target_bytes = StorageService.read_file_bytes(target_path)
            
            # Fetch reference candidates
            # Mode A: check against registered reference assets
            # Mode B: check against all catalog assets
            candidates_query = db.query(Asset).filter(
                Asset.id != target_asset.id,
                Asset.file_type == target_asset.file_type
            )
            if scan_job.scan_mode == "inbound_detection":
                # Check against registered works or references
                reference_candidates = candidates_query.all()
            else:
                reference_candidates = candidates_query.all()

            matches_data = []

            # 1. TEXT COMPARISON
            if target_asset.file_type == "text":
                target_text = target_asset.extracted_text or target_bytes.decode("utf-8", errors="replace")
                
                for ref in reference_candidates:
                    ref_text = ref.extracted_text
                    if not ref_text:
                        ref_path = Path(ref.storage_path)
                        if ref_path.exists():
                            ref_text = StorageService.read_file_bytes(ref_path).decode("utf-8", errors="replace")
                        else:
                            continue

                    result = text_detector.compare_documents(target_text, ref_text)
                    score = result["overall_similarity_score"]

                    # If score exceeds basic threshold, record match
                    if score >= 20.0 or len(result["evidence_segments"]) > 0:
                        matches_data.append({
                            "reference_asset_id": ref.id,
                            "reference_filename": ref.filename,
                            "similarity_score": score,
                            "detection_method": f"Lexical Alignment + TF-IDF (Score: {score}%)",
                            "risk_level": result["risk_level"],
                            "segments": result["evidence_segments"]
                        })

            # 2. IMAGE COMPARISON
            elif target_asset.file_type == "image":
                # Get or compute target pHash
                target_fp = db.query(Fingerprint).filter(
                    Fingerprint.asset_id == target_asset.id,
                    Fingerprint.fingerprint_type == "phash"
                ).first()
                if target_fp:
                    target_phash = target_fp.hash_value
                else:
                    fps = ImageCopyrightDetector.generate_all_fingerprints(target_bytes)
                    target_phash = fps["phash"]
                    # Store target fingerprints
                    for f_type, f_val in fps.items():
                        db.add(Fingerprint(
                            asset_id=target_asset.id,
                            fingerprint_type=f_type,
                            hash_value=f_val
                        ))
                    db.commit()

                for ref in reference_candidates:
                    ref_path = Path(ref.storage_path)
                    if not ref_path.exists():
                        continue
                    ref_bytes = StorageService.read_file_bytes(ref_path)

                    ref_fp = db.query(Fingerprint).filter(
                        Fingerprint.asset_id == ref.id,
                        Fingerprint.fingerprint_type == "phash"
                    ).first()
                    if ref_fp:
                        ref_phash = ref_fp.hash_value
                    else:
                        ref_fps = ImageCopyrightDetector.generate_all_fingerprints(ref_bytes)
                        ref_phash = ref_fps["phash"]

                    img_result = ImageCopyrightDetector.compare_images(
                        target_bytes, ref_bytes, target_phash, ref_phash
                    )
                    score = img_result["overall_similarity_score"]

                    if score >= 30.0 or img_result["hamming_distance"] <= settings.IMAGE_PHASH_MAX_HAMMING:
                        matches_data.append({
                            "reference_asset_id": ref.id,
                            "reference_filename": ref.filename,
                            "similarity_score": score,
                            "detection_method": img_result["detection_method"],
                            "risk_level": img_result["risk_level"],
                            "segments": [{
                                "target_segment_index": 0,
                                "reference_segment_index": 0,
                                "target_excerpt": f"Perceptual pHash: {target_phash} (HSV Color Corr: {img_result.get('color_similarity')}%)",
                                "reference_excerpt": f"Reference pHash: {ref_phash} (ORB Feature Matches: {img_result.get('orb_matches_count')})",
                                "similarity_score": score,
                                "method": "Perceptual pHash + ORB"
                            }]
                        })

            # Sort matches by similarity score descending
            matches_data.sort(key=lambda x: x["similarity_score"], reverse=True)

            # Calculate overall job score and risk
            if matches_data:
                overall_score = matches_data[0]["similarity_score"]
                top_risk = matches_data[0]["risk_level"]
            else:
                overall_score = 0.0
                top_risk = "low"

            scan_job.overall_similarity_score = overall_score
            scan_job.risk_level = top_risk
            scan_job.status = "completed"
            scan_job.completed_at = datetime.now(timezone.utc)

            # Persist Matches and Segments
            db_matches = []
            for m in matches_data:
                db_match = Match(
                    scan_id=scan_job.id,
                    reference_asset_id=m["reference_asset_id"],
                    similarity_score=m["similarity_score"],
                    detection_method=m["detection_method"],
                    risk_level=m["risk_level"]
                )
                db.add(db_match)
                db.flush() # Populate db_match.id

                for seg in m.get("segments", []):
                    db_seg = MatchEvidenceSegment(
                        match_id=db_match.id,
                        target_segment_index=seg.get("target_segment_index", 0),
                        reference_segment_index=seg.get("reference_segment_index", 0),
                        target_excerpt=seg.get("target_excerpt", "")[:500],
                        reference_excerpt=seg.get("reference_excerpt", "")[:500],
                        similarity_score=seg.get("similarity_score", 0.0),
                        method=seg.get("method", "Lexical")
                    )
                    db.add(db_seg)
                db_matches.append(db_match)

            # Generate Cryptographic Evidence Manifest
            v_code = crypto_signer.generate_verification_code()
            target_asset_dict = {
                "id": target_asset.id,
                "filename": target_asset.filename,
                "file_type": target_asset.file_type,
                "sha256_hash": target_asset.sha256_hash,
                "file_size_bytes": target_asset.file_size_bytes
            }

            manifest_envelope = crypto_signer.create_signed_evidence_manifest(
                scan_id=scan_job.id,
                verification_code=v_code,
                target_asset=target_asset_dict,
                matches=matches_data,
                overall_score=overall_score,
                risk_level=top_risk
            )

            # Generate Forensic PDF Report
            pdf_filename = f"Audit_Report_{v_code}.pdf"
            pdf_path = settings.REPORTS_DIR / pdf_filename
            verification_url = f"{host_base_url}/#verify?code={v_code}"

            PDFReportGenerator.generate_report(
                output_path=pdf_path,
                verification_code=v_code,
                manifest_data=manifest_envelope["manifest"],
                signature_b64=manifest_envelope["digital_signature_b64"],
                verification_url=verification_url
            )

            # Build Initial Chain of Custody
            custody_trail = [
                {
                    "step": 1,
                    "action": "asset_ingested_and_hashed",
                    "timestamp": target_asset.created_at.isoformat() if target_asset.created_at else datetime.now(timezone.utc).isoformat(),
                    "sha256": target_asset.sha256_hash
                },
                {
                    "step": 2,
                    "action": "algorithmic_detection_executed",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "score": overall_score,
                    "risk": top_risk
                },
                {
                    "step": 3,
                    "action": "cryptographic_manifest_sealed",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "verification_code": v_code,
                    "manifest_sha256": manifest_envelope["manifest_sha256"]
                }
            ]

            # Build Sealed ZIP Package
            zip_path = EvidenceBundleService.create_evidence_zip_package(
                verification_code=v_code,
                manifest_data=manifest_envelope["manifest"],
                manifest_sha256=manifest_envelope["manifest_sha256"],
                signature_b64=manifest_envelope["digital_signature_b64"],
                public_key_pem=manifest_envelope["public_key_pem"],
                pdf_report_path=pdf_path,
                chain_of_custody=custody_trail
            )

            # Persist Evidence Package
            evidence_pkg = EvidencePackage(
                scan_id=scan_job.id,
                manifest_sha256=manifest_envelope["manifest_sha256"],
                digital_signature=manifest_envelope["digital_signature_b64"],
                public_key_pem=manifest_envelope["public_key_pem"],
                package_storage_path=str(zip_path),
                report_storage_path=str(pdf_path),
                verification_code=v_code
            )
            db.add(evidence_pkg)
            db.flush()

            # Persist Chain of Custody record
            for c_entry in custody_trail:
                db.add(ChainOfCustodyLog(
                    evidence_package_id=evidence_pkg.id,
                    action=c_entry["action"],
                    actor_email=scan_job.user.email if scan_job.user else "system",
                    details=f"Step {c_entry['step']}: {c_entry['action']}"
                ))

            db.commit()
            db.refresh(scan_job)
            return scan_job

        except Exception as e:
            db.rollback()
            scan_job.status = "failed"
            scan_job.error_message = str(e)
            db.commit()
            raise e
