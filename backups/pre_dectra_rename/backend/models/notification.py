"""
VARSA Shield AI — Notification Model
"""
from datetime import datetime
from backend.extensions import db


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    notification_type = db.Column(db.String(50), nullable=False)
    # analysis_completed, match_detected, report_generated, evidence_saved, analysis_failed, security
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text)
    link = db.Column(db.String(512))  # Optional link to relevant page
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f'<Notification {self.id} [{self.notification_type}]>'
