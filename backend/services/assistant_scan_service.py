"""
DECTRA AI — Authorized Read-Only Scan Result Retrieval Service
Fetches ONLY minimum necessary metadata for records owned by the current user
(or any record if the user is an administrator).
NEVER exposes raw uploaded file bytes, passwords, secrets, or other users' data.
NEVER modifies or deletes any record.
"""
import re
from typing import Dict, Optional

from backend.models.analysis import AnalysisJob
from backend.models.detection import Detection
from backend.models.evidence import EvidenceRecord
from backend.models.malware import MalwareScan
from backend.models.report import Report


UUID_RE = re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.IGNORECASE)
MAL_ID_RE = re.compile(r'\bMAL-[0-9A-F]{8}\b', re.IGNORECASE)
EV_ID_RE = re.compile(r'\bEV-[0-9A-F]{8}\b', re.IGNORECASE)
REP_ID_RE = re.compile(r'\bREP-[0-9A-F]{8}\b', re.IGNORECASE)


def _can_access(user, owner_id: int) -> bool:
    return bool(user.is_admin or user.id == owner_id)


def _summarize_detection(det: Detection) -> str:
    return (
        f"Detection Record (ID: {det.detection_id}):\n"
        f"- File: {det.file_name}\n"
        f"- Modality: {det.detection_type}\n"
        f"- Status: {det.status}\n"
        f"- Similarity Score: {det.similarity_score}%\n"
        f"- Originality Score: {round(max(0.0, 100.0 - (det.similarity_score or 0.0)), 2)}%\n"
        f"- Matches Found: {det.match_count}\n"
        f"- SHA-256: {det.file_hash or 'N/A'}\n"
        f"- Created: {det.created_at.strftime('%Y-%m-%d %H:%M UTC') if det.created_at else 'N/A'}"
    )


def _summarize_malware(scan: MalwareScan) -> str:
    return (
        f"Malware Scan Record (ID: {scan.scan_id}):\n"
        f"- File: {scan.file_name} ({scan.file_type}, {scan.file_size} bytes)\n"
        f"- Verdict: {scan.verdict}\n"
        f"- Confidence Type: {scan.confidence_type}\n"
        f"- Threat Category: {scan.threat_category}\n"
        f"- Risk Score: {scan.risk_score}/100\n"
        f"- Shannon Entropy: {scan.entropy}/8.0\n"
        f"- SHA-256: {scan.sha256_hash}\n"
        f"- Detection Methods: {scan.detection_methods}\n"
        f"- Encrypted Archive: {scan.is_encrypted_archive}\n"
        f"- Corrupted: {scan.is_corrupted}\n"
        f"- Explanation: {(scan.explanation or '')[:450]}\n"
        f"- Scanned At: {scan.scanned_at.strftime('%Y-%m-%d %H:%M UTC') if scan.scanned_at else 'N/A'}"
    )


def _summarize_evidence(ev: EvidenceRecord) -> str:
    return (
        f"Evidence Vault Record (ID: {ev.evidence_id}):\n"
        f"- File: {ev.original_file_name}\n"
        f"- Status: {ev.evidence_status}\n"
        f"- Integrity Verified: {ev.integrity_verified}\n"
        f"- SHA-256: {ev.original_file_hash}\n"
        f"- Last Verified: {ev.last_verified_at.strftime('%Y-%m-%d %H:%M UTC') if ev.last_verified_at else 'Never'}"
    )


def _summarize_report(rep: Report) -> str:
    return (
        f"PDF Report Record (ID: {rep.report_id}):\n"
        f"- File: {rep.file_name}\n"
        f"- Type: {rep.report_type}\n"
        f"- Size: {round((rep.file_size or 0) / 1024, 1)} KB\n"
        f"- Generated: {rep.generated_at.strftime('%Y-%m-%d %H:%M UTC') if rep.generated_at else 'N/A'}"
    )


def gather_authorized_context(user, message: str, page_path: str = "") -> Dict:
    """
    Inspect page_path and message for specific record IDs, plus optional lightweight account stats.
    Returns {"context_text": str, "summary": str}.
    """
    combined = f"{page_path or ''} {message or ''}"
    blocks = []
    refs = []
    denied_note = False

    # 1. Malware scan IDs
    for mal_id in list(dict.fromkeys(MAL_ID_RE.findall(combined)))[:2]:
        scan = MalwareScan.query.filter_by(scan_id=mal_id.upper()).first()
        if scan:
            if _can_access(user, scan.user_id):
                blocks.append(_summarize_malware(scan))
                refs.append(scan.scan_id)
            else:
                denied_note = True

    # 2. Evidence IDs
    for ev_id in list(dict.fromkeys(EV_ID_RE.findall(combined)))[:2]:
        ev = EvidenceRecord.query.filter_by(evidence_id=ev_id.upper()).first()
        if ev:
            if _can_access(user, ev.user_id):
                blocks.append(_summarize_evidence(ev))
                refs.append(ev.evidence_id)
            else:
                denied_note = True

    # 3. Report IDs
    for rep_id in list(dict.fromkeys(REP_ID_RE.findall(combined)))[:2]:
        rep = Report.query.filter_by(report_id=rep_id.upper()).first()
        if rep:
            if _can_access(user, rep.user_id):
                blocks.append(_summarize_report(rep))
                refs.append(rep.report_id)
            else:
                denied_note = True

    # 4. Detection / Analysis UUIDs
    for uid in list(dict.fromkeys(UUID_RE.findall(combined)))[:2]:
        det = Detection.query.filter_by(detection_id=uid.lower()).first()
        if det:
            if _can_access(user, det.user_id):
                blocks.append(_summarize_detection(det))
                refs.append(f"det:{det.detection_id[:8]}")
            else:
                denied_note = True
            continue
        job = AnalysisJob.query.filter_by(analysis_id=uid.lower()).first()
        if job:
            if _can_access(user, job.user_id):
                det_j = Detection.query.get(job.detection_id)
                if det_j:
                    blocks.append(_summarize_detection(det_j))
                    refs.append(f"job:{job.analysis_id[:8]}")
            else:
                denied_note = True

    # 5. Lightweight account overview if user asks about "my scans", "latest", "recent", or "stats"
    low = (message or '').lower()
    if any(k in low for k in ('my scan', 'my result', 'latest', 'recent', 'how many', 'summary', 'stats', 'report')):
        det_q = Detection.query if user.is_admin else Detection.query.filter_by(user_id=user.id)
        mal_q = MalwareScan.query if user.is_admin else MalwareScan.query.filter_by(user_id=user.id)
        blocks.append(
            "Authorized User Scan Counts:\n"
            f"- Content-Similarity Detections: {det_q.count()}\n"
            f"- Malware Scans: {mal_q.count()} "
            f"(Clean: {mal_q.filter_by(verdict='CLEAN').count()}, "
            f"Suspicious: {mal_q.filter_by(verdict='SUSPICIOUS').count()}, "
            f"Malicious: {mal_q.filter_by(verdict='MALICIOUS').count()}, "
            f"Unknown: {mal_q.filter_by(verdict='UNKNOWN').count()})"
        )
        refs.append("counts")

    if denied_note:
        blocks.append(
            "AUTHORIZATION NOTICE: The user referenced a record ID they do NOT own. "
            "Politely refuse to disclose details of another user's record."
        )
        refs.append("auth_denied")

    return {
        "context_text": "\n\n".join(blocks) if blocks else "No specific scan record metadata attached.",
        "summary": ", ".join(refs) if refs else "none",
    }
