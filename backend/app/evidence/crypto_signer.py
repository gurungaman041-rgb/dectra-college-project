import os
import json
import base64
import hashlib
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
from app.core.config import settings

class CryptoSignerService:
    def __init__(self):
        self.key_path = settings.KEYS_DIR / "authority_ed25519.pem"
        self.pub_path = settings.KEYS_DIR / "authority_public.pem"
        self._initialize_keys()

    def _initialize_keys(self):
        """Ensure cryptographic Ed25519 keypair exists or generate it."""
        if self.key_path.exists() and self.pub_path.exists():
            with open(self.key_path, "rb") as f:
                self.private_key = serialization.load_pem_private_key(f.read(), password=None)
            with open(self.pub_path, "rb") as f:
                self.public_key = serialization.load_pem_public_key(f.read())
        else:
            self.private_key = ed25519.Ed25519PrivateKey.generate()
            self.public_key = self.private_key.public_key()
            
            # Save private key
            pem_private = self.private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
            with open(self.key_path, "wb") as f:
                f.write(pem_private)

            # Save public key
            pem_public = self.public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            with open(self.pub_path, "wb") as f:
                f.write(pem_public)

    def get_public_key_pem(self) -> str:
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")

    def get_public_key_fingerprint(self) -> str:
        pub_raw = self.public_key.public_bytes_raw()
        return hashlib.sha256(pub_raw).hexdigest()[:16].upper()

    @staticmethod
    def generate_verification_code() -> str:
        # e.g. CS-9A3F-84E1-72B9
        token = secrets.token_hex(6).upper()
        return f"CS-{token[:4]}-{token[4:8]}-{token[8:12]}"

    @staticmethod
    def canonical_json_bytes(data: Dict[str, Any]) -> bytes:
        return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    def create_signed_evidence_manifest(
        self,
        scan_id: str,
        verification_code: str,
        target_asset: Dict[str, Any],
        matches: list,
        overall_score: float,
        risk_level: str
    ) -> Dict[str, Any]:
        """Creates a canonically hashed and cryptographically signed evidence manifest."""
        manifest = {
            "evidence_standard": "CopyShield-Forensic-Manifest-v1",
            "verification_code": verification_code,
            "scan_id": scan_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "signing_authority": f"{settings.PROJECT_NAME} Trusted Evidence Engine",
            "public_key_fingerprint": self.get_public_key_fingerprint(),
            "target_asset": {
                "id": target_asset.get("id"),
                "filename": target_asset.get("filename"),
                "file_type": target_asset.get("file_type"),
                "sha256_hash": target_asset.get("sha256_hash"),
                "file_size_bytes": target_asset.get("file_size_bytes")
            },
            "audit_evaluation": {
                "overall_similarity_score": overall_score,
                "risk_level": risk_level,
                "total_matches_detected": len(matches)
            },
            "matches": matches,
            "legal_notice": (
                "This evidence record encapsulates cryptographic hashes, timestamps, "
                "and mathematical similarity alignment at the recorded point in time. "
                "It serves as technical proof of content similarity and file provenance."
            )
        }

        canonical_bytes = self.canonical_json_bytes(manifest)
        manifest_sha256 = hashlib.sha256(canonical_bytes).hexdigest()
        
        # Sign canonical payload with Ed25519
        signature_bytes = self.private_key.sign(canonical_bytes)
        signature_b64 = base64.b64encode(signature_bytes).decode("utf-8")

        return {
            "manifest": manifest,
            "manifest_sha256": manifest_sha256,
            "digital_signature_b64": signature_b64,
            "public_key_pem": self.get_public_key_pem(),
            "verification_code": verification_code
        }

    @classmethod
    def verify_manifest(
        cls, 
        manifest: Dict[str, Any], 
        signature_b64: str, 
        public_key_pem: str
    ) -> Tuple[bool, str]:
        """Verifies integrity and digital signature of a manifest."""
        try:
            pub_key = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
            if not isinstance(pub_key, ed25519.Ed25519PublicKey):
                return False, "Unsupported public key type"

            sig_bytes = base64.b64decode(signature_b64)
            canonical_bytes = cls.canonical_json_bytes(manifest)

            pub_key.verify(sig_bytes, canonical_bytes)
            return True, "Cryptographic signature verified: 100% authentic and untampered"
        except Exception as e:
            return False, f"Signature verification failed: {str(e)}"

crypto_signer = CryptoSignerService()
