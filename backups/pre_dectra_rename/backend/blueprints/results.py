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

    # Parse job summary results (originality score, detection status, search scope)
    job_results = {}
    if job and job.results_json:
        try:
            job_results = json.loads(job.results_json)
        except Exception:
            job_results = {}

    # Parse comparison details for matches
    processed_matches = []
    has_confirmed_match = False
    for m in matches:
        comp_info = {}
        if m.comparison_data:
            try:
                comp_info = json.loads(m.comparison_data)
            except Exception:
                pass
        if comp_info.get("detection_status_code") == "confirmed_match":
            has_confirmed_match = True
        processed_matches.append({
            "record": m,
            "details": comp_info
        })

    # Determine result category & confirmed vs possible status
    score = round(detection.similarity_score or 0.0, 2)
    originality_score = round(job_results.get("originality_score", max(0.0, 100.0 - score)), 2)
    search_scope = job_results.get("search_scope")

    if detection.detection_type == 'code':
        detection_status = job_results.get("detection_status")
        if not detection_status:
            if has_confirmed_match:
                detection_status = "Confirmed Match"
            elif processed_matches:
                detection_status = "Possible Similarity"
            else:
                detection_status = "No Significant Match"

        if detection_status == "Confirmed Match":
            result_category = "Confirmed Source Code Match"
            badge_class = "danger"
        elif detection_status == "Possible Similarity":
            result_category = "Possible Code Similarity Detected"
            badge_class = "warning"
        else:
            result_category = "No Significant Match Detected"
            badge_class = "success"
    else:
        detection_status = (
            "Confirmed Match" if score >= 70.0
            else ("Possible Similarity" if score >= 35.0 else "No Significant Match")
        )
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
        badge_class=badge_class,
        originality_score=originality_score,
        detection_status=detection_status,
        search_scope=search_scope
    )
