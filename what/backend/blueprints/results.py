"""
VARSA Shield AI — Detection Results Blueprint
Side-by-side forensic comparison, segment diff, source attribution, and actions.
"""
import json
from flask import Blueprint, render_template, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from backend.models.detection import Detection, DetectionMatch
from backend.models.analysis import AnalysisJob
from backend.models.report import Report
from backend.models.evidence import EvidenceRecord

results_bp = Blueprint('results', __name__, url_prefix='/results')


@results_bp.route('/<detection_id>')
@login_required
def view_results(detection_id):
    """Detailed forensic results view with side-by-side diff."""
    detection = Detection.query.filter_by(detection_id=detection_id).first_or_404()

    # User authorization check
    if not current_user.is_admin and detection.user_id != current_user.id:
        flash('Access denied. You can only view your own forensic results.', 'danger')
        return redirect(url_for('dashboard.home'))

    # Fetch associated analysis job
    job = AnalysisJob.query.filter_by(detection_id=detection.id).order_by(AnalysisJob.created_at.desc()).first()

    # Fetch all matches with reference details
    matches = DetectionMatch.query.filter_by(detection_id=detection.id).order_by(
        DetectionMatch.similarity_score.desc()
    ).all()

    # Check for existing report and evidence
    report = Report.query.filter_by(detection_id=detection.id).order_by(Report.generated_at.desc()).first()
    evidence = EvidenceRecord.query.filter_by(detection_id=detection.id).order_by(EvidenceRecord.created_at.desc()).first()

    # Parse comparison details for matches
    processed_matches = []
    for m in matches:
        comp_info = {}
        if m.comparison_data:
            try:
                comp_info = json.loads(m.comparison_data)
            except Exception:
                pass
        processed_matches.append({
            "record": m,
            "details": comp_info
        })

    # Determine result category
    score = detection.similarity_score or 0.0
    if score >= 70.0:
        result_category = "High similarity requiring human review"
        badge_class = "danger"
    elif score >= 35.0:
        result_category = "Potential similarity detected"
        badge_class = "warning"
    elif score > 0.0:
        result_category = "Low similarity detected"
        badge_class = "info"
    else:
        result_category = "No significant match detected"
        badge_class = "success"

    return render_template(
        'dashboard/results.html',
        detection=detection,
        job=job,
        matches=processed_matches,
        report=report,
        evidence=evidence,
        result_category=result_category,
        badge_class=badge_class
    )
