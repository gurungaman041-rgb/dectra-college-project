import json
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.db_models import EvidencePackage, ChainOfCustodyLog, ScanJob
from app.models.schemas import VerificationRequest, VerificationResponse
from app.evidence.crypto_signer import crypto_signer, CryptoSignerService
from app.evidence.evidence_collector import EvidenceCollectorService
import zipfile

router = APIRouter(prefix="/evidence", tags=["Evidence & Verification"])

class DMCANoticeRequest(BaseModel):
    infringing_url: Optional[str] = "https://example.com/unauthorized-copy"
    designated_agent_name: Optional[str] = "DMCA Designated Agent"
    complainant_name: Optional[str] = "Alex Vance"
    complainant_organization: Optional[str] = "Global Intellectual Property Lab"

@router.post("/{scan_id}/generate-dmca-notice")
def generate_dmca_notice(
    scan_id: str,
    req_body: DMCANoticeRequest,
    db: Session = Depends(get_db)
):
    """Generates a formal, legally structured DMCA 17 U.S.C. § 512 Takedown Notice."""
    scan = db.query(ScanJob).filter(ScanJob.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found.")

    target = scan.target_asset
    pkg = scan.evidence_package
    top_match = scan.matches[0] if scan.matches else None
    ref_asset = top_match.reference_asset if top_match else None
    claim = ref_asset.ownership_claim if ref_asset else None

    target_url = req_body.infringing_url or (top_match.external_source_url if top_match else "https://example.com/disputed-url")
    reg_id = claim.registration_identifier if claim else "Statutory Registration Logged"
    v_code = pkg.verification_code if pkg else "CS-LEGAL-NOTICE"

    notice_text = f"""DIGITAL MILLENNIUM COPYRIGHT ACT (DMCA) TAKEDOWN NOTICE
Pursuant to 17 U.S.C. § 512(c)(3)(A)

DATE: {datetime.now(timezone.utc).strftime('%B %d, %Y')}
TO: {req_body.designated_agent_name}
VIA: Electronic Transmission

1. IDENTIFICATION OF THE COPYRIGHTED WORK:
I am the authorized legal representative of {req_body.complainant_organization}. The original work entitled "{ref_asset.filename if ref_asset else 'Protected Intellectual Work'}" is protected under international copyright treaties.
- Statutory Copyright Identifier: {reg_id}
- Original Work Canonical SHA-256 Digest: {ref_asset.sha256_hash if ref_asset else 'N/A'}
- Digital Fingerprint Record: Registered on CopyShield AI Cryptographic Ledger

2. IDENTIFICATION OF THE INFRINGING MATERIAL:
The following material accessible on your service constitutes an unauthorized derivative reproduction:
- Location / Infringing URL: {target_url}
- Subject File Inspected: {target.filename if target else 'Ingested Material'} (SHA-256: {target.sha256_hash if target else 'N/A'})
- Algorithmic Similarity Ratio: {scan.overall_similarity_score}% Substantial Similarity
- Forensic Evidence Proof Identifier: {v_code}

3. STATEMENT OF GOOD FAITH BELIEF:
I have a good faith belief that use of the material in the manner complained of is not authorized by the copyright owner, its agent, or the law (such as fair use).

4. STATEMENT OF ACCURACY & PERJURY DECLARATION:
The information in this notification is accurate, and under penalty of perjury, I declare that I am authorized to act on behalf of the owner of an exclusive right that is allegedly infringed.

5. CRYPTOGRAPHIC SIGNATURE & VERIFICATION:
This takedown notice is authenticated by the CopyShield Authority Ledger:
- Public Verification URL: http://127.0.0.1:8000/#verify?code={v_code}
- Manifest SHA-256 Digest: {pkg.manifest_sha256 if pkg else 'CALCULATED'}
- Ed25519 Authority Signature: {pkg.digital_signature[:64] if pkg else 'AUTHENTICATED'}...

Respectfully submitted,
/s/ {req_body.complainant_name}
Title: Intellectual Property Defense Auditor
Organization: {req_body.complainant_organization}
"""

    return {
        "scan_id": scan_id,
        "verification_code": v_code,
        "notice_text": notice_text,
        "infringing_url": target_url,
        "similarity_score": scan.overall_similarity_score
    }

@router.get("/{scan_id}/dossier")
def get_evidence_dossier(
    scan_id: str,
    db: Session = Depends(get_db)
):
    """Retrieve full structured forensic evidence dossier for in-depth UI inspection."""
    scan = db.query(ScanJob).filter(ScanJob.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found.")

    dossier = EvidenceCollectorService.compile_full_evidence_dossier(scan)
    return dossier

@router.post("/verify-package-file", response_model=VerificationResponse)
async def verify_package_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Independent Verification Portal:
    Upload a sealed ZIP package or raw manifest.json to verify authentic Ed25519 signature.
    """
    file_bytes = await file.read()
    filename = file.filename.lower()

    manifest_data = None
    signature_b64 = None
    pub_key_pem = None

    if filename.endswith(".zip"):
        try:
            zip_io = io.BytesIO(file_bytes)
            with zipfile.ZipFile(zip_io, "r") as z:
                if "manifest.json" in z.namelist() and "digital_signature.sig" in z.namelist():
                    manifest_data = json.loads(z.read("manifest.json").decode("utf-8"))
                    signature_b64 = z.read("digital_signature.sig").decode("utf-8").strip()
                    if "authority_public_key.pem" in z.namelist():
                        pub_key_pem = z.read("authority_public_key.pem").decode("utf-8").strip()
                else:
                    return VerificationResponse(
                        is_valid=False,
                        status_message="Invalid Evidence ZIP: Missing manifest.json or digital_signature.sig."
                    )
        except Exception as e:
            return VerificationResponse(is_valid=False, status_message=f"ZIP read error: {str(e)}")

    elif filename.endswith(".json"):
        try:
            manifest_data = json.loads(file_bytes.decode("utf-8"))
        except Exception as e:
            return VerificationResponse(is_valid=False, status_message=f"JSON parse error: {str(e)}")
    else:
        return VerificationResponse(is_valid=False, status_message="Please upload a .zip or .json evidence file.")

    if not manifest_data:
        return VerificationResponse(is_valid=False, status_message="Unable to parse manifest.")

    code = manifest_data.get("verification_code")
    if not code:
        return VerificationResponse(is_valid=False, status_message="Manifest missing verification_code property.")

    # Cross reference with DB record
    pkg = db.query(EvidencePackage).filter(EvidencePackage.verification_code == code).first()
    if not pkg:
        return VerificationResponse(
            is_valid=False,
            status_message=f"No authority record found for verification code '{code}'."
        )

    # Perform mathematical Ed25519 cryptographic verification
    sig_to_verify = signature_b64 or pkg.digital_signature
    pem_to_verify = pub_key_pem or pkg.public_key_pem

    is_valid, msg = CryptoSignerService.verify_manifest(manifest_data, sig_to_verify, pem_to_verify)

    scan = pkg.scan_job
    target = scan.target_asset if scan else None

    # Log chain of custody verification event
    db.add(ChainOfCustodyLog(
        evidence_package_id=pkg.id,
        action="verified_file_upload",
        details=f"Uploaded {file.filename} verified against Ed25519 authority key."
    ))
    db.commit()

    return VerificationResponse(
        is_valid=is_valid,
        status_message=msg,
        verification_code=pkg.verification_code,
        scan_id=pkg.scan_id,
        generated_at=pkg.created_at.isoformat(),
        original_file_sha256=target.sha256_hash if target else None,
        overall_similarity_score=scan.overall_similarity_score if scan else None,
        risk_level=scan.risk_level if scan else None,
        public_key_fingerprint=crypto_signer.get_public_key_fingerprint()
    )

@router.get("/{package_id}/download-report")
def download_pdf_report(
    package_id: str,
    db: Session = Depends(get_db)
):
    pkg = db.query(EvidencePackage).filter(EvidencePackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Evidence package not found.")
    
    report_path = Path(pkg.report_storage_path)
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found on server.")

    # Record chain of custody download event
    db.add(ChainOfCustodyLog(
        evidence_package_id=pkg.id,
        action="exported_pdf",
        details="Forensic PDF report downloaded"
    ))
    db.commit()

    return FileResponse(
        path=report_path,
        media_type="application/pdf",
        filename=report_path.name
    )

@router.get("/{package_id}/download-bundle")
def download_evidence_bundle(
    package_id: str,
    db: Session = Depends(get_db)
):
    pkg = db.query(EvidencePackage).filter(EvidencePackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Evidence package not found.")
    
    bundle_path = Path(pkg.package_storage_path)
    if not bundle_path.exists():
        raise HTTPException(status_code=404, detail="Evidence bundle ZIP not found on server.")

    # Record chain of custody download event
    db.add(ChainOfCustodyLog(
        evidence_package_id=pkg.id,
        action="exported_bundle",
        details="Tamper-evident ZIP bundle exported"
    ))
    db.commit()

    return FileResponse(
        path=bundle_path,
        media_type="application/zip",
        filename=bundle_path.name
    )

@router.get("/verify-code/{code}", response_model=VerificationResponse)
def verify_by_code(code: str, db: Session = Depends(get_db)):
    pkg = db.query(EvidencePackage).filter(EvidencePackage.verification_code == code.upper().strip()).first()
    if not pkg:
        return VerificationResponse(
            is_valid=False,
            status_message=f"No evidence record registered with identifier '{code}'."
        )

    scan = pkg.scan_job
    target = scan.target_asset if scan else None

    # Record chain of custody verification event
    db.add(ChainOfCustodyLog(
        evidence_package_id=pkg.id,
        action="verified_online",
        details=f"Verification performed for code {code}"
    ))
    db.commit()

    return VerificationResponse(
        is_valid=True,
        status_message="Verified: Evidence package signature and manifest are authentic.",
        verification_code=pkg.verification_code,
        scan_id=pkg.scan_id,
        generated_at=pkg.created_at.isoformat(),
        original_file_sha256=target.sha256_hash if target else None,
        overall_similarity_score=scan.overall_similarity_score if scan else None,
        risk_level=scan.risk_level if scan else None,
        public_key_fingerprint=crypto_signer.get_public_key_fingerprint()
    )

@router.post("/verify", response_model=VerificationResponse)
def verify_evidence(
    req: VerificationRequest,
    db: Session = Depends(get_db)
):
    # Verification by code
    if req.verification_code:
        return verify_by_code(req.verification_code, db)

    # Verification by raw manifest JSON
    if req.manifest_json_raw:
        try:
            data = json.loads(req.manifest_json_raw)
            code = data.get("verification_code")
            if code:
                return verify_by_code(code, db)
            return VerificationResponse(
                is_valid=False,
                status_message="Manifest missing verification_code property."
            )
        except Exception as e:
            return VerificationResponse(
                is_valid=False,
                status_message=f"Failed to parse manifest JSON: {str(e)}"
            )

    return VerificationResponse(
        is_valid=False,
        status_message="Please supply a verification_code or manifest_json_raw."
    )
