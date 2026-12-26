"""
VARSA Shield AI — Evidence Record Model
"""
import uuid
from datetime import datetime
from backend.extensions import db


class EvidenceRecord(db.Model):
    __tablename__ = 'evidence_records'

    id = db.Column(db.Integer, primary_key=True)
    evidence_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    detection_id = db.Column(db.Integer, db.ForeignKey('detections.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    original_file_name = db.Column(db.String(255))
    original_file_path = db.Column(db.String(512))
    original_file_hash = db.Column(db.String(64))
    matched_reference_id = db.Column(db.Integer, db.ForeignKey('reference_content.id', ondelete='SET NULL'))
    matched_file_path = db.Column(db.String(512))
    similarity_score = db.Column(db.Float)
    evidence_status = db.Column(db.String(20), default='preserved')  # preserved, verified, archived, deleted
    integrity_verified = db.Column(db.Boolean, default=False)
    last_verified_at = db.Column(db.DateTime)
    metadata_json = db.Column(db.Text)  # JSON: additional metadata
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    matched_reference = db.relationship('ReferenceContent', backref='evidence_records')
    access_logs = db.relationship('EvidenceAccessLog', backref='evidence', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Evidence {self.evidence_id} [{self.evidence_status}]>'


class EvidenceAccessLog(db.Model):
    __tablename__ = 'evidence_access_logs'

    id = db.Column(db.Integer, primary_key=True)
    evidence_id = db.Column(db.Integer, db.ForeignKey('evidence_records.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    action = db.Column(db.String(50), nullable=False)  # viewed, downloaded, verified, modified, deleted
    ip_address = db.Column(db.String(45))
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
