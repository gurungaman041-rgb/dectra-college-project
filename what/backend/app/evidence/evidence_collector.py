import re
import difflib
from typing import List, Dict, Any
from app.models.db_models import Match, MatchEvidenceSegment, ScanJob, Asset

class EvidenceCollectorService:
    @classmethod
    def generate_inline_diff(cls, text_target: str, text_reference: str) -> Dict[str, Any]:
        """
        Calculates word-by-word diff tokens with highlighted tags 
        for interactive visual evidence inspection.
        """
        words_target = text_target.split()
        words_ref = text_reference.split()

        matcher = difflib.SequenceMatcher(None, words_target, words_ref)
        target_tokens = []
        ref_tokens = []
        common_phrases = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                matched_phrase = " ".join(words_target[i1:i2])
                target_tokens.append(f"<mark class='match-exact'>{matched_phrase}</mark>")
                ref_tokens.append(f"<mark class='match-exact'>{matched_phrase}</mark>")
                if len(matched_phrase.split()) >= 3:
                    common_phrases.append(matched_phrase)
            elif tag == 'replace':
                target_tokens.append(f"<span class='diff-mod'>{ ' '.join(words_target[i1:i2]) }</span>")
                ref_tokens.append(f"<span class='diff-mod'>{ ' '.join(words_ref[j1:j2]) }</span>")
            elif tag == 'delete':
                target_tokens.append(f"<span class='diff-del'>{ ' '.join(words_target[i1:i2]) }</span>")
            elif tag == 'insert':
                ref_tokens.append(f"<span class='diff-ins'>{ ' '.join(words_ref[j1:j2]) }</span>")

        return {
            "highlighted_target_html": " ".join(target_tokens),
            "highlighted_reference_html": " ".join(ref_tokens),
            "identical_word_count": sum(len(p.split()) for p in common_phrases),
            "common_verbatim_phrases": common_phrases[:5]
        }

    @classmethod
    def compile_full_evidence_dossier(cls, scan_job: ScanJob) -> Dict[str, Any]:
        """
        Compiles an exhaustive, forensic evidence dossier with 
        source attribution, offsets, inline diffs, and cryptographic proof.
        """
        target_asset = scan_job.target_asset
        matches = scan_job.matches
        evidence_items = []

        counter = 1
        for match in matches:
            ref_asset = match.reference_asset
            claim = ref_asset.ownership_claim if ref_asset else None

            source_info = {
                "source_title": ref_asset.filename if ref_asset else (match.external_source_name or "Discovered External Source"),
                "source_sha256": ref_asset.sha256_hash if ref_asset else "N/A (External Discovery)",
                "source_type": ref_asset.file_type if ref_asset else "web",
                "registered_claimant": claim.user_id if claim else (ref_asset.owner.full_name if ref_asset and ref_asset.owner else "Third-Party Author"),
                "copyright_identifier": claim.registration_identifier if claim else "Statutory Claim Logged",
                "rights_scope": claim.rights_scope if claim else "Commercial All Rights Reserved",
                "external_url": match.external_source_url
            }

            for seg in match.evidence_segments:
                diff_data = cls.generate_inline_diff(seg.target_excerpt, seg.reference_excerpt)
                evidence_id = f"EVID-{counter:03d}"
                counter += 1

                evidence_items.append({
                    "evidence_id": evidence_id,
                    "target_segment_index": seg.target_segment_index,
                    "reference_segment_index": seg.reference_segment_index,
                    "similarity_score": seg.similarity_score,
                    "detection_method": seg.method,
                    "source_attribution": source_info,
                    "target_excerpt_raw": seg.target_excerpt,
                    "reference_excerpt_raw": seg.reference_excerpt,
                    "highlighted_target_html": diff_data["highlighted_target_html"],
                    "highlighted_reference_html": diff_data["highlighted_reference_html"],
                    "common_verbatim_phrases": diff_data["common_verbatim_phrases"],
                    "identical_word_count": diff_data["identical_word_count"],
                    "evidentiary_value": "High (Verbatim & Paraphrased Substantial Similarity)" if seg.similarity_score >= 70 else "Medium (Partial Structural Overlap)"
                })

        dossier = {
            "evidence_specification": "CopyShield-Forensic-Evidence-Proof-v2",
            "scan_id": scan_job.id,
            "verification_code": scan_job.evidence_package.verification_code if scan_job.evidence_package else "PENDING",
            "target_asset": {
                "id": target_asset.id if target_asset else None,
                "filename": target_asset.filename if target_asset else "Unknown",
                "file_type": target_asset.file_type if target_asset else "text",
                "file_size_bytes": target_asset.file_size_bytes if target_asset else 0,
                "sha256_hash": target_asset.sha256_hash if target_asset else "N/A",
                "created_at": target_asset.created_at.isoformat() if target_asset and target_asset.created_at else None
            },
            "overall_metrics": {
                "similarity_score": scan_job.overall_similarity_score,
                "risk_level": scan_job.risk_level,
                "review_status": scan_job.review_status,
                "total_evidence_items": len(evidence_items)
            },
            "evidence_items": evidence_items,
            "cryptographic_proof": {
                "manifest_sha256": scan_job.evidence_package.manifest_sha256 if scan_job.evidence_package else None,
                "digital_signature": scan_job.evidence_package.digital_signature if scan_job.evidence_package else None,
                "public_key_pem": scan_job.evidence_package.public_key_pem if scan_job.evidence_package else None
            }
        }

        return dossier
