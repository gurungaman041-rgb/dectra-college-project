"""
VARSA Shield AI — Detection & Match Models
"""
import uuid
from datetime import datetime
from backend.extensions import db


class Detection(db.Model):
    __tablename__ = 'detections'

    id = db.Column(db.Integer, primary_key=True)
    detection_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    detection_type = db.Column(db.String(20), nullable=False)  # text, image
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_hash = db.Column(db.String(64))
    file_size = db.Column(db.Integer)
    mime_type = db.Column(db.String(100))
    extracted_text = db.Column(db.Text)
    word_count = db.Column(db.Integer, default=0)
    char_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(30), nullable=False, default='uploaded')
    # uploaded, analyzing, completed, failed, cancelled
    similarity_score = db.Column(db.Float, default=0.0)
    match_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    analysis_jobs = db.relationship('AnalysisJob', backref='detection', lazy='dynamic')
    matches = db.relationship('DetectionMatch', backref='detection', lazy='dynamic', cascade='all, delete-orphan')
    evidence_records = db.relationship('EvidenceRecord', backref='detection', lazy='dynamic')
    reports = db.relationship('Report', backref='detection', lazy='dynamic')

    def __repr__(self):
        return f'<Detection {self.detection_id} [{self.detection_type}]>'


class DetectionMatch(db.Model):
    __tablename__ = 'detection_matches'

    id = db.Column(db.Integer, primary_key=True)
    detection_id = db.Column(db.Integer, db.ForeignKey('detections.id', ondelete='CASCADE'), nullable=False, index=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('analysis_jobs.id', ondelete='SET NULL'), index=True)
    reference_id = db.Column(db.Integer, db.ForeignKey('reference_content.id', ondelete='SET NULL'), index=True)
    similarity_score = db.Column(db.Float, nullable=False, default=0.0)
    match_type = db.Column(db.String(50))  # exact, near_duplicate, partial, semantic
    matched_content = db.Column(db.Text)
    original_content = db.Column(db.Text)
    comparison_data = db.Column(db.Text)  # JSON: detailed comparison info
    review_status = db.Column(db.String(20), default='pending')  # pending, confirmed, dismissed
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    reviews = db.relationship('ManualReview', backref='match', lazy='dynamic')

    def __repr__(self):
        return f'<Match det={self.detection_id} ref={self.reference_id} score={self.similarity_score}>'
