"""
VARSA Shield AI — Main Dashboard Blueprint
Forensic analytics, dynamic database telemetry, activity feeds, and quick actions.
"""
from datetime import datetime, timedelta
from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from backend.models.detection import Detection, DetectionMatch
from backend.models.analysis import AnalysisJob
from backend.models.evidence import EvidenceRecord
from backend.models.report import Report
from backend.models.reference import ReferenceContent

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
def home():
    from backend.services.ocr_service import OCRService
    user_id = current_user.id
    is_admin = current_user.is_admin

    # Base query filter (admin sees all, normal user sees only their own)
    def filter_user(query_cls):
        if is_admin:
            return query_cls.query
        return query_cls.query.filter_by(user_id=user_id)

    # Actual database statistics
    total_scans = filter_user(Detection).count()
    text_scans = filter_user(Detection).filter_by(detection_type='text').count()
    image_scans = filter_user(Detection).filter_by(detection_type='image').count()
    video_scans = filter_user(Detection).filter_by(detection_type='video').count()
    audio_scans = filter_user(Detection).filter_by(detection_type='audio').count()
    code_scans = filter_user(Detection).filter_by(detection_type='code').count()

    potential_matches = filter_user(Detection).filter(Detection.match_count > 0).count()
    pending_jobs = filter_user(AnalysisJob).filter(AnalysisJob.status.in_(['pending', 'processing'])).count()
    completed_scans = filter_user(Detection).filter_by(status='completed').count()

    # Recent scans (up to 8)
    recent_detections = filter_user(Detection).order_by(Detection.created_at.desc()).limit(8).all()

    # Recent reports (up to 5)
    recent_reports = filter_user(Report).order_by(Report.generated_at.desc()).limit(5).all()

    # Total reference documents in system
    total_references = ReferenceContent.query.count()

    # Engine status
    engine_status = {
        "text_detector": "ONLINE",
        "image_detector": "ONLINE (pHash/ORB)",
        "video_detector": "ONLINE (OpenCV CV2)",
        "audio_detector": "ONLINE (FFT Landmark)",
        "code_detector": "ONLINE (AST Parser)",
        "ocr_service": "ONLINE" if OCRService.is_available() else "STANDBY (pytesseract)",
        "evidence_vault": "ONLINE (SHA-256)",
        "database": "ACTIVE (WAL)",
        "indexed_references": total_references
    }

    # Chart data: detection activity over last 7 days
    today = datetime.utcnow().date()
    date_labels = []
    text_counts = []
    image_counts = []

    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        date_str = day.strftime('%b %d')
        date_labels.append(date_str)

        start = datetime.combine(day, datetime.min.time())
        end = datetime.combine(day, datetime.max.time())

        t_cnt = filter_user(Detection).filter(
            Detection.detection_type == 'text',
            Detection.created_at >= start,
            Detection.created_at <= end
        ).count()

        img_cnt = filter_user(Detection).filter(
            Detection.detection_type == 'image',
            Detection.created_at >= start,
            Detection.created_at <= end
        ).count()

        text_counts.append(t_cnt)
        image_counts.append(img_cnt)

    return render_template(
        'dashboard/home.html',
        total_scans=total_scans,
        text_scans=text_scans,
        image_scans=image_scans,
        potential_matches=potential_matches,
        pending_jobs=pending_jobs,
        completed_scans=completed_scans,
        recent_detections=recent_detections,
        recent_reports=recent_reports,
        engine_status=engine_status,
        date_labels=date_labels,
        text_counts=text_counts,
        image_counts=image_counts
    )


@dashboard_bp.route('/help')
@login_required
def help_docs():
    """Help, methodology, and legal documentation."""
    return render_template('dashboard/help.html')

