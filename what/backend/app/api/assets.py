from typing import List, Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.db_models import User, Asset, OwnershipClaim, Fingerprint
from app.models.schemas import AssetResponse, OwnershipClaimCreate
from app.services.storage_service import StorageService
from app.detection.parser import DocumentMediaParser
from app.detection.image_detector import ImageCopyrightDetector

from pydantic import BaseModel

router = APIRouter(prefix="/assets", tags=["Assets"])

class PasteTextInput(BaseModel):
    title: str
    content: str
    is_registered_work: bool = False
    claim_type: Optional[str] = "author"
    registration_identifier: Optional[str] = None
    notes: Optional[str] = None

class FetchUrlInput(BaseModel):
    url: str
    is_registered_work: bool = False
    claim_type: Optional[str] = "author"

@router.post("/paste-text", response_model=AssetResponse)
def paste_text_asset(
    input_data: PasteTextInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    text_content = input_data.content.strip()
    if not text_content:
        raise HTTPException(status_code=400, detail="Text content cannot be empty.")

    file_bytes = text_content.encode("utf-8")
    sha256_hash = DocumentMediaParser.compute_sha256(file_bytes)
    
    # Check deduplication
    existing = db.query(Asset).filter(Asset.user_id == current_user.id, Asset.sha256_hash == sha256_hash).first()
    if existing:
        return existing

    filename = f"{input_data.title.replace(' ', '_')}.txt"
    storage_path, _ = StorageService.save_upload(file_bytes, filename)

    asset = Asset(
        user_id=current_user.id,
        filename=filename,
        file_type="text",
        mime_type="text/plain",
        file_size_bytes=len(file_bytes),
        sha256_hash=sha256_hash,
        storage_path=str(storage_path),
        extracted_text=text_content,
        is_registered_work=input_data.is_registered_work
    )
    db.add(asset)
    db.flush()

    if input_data.is_registered_work:
        claim = OwnershipClaim(
            asset_id=asset.id,
            user_id=current_user.id,
            claim_type=input_data.claim_type or "author",
            registration_identifier=input_data.registration_identifier,
            rights_scope="All Rights Reserved Worldwide",
            notes=input_data.notes
        )
        db.add(claim)

    db.commit()
    db.refresh(asset)
    return asset

@router.post("/fetch-url", response_model=AssetResponse)
def fetch_url_asset(
    input_data: FetchUrlInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    import requests
    import re
    from urllib.parse import urlparse

    try:
        resp = requests.get(input_data.url, timeout=10, headers={"User-Agent": "CopyShield-Forensic-Crawler/2.0"})
        resp.raise_for_status()
        raw_html = resp.text
        # Strip basic HTML tags
        clean_text = re.sub(r'<[^>]+>', ' ', raw_html)
        clean_text = ' '.join(clean_text.split())
        if not clean_text:
            raise ValueError("No readable text found on page.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch content from URL: {str(e)}")

    file_bytes = clean_text.encode("utf-8")
    sha256_hash = DocumentMediaParser.compute_sha256(file_bytes)

    domain = urlparse(input_data.url).netloc.replace(".", "_")
    filename = f"web_{domain}_{sha256_hash[:8]}.txt"
    storage_path, _ = StorageService.save_upload(file_bytes, filename)

    asset = Asset(
        user_id=current_user.id,
        filename=filename,
        file_type="text",
        mime_type="text/plain",
        file_size_bytes=len(file_bytes),
        sha256_hash=sha256_hash,
        storage_path=str(storage_path),
        extracted_text=clean_text,
        is_registered_work=input_data.is_registered_work
    )
    db.add(asset)
    db.flush()

    db.commit()
    db.refresh(asset)
    return asset

@router.post("/upload", response_model=AssetResponse)
async def upload_asset(
    file: UploadFile = File(...),
    is_registered_work: bool = Form(False),
    claim_type: Optional[str] = Form(None),
    registration_identifier: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 1. Compute SHA-256 for Idempotency check
    sha256_hash = DocumentMediaParser.compute_sha256(file_bytes)
    existing_asset = db.query(Asset).filter(
        Asset.user_id == current_user.id,
        Asset.sha256_hash == sha256_hash
    ).first()
    if existing_asset:
        # Idempotent deduplication: update claim if specified, return existing
        if is_registered_work and not existing_asset.is_registered_work:
            existing_asset.is_registered_work = True
            claim = OwnershipClaim(
                asset_id=existing_asset.id,
                user_id=current_user.id,
                claim_type=claim_type or "author",
                registration_identifier=registration_identifier,
                rights_scope="All Rights Reserved Worldwide",
                notes=notes
            )
            db.add(claim)
            db.commit()
            db.refresh(existing_asset)
        return existing_asset

    # 2. Parse content
    try:
        file_type, extracted_text = DocumentMediaParser.parse_file(
            file_bytes=file_bytes,
            filename=file.filename,
            mime_type=file.content_type or "application/octet-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"File parsing error: {str(e)}")

    # 3. Save securely to disk
    storage_path, _ = StorageService.save_upload(file_bytes, file.filename)

    # 3. Create DB Asset
    asset = Asset(
        user_id=current_user.id,
        filename=file.filename,
        file_type=file_type,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(file_bytes),
        sha256_hash=sha256_hash,
        storage_path=str(storage_path),
        extracted_text=extracted_text,
        is_registered_work=is_registered_work
    )
    db.add(asset)
    db.flush()

    # 4. Generate & store initial fingerprints
    if file_type == "image":
        fps = ImageCopyrightDetector.generate_all_fingerprints(file_bytes)
        for f_type, f_val in fps.items():
            db.add(Fingerprint(
                asset_id=asset.id,
                fingerprint_type=f_type,
                hash_value=f_val
            ))

    # 5. Handle Mode B Ownership Claim if requested
    if is_registered_work:
        claim = OwnershipClaim(
            asset_id=asset.id,
            user_id=current_user.id,
            claim_type=claim_type or "author",
            registration_identifier=registration_identifier,
            rights_scope="All Rights Reserved Worldwide",
            notes=notes
        )
        db.add(claim)

    db.commit()
    db.refresh(asset)
    return asset

@router.get("", response_model=List[AssetResponse])
def list_assets(
    is_registered_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Asset).filter(Asset.user_id == current_user.id)
    if is_registered_only:
        query = query.filter(Asset.is_registered_work == True)
    return query.order_by(Asset.created_at.desc()).all()

@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.user_id == current_user.id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found.")
    return asset

@router.post("/{asset_id}/register-claim", response_model=AssetResponse)
def register_ownership_claim(
    asset_id: str,
    claim_in: OwnershipClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.user_id == current_user.id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found.")

    asset.is_registered_work = True
    
    existing_claim = db.query(OwnershipClaim).filter(OwnershipClaim.asset_id == asset.id).first()
    if existing_claim:
        existing_claim.claim_type = claim_in.claim_type
        existing_claim.registration_identifier = claim_in.registration_identifier
        existing_claim.rights_scope = claim_in.rights_scope
        existing_claim.notes = claim_in.notes
    else:
        claim = OwnershipClaim(
            asset_id=asset.id,
            user_id=current_user.id,
            claim_type=claim_in.claim_type,
            registration_identifier=claim_in.registration_identifier,
            rights_scope=claim_in.rights_scope,
            notes=claim_in.notes
        )
        db.add(claim)

    db.commit()
    db.refresh(asset)
    return asset

@router.delete("/{asset_id}")
def delete_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.user_id == current_user.id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found.")
    
    # Remove file on disk if exists
    try:
        p = Path(asset.storage_path)
        if p.exists():
            p.unlink()
    except Exception:
        pass

    db.delete(asset)
    db.commit()
    return {"message": "Asset deleted successfully."}
