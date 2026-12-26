"""
VARSA Shield AI — Reference Content Model
"""
import uuid
from datetime import datetime
from backend.extensions import db


class ReferenceContent(db.Model):
    __tablename__ = 'reference_content'

    id = db.Column(db.Integer, primary_key=True)
    reference_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    content_type = db.Column(db.String(20), nullable=False)  # text, image
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_hash = db.Column(db.String(64))
    file_size = db.Column(db.Integer)
    mime_type = db.Column(db.String(100))
    content_text = db.Column(db.Text)  # Extracted/stored text content
    content_fingerprint = db.Column(db.Text)  # JSON: fingerprint data
    image_hash_phash = db.Column(db.String(64))   # Perceptual hash
    image_hash_dhash = db.Column(db.String(64))   # Difference hash
    source_url = db.Column(db.String(1024))
    creator_info = db.Column(db.String(500))
    license_info = db.Column(db.String(500))
    description = db.Column(db.Text)
    indexing_status = db.Column(db.String(20), default='pending')  # pending, indexed, failed
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    matches = db.relationship('DetectionMatch', backref='reference', lazy='dynamic')

    def __repr__(self):
        return f'<Reference {self.reference_id} [{self.content_type}]>'
