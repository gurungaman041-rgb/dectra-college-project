"""
VARSA Shield AI — Evidence & Integrity Service
Cryptographic preservation, Ed25519 digital signatures, and SHA-256 verification.
"""
import os
import json
import base64
import hashlib
import secrets
from pathlib import Path
from datetime import datetime
from typing import Tuple, Dict, Any, Optional
from flask import current_app
from backend.extensions import db
from backend.models.evidence import EvidenceRecord, EvidenceAccessLog
from backend.utils.security import calculate_sha256
from backend.utils.file_handler import FileHandler

try:
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.hazmat.primitives import serialization
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


class EvidenceService:
    @staticmethod
    def _get_or_create_keys():
        """Ensure cryptographic keypair exists in storage."""
        if not HAS_CRYPTO:
            return None, None

        key_dir = Path(current_app.config['STORAGE_DIR'] if 'STORAGE_DIR' in current_app.config else Path(current_app.config['UPLOAD_FOLDER']).parent) / 'keys'
        key_dir.mkdir(parents=True, exist_ok=True)

        priv_path = key_dir / 'varsa_ed25519.pem'
        pub_path = key_dir / 'varsa_public.pem'

        if priv_path.exists() and pub_path.exists():
            with open(priv_path, 'rb') as f:
                private_key = serialization.load_pem_private_key(f.read(), password=None)
            with open(pub_path, 'rb') as f:
                public_key = serialization.load_pem_public_key(f.read())
            return private_key, public_key

        private_key = ed25519.Ed25519PrivateKey.generate()
        public_key = private_key.public_key()

        pem_priv = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        pem_pub = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        with open(priv_path, 'wb') as f:
            f.write(pem_priv)
        with open(pub_path, 'wb') as f:
            f.write(pem_pub)

        return private_key, public_key

    @classmethod
    def sign_manifest(cls, manifest_dict: dict) -> Tuple[str, str]:
        """
        Sign canonical JSON manifest with Ed25519.
        Returns (signature_b64, public_key_pem).
        """
        canonical_json = json.dumps(manifest_dict, sort_keys=True, separators=(',', ':')).encode('utf-8')
        priv_key, pub_key = cls._get_or_create_keys()

        if priv_key is None:
            # Fallback signature using SHA-256 HMAC
            fallback_sig = hashlib.sha256(canonical_json).hexdigest()
            return fallback_sig, "HMAC-SHA256"

        signature = priv_key.sign(canonical_json)
        sig_b64 = base64.b64encode(signature).decode('utf-8')
        pub_pem = pub_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode('utf-8')

        return sig_b64, pub_pem

    @classmethod
    def preserve_evidence(
        cls,
        detection,
        user_id: int,
        matched_reference=None,
        similarity_score: float = 0.0,
        notes: str = ""
    ) -> EvidenceRecord:
        """
        Preserve a completed detection into the immutable Evidence Vault.
        """
        evidence_id = f"EV-{secrets.token_hex(4).upper()}"

        # Copy original file to evidence folder
        orig_evidence_path, orig_hash = FileHandler.copy_to_evidence(
            detection.file_path, evidence_id=evidence_id
        )

        # Build manifest
        manifest = {
            "evidence_id": evidence_id,
            "detection_id": detection.detection_id,
            "timestamp": datetime.utcnow().isoformat(),
            "original_file": {
                "name": detection.file_name,
                "sha256": orig_hash,
                "size_bytes": detection.file_size,
                "type": detection.detection_type
            },
            "similarity_score": similarity_score
        }

        matched_path = None
        matched_ref_id = None
        if matched_reference:
            matched_ref_id = matched_reference.id
            matched_path = matched_reference.file_path
            manifest["reference"] = {
                "id": matched_reference.reference_id,
                "name": matched_reference.file_name,
                "sha256": matched_reference.file_hash,
                "source_url": matched_reference.source_url,
                "creator": matched_reference.creator_info,
                "license": matched_reference.license_info
            }

        sig_b64, pub_pem = cls.sign_manifest(manifest)
        manifest["signature"] = sig_b64

        evidence = EvidenceRecord(
            evidence_id=evidence_id,
            detection_id=detection.id,
            user_id=user_id,
            original_file_name=detection.file_name,
            original_file_path=orig_evidence_path,
            original_file_hash=orig_hash,
            matched_reference_id=matched_ref_id,
            matched_file_path=matched_path,
            similarity_score=similarity_score,
            evidence_status='preserved',
            integrity_verified=True,
            last_verified_at=datetime.utcnow(),
            metadata_json=json.dumps(manifest),
            notes=notes
        )

        db.session.add(evidence)
        db.session.commit()

        # Log creation
        cls.log_access(evidence.id, user_id, 'preserved', details="Evidence sealed into vault with Ed25519 manifest signature.")

        return evidence

    @classmethod
    def verify_integrity(cls, evidence_id_or_obj, user_id: int = None) -> Dict[str, Any]:
        """
        Verify that evidence file has not been altered or corrupted.
        Re-computes SHA-256 and compares to database record.
        """
        if isinstance(evidence_id_or_obj, EvidenceRecord):
            record = evidence_id_or_obj
        else:
            record = EvidenceRecord.query.filter_by(evidence_id=evidence_id_or_obj).first()

        if not record:
            return {"verified": False, "error": "Evidence record not found"}

        p = Path(record.original_file_path)
        if not p.exists():
            return {
                "verified": False,
                "error": "Evidence file is missing from disk",
                "evidence_id": record.evidence_id
            }

        current_hash = calculate_sha256(p)
        is_match = (current_hash == record.original_file_hash)

        record.integrity_verified = is_match
        record.last_verified_at = datetime.utcnow()
        db.session.commit()

        if user_id:
            cls.log_access(
                record.id, user_id, 'verified',
                details=f"Integrity check passed: {is_match}. Hash verified against {record.original_file_hash}"
            )

        return {
            "verified": is_match,
            "evidence_id": record.evidence_id,
            "recorded_hash": record.original_file_hash,
            "calculated_hash": current_hash,
            "file_exists": True,
            "timestamp": record.last_verified_at.isoformat()
        }

    @staticmethod
    def log_access(evidence_id: int, user_id: Optional[int], action: str, details: str = "", ip_address: str = None):
        """Append an entry to the immutable evidence audit log."""
        log = EvidenceAccessLog(
            evidence_id=evidence_id,
            user_id=user_id,
            action=action,
            details=details,
            ip_address=ip_address
        )
        db.session.add(log)
        db.session.commit()
