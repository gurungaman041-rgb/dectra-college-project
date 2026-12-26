"""
VARSA Shield AI — Analysis Job Model
"""
import uuid
from datetime import datetime
from backend.extensions import db


class AnalysisJob(db.Model):
    __tablename__ = 'analysis_jobs'

    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    detection_id = db.Column(db.Integer, db.ForeignKey('detections.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    analysis_type = db.Column(db.String(20), nullable=False)  # text, image
    status = db.Column(db.String(20), nullable=False, default='pending')
    # pending, processing, completed, failed, cancelled
    current_stage = db.Column(db.Integer, default=0)
    stage_name = db.Column(db.String(100), default='Queued')
    progress = db.Column(db.Float, default=0.0)  # 0 to 100
    similarity_threshold = db.Column(db.Float, default=0.30)
    settings_json = db.Column(db.Text)  # JSON string of analysis settings
    results_json = db.Column(db.Text)   # JSON string of analysis results
    error_message = db.Column(db.Text)
    retry_count = db.Column(db.Integer, default=0)
    max_retries = db.Column(db.Integer, default=2)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    matches = db.relationship('DetectionMatch', backref='analysis', lazy='dynamic')

    STAGES = [
        (1, 'Validating file'),
        (2, 'Extracting content'),
        (3, 'Generating fingerprints'),
        (4, 'Comparing reference content'),
        (5, 'Identifying potential matches'),
        (6, 'Preparing results'),
        (7, 'Finalizing evidence & report'),
    ]

    def update_stage(self, stage_num, stage_name=None):
        self.current_stage = stage_num
        if stage_name:
            self.stage_name = stage_name
        else:
            for num, name in self.STAGES:
                if num == stage_num:
                    self.stage_name = name
                    break
        self.progress = (stage_num / len(self.STAGES)) * 100

    def __repr__(self):
        return f'<AnalysisJob {self.analysis_id} [{self.status}]>'
