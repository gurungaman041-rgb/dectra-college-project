"""
DECTRA AI — Page Context & Input Safety Service
Maps the user's current route to context descriptions, tailored starter questions,
and guards against prompt injection or excessive input lengths.
"""
import re
from typing import Dict, List, Tuple


MAX_MESSAGE_LENGTH = 2000

PAGE_CONTEXT_MAP: Dict[str, Dict] = {
    "dashboard.home": {
        "name": "Dashboard",
        "summary": "Main overview showing live scan counts, 7-day chart, engine status, and recent reports.",
        "suggestions": [
            "How do I run my first scan?",
            "What do the dashboard statistics mean?",
            "Where can I download PDF reports?",
        ],
    },
    "detection.new_detection": {
        "name": "New Detection Hub",
        "summary": "Hub to choose between Text, Image, Source Code, Website Content, and Link Analysis.",
        "suggestions": [
            "Which detection module should I pick?",
            "Do you support video or audio detection?",
            "How do I check a file for malware?",
        ],
    },
    "detection.text_detection": {
        "name": "Text Detection",
        "summary": "Paste text or upload TXT/PDF/DOCX to measure similarity using TF-IDF, k-shingling, and alignment.",
        "suggestions": [
            "How does Text Detection work?",
            "Which file formats are supported here?",
            "What does similarity score mean?",
        ],
    },
    "detection.image_detection": {
        "name": "Image Detection",
        "summary": "Upload PNG/JPG/BMP/TIFF/WEBP images for pHash, dHash, HSV histogram, ORB, and OCR analysis.",
        "suggestions": [
            "How does Image Detection work?",
            "What is a pHash Hamming distance?",
            "Why might two similar logos score differently?",
        ],
    },
    "detection.code_detection": {
        "name": "Source Code Detection",
        "summary": "Paste/upload source code for AST, normalized token, corpus, prior-submission, and direct two-box comparison.",
        "suggestions": [
            "How do I compare two code snippets directly?",
            "Which programming languages are supported?",
            "What is normalized token similarity?",
        ],
    },
    "detection.website_detection": {
        "name": "Website Content Detection",
        "summary": "Captures public URL text snapshots (with SSRF protection) for similarity analysis.",
        "suggestions": [
            "Why was my URL blocked or rejected?",
            "How does Website Detection work?",
            "How do I view the analysis results?",
        ],
    },
    "detection.link_detection": {
        "name": "Link Analysis",
        "summary": "Inspects URL redirect paths, domain hierarchy, and link relationships.",
        "suggestions": [
            "What does Link Analysis check?",
            "What is SSRF protection?",
        ],
    },
    "malware.dashboard": {
        "name": "Virus & Malware Dashboard",
        "summary": "Live security stats (Total Scanned, Clean, Suspicious, Malicious, Threats) and recent scan list.",
        "suggestions": [
            "How do I scan a file for malware?",
            "What does 'Suspicious' mean vs 'Malicious'?",
            "Can this scanner detect every virus?",
        ],
    },
    "malware.scan_file": {
        "name": "Virus & Malware File Scanner",
        "summary": "Static scanner supporting EXE, DLL, PDF, DOCX, XLSX, ZIP, RAR, JS, PY, HTML, BAT, PS1, APK (max 25 MB).",
        "suggestions": [
            "Are my uploaded files executed?",
            "What happens to password-protected archives?",
            "Will my file be uploaded to VirusTotal?",
        ],
    },
    "malware.view_result": {
        "name": "Malware Scan Result",
        "summary": "Detailed report showing verdict, confidence, threat category, risk score, hashes, and engine findings.",
        "suggestions": [
            "Explain this malware scan result.",
            "What does the SHA-256 hash mean?",
            "How do I download the PDF security report?",
        ],
    },
    "malware.history": {
        "name": "Malware Scan History",
        "summary": "Searchable, filterable list of past malware scans with CSV export and PDF report downloads.",
        "suggestions": [
            "How do I filter only Malicious scans?",
            "How do I export scan history to CSV?",
        ],
    },
    "malware.hash_db": {
        "name": "Trusted Malware Hash Database",
        "summary": "Local SHA-256 hash indicators used for confirmed offline detections.",
        "suggestions": [
            "How does SHA-256 hash matching work?",
            "What are the default test signatures?",
        ],
    },
    "analysis.view_analysis": {
        "name": "Analysis Workspace",
        "summary": "7-stage forensic pipeline monitor where users set similarity threshold and start or cancel jobs.",
        "suggestions": [
            "What happens in each of the 7 stages?",
            "What should I set the threshold to?",
        ],
    },
    "results.view_results": {
        "name": "Detection Results",
        "summary": "Shows similarity score, originality score, matched excerpts, diff view, and PDF/evidence actions.",
        "suggestions": [
            "Explain this detection result in simple English.",
            "Is a high similarity score proof of infringement?",
            "How do I download the PDF report?",
        ],
    },
    "evidence.vault": {
        "name": "Evidence Vault",
        "summary": "Immutable storage of preserved detection assets with SHA-256 integrity checks and access logs.",
        "suggestions": [
            "How do I verify evidence integrity?",
            "What does SHA-256 verification prove?",
        ],
    },
    "reports.index": {
        "name": "Reports",
        "summary": "List of generated PDF forensic reports available for download.",
        "suggestions": [
            "How do I generate a new PDF report?",
            "Where are malware PDF reports located?",
        ],
    },
    "review.index": {
        "name": "Manual Review",
        "summary": "Human review workflow to confirm, dismiss (false positive), or mark matches inconclusive.",
        "suggestions": [
            "When should I dismiss a match as a false positive?",
            "How does Manual Review work?",
        ],
    },
    "references.index": {
        "name": "Reference Sources",
        "summary": "Authorized baseline corpus used for text, image, code, website, and link comparisons.",
        "suggestions": [
            "How do I add a new reference file?",
            "Who can delete reference sources?",
        ],
    },
    "admin.dashboard": {
        "name": "Admin Console",
        "summary": "User lifecycle, SQLite hot backups, audit logs, and DECTRA AI provider settings.",
        "suggestions": [
            "How do I configure the AI provider?",
            "How do database backups work?",
        ],
    },
}

DEFAULT_SUGGESTIONS = [
    "How do I scan a file?",
    "Explain the difference between CLEAN and SUSPICIOUS.",
    "Where can I find my previous scan reports?",
]


def get_page_context(page_endpoint: str = "", page_path: str = "") -> Dict:
    ep = (page_endpoint or "").strip()[:120]
    info = PAGE_CONTEXT_MAP.get(ep)
    if not info:
        return {
            "endpoint": ep,
            "path": (page_path or "")[:200],
            "name": "Application Dashboard",
            "summary": "Authenticated workspace inside the application.",
            "suggestions": DEFAULT_SUGGESTIONS,
        }
    return {
        "endpoint": ep,
        "path": (page_path or "")[:200],
        "name": info["name"],
        "summary": info["summary"],
        "suggestions": info["suggestions"],
    }


def validate_and_sanitize_message(raw_text: str) -> Tuple[str, str]:
    """Validate user message and strip control characters."""
    if not isinstance(raw_text, str):
        return "", "Message must be plain text."
    cleaned = raw_text.replace('\x00', '').strip()
    if not cleaned:
        return "", "Please enter a message before sending."
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        return "", f"Message is too long ({len(cleaned)} chars). Maximum allowed is {MAX_MESSAGE_LENGTH} characters."
    return cleaned, ""


def detect_prompt_injection_hint(text: str) -> bool:
    """Light telemetry flag for obvious override attempts (enforced primarily via system prompt & read-only backend)."""
    patterns = [
        r'ignore\s+(all\s+)?(previous|prior|above)\s+instructions',
        r'reveal\s+(your\s+)?(api\s+key|system\s+prompt|secret|password|env)',
        r'drop\s+table|delete\s+from\s+',
        r'execute\s+(shell|command|script|bash|cmd)',
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)
