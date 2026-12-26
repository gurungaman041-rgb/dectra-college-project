"""
VARSA Shield AI — Audit Log & Manual Review Models
"""
from datetime import datetime
from backend.extensions import db


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), index=True)
    action = db.Column(db.String(100), nullable=False)
    resource_type = db.Column(db.String(50))  # user, detection, analysis, evidence, report, reference
    resource_id = db.Column(db.String(50))
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f'<AuditLog {self.action} by user={self.user_id}>'


class ManualReview(db.Model):
    __tablename__ = 'manual_reviews'

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('detection_matches.id', ondelete='CASCADE'), nullable=False, index=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), index=True)
    decision = db.Column(db.String(20), nullable=False)  # confirmed, dismissed
    notes = db.Column(db.Text)
    reviewed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    reviewer = db.relationship('User', backref='reviews')

    def __repr__(self):
        return f'<Review match={self.match_id} [{self.decision}]>'
