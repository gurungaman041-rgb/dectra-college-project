import json
import zipfile
from pathlib import Path
from typing import Dict, Any
from app.core.config import settings

class EvidenceBundleService:
    @classmethod
    def create_evidence_zip_package(
        cls,
        verification_code: str,
        manifest_data: Dict[str, Any],
        manifest_sha256: str,
        signature_b64: str,
        public_key_pem: str,
        pdf_report_path: Path,
        chain_of_custody: list
    ) -> Path:
        """Assembles a sealed ZIP package containing all forensic evidence artifacts."""
        zip_filename = f"Evidence_Package_{verification_code}.zip"
        zip_path = settings.EVIDENCE_DIR / zip_filename

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            # 1. Manifest
            manifest_json = json.dumps(manifest_data, indent=2, ensure_ascii=False)
            zipf.writestr("manifest.json", manifest_json)

            # 2. SHA-256 Digest of Manifest
            zipf.writestr("manifest_sha256.txt", manifest_sha256)

            # 3. Digital Signature (Base64)
            zipf.writestr("digital_signature.sig", signature_b64)

            # 4. Public Key (for independent offline verification with openssl or cryptography)
            zipf.writestr("authority_public_key.pem", public_key_pem)

            # 5. Chain of Custody Audit Trail
            custody_json = json.dumps(chain_of_custody, indent=2, ensure_ascii=False)
            zipf.writestr("chain_of_custody.json", custody_json)

            # 6. PDF Report
            if pdf_report_path.exists():
                zipf.write(pdf_report_path, arcname="forensic_audit_report.pdf")

            # 7. Verification Readme Instructions
            readme = (
                f"COPYSHIELD AI FORENSIC EVIDENCE BUNDLE\n"
                f"======================================\n\n"
                f"Verification Code: {verification_code}\n"
                f"Generated At: {manifest_data.get('timestamp_utc')} UTC\n"
                f"Manifest SHA-256: {manifest_sha256}\n\n"
                f"VERIFICATION INSTRUCTIONS:\n"
                f"1. You can verify this package online by visiting the CopyShield portal with code {verification_code}.\n"
                f"2. You can verify cryptographically offline using the included authority_public_key.pem:\n"
                f"   python -m app.evidence.verify_cli manifest.json digital_signature.sig authority_public_key.pem\n"
            )
            zipf.writestr("README_VERIFICATION.txt", readme)

        return zip_path
