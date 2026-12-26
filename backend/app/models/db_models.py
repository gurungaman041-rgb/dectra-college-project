import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    organization_name = Column(String(255), nullable=True)
    role = Column(String(50), default="creator") # creator, enterprise, auditor
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    assets = relationship("Asset", back_populates="owner", cascade="all, delete-orphan")
    scan_jobs = relationship("ScanJob", back_populates="user", cascade="all, delete-orphan")

class Asset(Base):
    __tablename__ = "assets"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False) # 'text', 'image'
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), index=True, nullable=False)
    storage_path = Column(Text, nullable=False)
    extracted_text = Column(Text, nullable=True) # Normalized text content for text assets
    is_registered_work = Column(Boolean, default=False) # Mode B registration flag
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="assets")
    ownership_claim = relationship("OwnershipClaim", back_populates="asset", uselist=False, cascade="all, delete-orphan")
    fingerprints = relationship("Fingerprint", back_populates="asset", cascade="all, delete-orphan")
    scan_jobs = relationship("ScanJob", back_populates="target_asset", cascade="all, delete-orphan")

class OwnershipClaim(Base):
    __tablename__ = "ownership_claims"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, unique=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    claim_type = Column(String(50), nullable=False) # 'author', 'copyright_holder', 'exclusive_licensee'
    registration_identifier = Column(String(100), nullable=True) # e.g. US Copyright reg # or internal ID
    rights_scope = Column(String(255), default="All Rights Reserved Worldwide")
    notes = Column(Text, nullable=True)
    declared_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    asset = relationship("Asset", back_populates="ownership_claim")

class Fingerprint(Base):
    __tablename__ = "fingerprints"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    fingerprint_type = Column(String(50), nullable=False) # 'phash', 'dhash', 'ahash', 'tfidf', 'ngram'
    hash_value = Column(Text, nullable=False)
    segment_index = Column(Integer, default=0)
    extra_metadata = Column(Text, nullable=True) # JSON string
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    asset = relationship("Asset", back_populates="fingerprints")

class ScanJob(Base):
    __tablename__ = "scan_jobs"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    target_asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    scan_mode = Column(String(50), nullable=False) # 'inbound_detection', 'outbound_monitoring'
    status = Column(String(50), default="queued") # 'queued', 'processing', 'completed', 'failed'
    overall_similarity_score = Column(Float, default=0.0)
    risk_level = Column(String(20), default="low") # 'low', 'medium', 'high'
    review_status = Column(String(30), default="unreviewed") # 'unreviewed', 'under_review', 'adjudicated'
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="scan_jobs")
    target_asset = relationship("Asset", back_populates="scan_jobs")
    matches = relationship("Match", back_populates="scan_job", cascade="all, delete-orphan")
    evidence_package = relationship("EvidencePackage", back_populates="scan_job", uselist=False, cascade="all, delete-orphan")
    review_decisions = relationship("ReviewDecision", back_populates="scan_job", cascade="all, delete-orphan")

class ReviewDecision(Base):
    __tablename__ = "review_decisions"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    scan_id = Column(String(36), ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    verdict = Column(String(50), nullable=False) # 'confirmed_infringement', 'dismissed_fair_use', 'licensed_permitted', 'needs_more_evidence'
    reviewer_notes = Column(Text, nullable=False)
    decided_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    scan_job = relationship("ScanJob", back_populates="review_decisions")
    reviewer = relationship("User")

class Match(Base):
    __tablename__ = "matches"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    scan_id = Column(String(36), ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False)
    reference_asset_id = Column(String(36), ForeignKey("assets.id", ondelete="SET NULL"), nullable=True)
    external_source_url = Column(Text, nullable=True)
    external_source_name = Column(String(255), nullable=True)
    similarity_score = Column(Float, nullable=False)
    detection_method = Column(String(100), nullable=False) # e.g. 'Perceptual pHash (Hamming: 3)', 'Hybrid TF-IDF + Shingling'
    risk_level = Column(String(20), nullable=False) # 'low', 'medium', 'high'
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    scan_job = relationship("ScanJob", back_populates="matches")
    reference_asset = relationship("Asset")
    evidence_segments = relationship("MatchEvidenceSegment", back_populates="match", cascade="all, delete-orphan")

class MatchEvidenceSegment(Base):
    __tablename__ = "match_evidence_segments"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    match_id = Column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False)
    target_segment_index = Column(Integer, default=0)
    reference_segment_index = Column(Integer, default=0)
    target_excerpt = Column(Text, nullable=False)
    reference_excerpt = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=False)
    method = Column(String(50), nullable=False)

    match = relationship("Match", back_populates="evidence_segments")

class EvidencePackage(Base):
    __tablename__ = "evidence_packages"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    scan_id = Column(String(36), ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False, unique=True)
    manifest_sha256 = Column(String(64), nullable=False)
    digital_signature = Column(Text, nullable=False)
    public_key_pem = Column(Text, nullable=False)
    package_storage_path = Column(Text, nullable=False)
    report_storage_path = Column(Text, nullable=False)
    verification_code = Column(String(32), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    scan_job = relationship("ScanJob", back_populates="evidence_package")
    chain_of_custody_logs = relationship("ChainOfCustodyLog", back_populates="evidence_package", cascade="all, delete-orphan")

class ChainOfCustodyLog(Base):
    __tablename__ = "chain_of_custody_logs"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    evidence_package_id = Column(String(36), ForeignKey("evidence_packages.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(50), nullable=False) # 'created', 'viewed', 'exported', 'verified'
    actor_email = Column(String(255), nullable=True)
    ip_address = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    logged_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    evidence_package = relationship("EvidencePackage", back_populates="chain_of_custody_logs")

class MonitoringJob(Base):
    __tablename__ = "monitoring_jobs"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), default="active") # 'active', 'paused'
    frequency_hours = Column(Integer, default=24)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    asset = relationship("Asset")
    alerts = relationship("MonitoringAlert", back_populates="monitoring_job", cascade="all, delete-orphan")

class MonitoringAlert(Base):
    __tablename__ = "monitoring_alerts"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    monitoring_job_id = Column(String(36), ForeignKey("monitoring_jobs.id", ondelete="CASCADE"), nullable=False)
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    source_url = Column(Text, nullable=False)
    source_name = Column(String(255), nullable=False)
    similarity_score = Column(Float, nullable=False)
    evidence_snippet = Column(Text, nullable=True)
    status = Column(String(20), default="new") # 'new', 'under_review', 'resolved', 'ignored'
    detected_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    monitoring_job = relationship("MonitoringJob", back_populates="alerts")
    asset = relationship("Asset")
