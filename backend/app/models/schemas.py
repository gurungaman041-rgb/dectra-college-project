from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

# User Schemas
class UserCreate(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    organization_name: Optional[str] = None
    role: Optional[str] = "creator"

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    organization_name: Optional[str]
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# Asset & Ownership Schemas
class OwnershipClaimCreate(BaseModel):
    claim_type: str = "author" # author, copyright_holder, exclusive_licensee
    registration_identifier: Optional[str] = None
    rights_scope: str = "All Rights Reserved Worldwide"
    notes: Optional[str] = None

class OwnershipClaimResponse(BaseModel):
    id: str
    claim_type: str
    registration_identifier: Optional[str]
    rights_scope: str
    notes: Optional[str]
    declared_at: datetime

    class Config:
        from_attributes = True

class AssetResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    is_registered_work: bool
    created_at: datetime
    ownership_claim: Optional[OwnershipClaimResponse] = None

    class Config:
        from_attributes = True

# Evidence Segment & Match Schemas
class MatchEvidenceSegmentResponse(BaseModel):
    id: str
    target_segment_index: int
    reference_segment_index: int
    target_excerpt: str
    reference_excerpt: str
    similarity_score: float
    method: str

    class Config:
        from_attributes = True

class MatchResponse(BaseModel):
    id: str
    reference_asset_id: Optional[str]
    reference_asset_filename: Optional[str] = None
    external_source_url: Optional[str]
    external_source_name: Optional[str]
    similarity_score: float
    detection_method: str
    risk_level: str
    evidence_segments: List[MatchEvidenceSegmentResponse] = []

    class Config:
        from_attributes = True

class EvidencePackageResponse(BaseModel):
    id: str
    scan_id: str
    manifest_sha256: str
    digital_signature: str
    verification_code: str
    created_at: datetime
    download_bundle_url: str
    download_report_url: str

    class Config:
        from_attributes = True

class ReviewDecisionCreate(BaseModel):
    verdict: str # 'confirmed_infringement', 'dismissed_fair_use', 'licensed_permitted', 'needs_more_evidence'
    reviewer_notes: str

class ReviewDecisionResponse(BaseModel):
    id: str
    scan_id: str
    verdict: str
    reviewer_notes: str
    decided_at: datetime
    reviewer_name: Optional[str] = None

    class Config:
        from_attributes = True

class ScanResponse(BaseModel):
    id: str
    target_asset_id: str
    target_filename: Optional[str] = None
    scan_mode: str
    status: str
    overall_similarity_score: float
    risk_level: str
    review_status: str = "unreviewed"
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    matches: List[MatchResponse] = []
    evidence_package: Optional[EvidencePackageResponse] = None
    review_decisions: List[ReviewDecisionResponse] = []

    class Config:
        from_attributes = True

class ScanRequest(BaseModel):
    asset_id: str
    scan_mode: Optional[str] = "inbound_detection"

# Verification Schemas
class VerificationRequest(BaseModel):
    verification_code: Optional[str] = None
    manifest_json_raw: Optional[str] = None

class VerificationResponse(BaseModel):
    is_valid: bool
    status_message: str
    verification_code: Optional[str] = None
    scan_id: Optional[str] = None
    generated_at: Optional[str] = None
    original_file_sha256: Optional[str] = None
    overall_similarity_score: Optional[float] = None
    risk_level: Optional[str] = None
    public_key_fingerprint: Optional[str] = None

# Monitoring Schemas
class MonitoringJobCreate(BaseModel):
    asset_id: str
    frequency_hours: Optional[int] = 24

class MonitoringAlertResponse(BaseModel):
    id: str
    asset_id: str
    asset_filename: Optional[str] = None
    source_url: str
    source_name: str
    similarity_score: float
    evidence_snippet: Optional[str]
    status: str
    detected_at: datetime

    class Config:
        from_attributes = True

class MonitoringAlertUpdate(BaseModel):
    status: str # 'under_review', 'resolved', 'ignored'

class MonitoringJobResponse(BaseModel):
    id: str
    asset_id: str
    asset_filename: Optional[str] = None
    status: str
    frequency_hours: int
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    alerts_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True

class StatsResponse(BaseModel):
    total_assets: int
    protected_assets: int
    scans_completed: int
    high_risk_matches: int
    active_monitoring_jobs: int
    evidence_packages_issued: int
