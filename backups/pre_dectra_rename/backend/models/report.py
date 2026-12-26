"""
VARSA Shield AI — Report Model
"""
import uuid
from datetime import datetime
from backend.extensions import db


class Report(db.Model):
    __tablename__ = 'reports'

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    detection_id = db.Column(db.Integer, db.ForeignKey('detections.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(512))
    report_type = db.Column(db.String(30), default='detection')  # detection, evidence, summary
    status = db.Column(db.String(20), default='generated')  # generated, downloaded
    file_size = db.Column(db.Integer)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f'<Report {self.report_id}>'
