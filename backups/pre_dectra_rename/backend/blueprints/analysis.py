"""
VARSA Shield AI — Analysis Core Blueprint
Run Analysis workspace, stage-by-stage real-time monitoring, queue management, and async worker trigger.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.analysis import AnalysisJob
from backend.models.detection import Detection

analysis_bp = Blueprint('analysis', __name__, url_prefix='/analysis')


@analysis_bp.route('/<analysis_id>')
@login_required
def view_analysis(analysis_id):
    """The central analysis workspace showing file info, settings, and live 7-stage progress."""
    job = AnalysisJob.query.filter_by(analysis_id=analysis_id).first_or_404()

    # User authorization check
    if not current_user.is_admin and job.user_id != current_user.id:
        flash('Access denied. You can only inspect your own analysis tasks.', 'danger')
        return redirect(url_for('dashboard.home'))

    detection = Detection.query.get_or_404(job.detection_id)
    return render_template(
        'dashboard/analysis_run.html',
        job=job,
        detection=detection,
        stages=AnalysisJob.STAGES
    )


@analysis_bp.route('/start/<analysis_id>', methods=['POST'])
@login_required
def start_analysis(analysis_id):
    """Trigger background analysis execution for a job."""
    job = AnalysisJob.query.filter_by(analysis_id=analysis_id).first_or_404()

    if not current_user.is_admin and job.user_id != current_user.id:
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    # Update threshold from user input if provided
    threshold_str = request.form.get('threshold') or (request.json.get('threshold') if request.is_json else None)
    if threshold_str:
        try:
            job.similarity_threshold = float(threshold_str) / 100.0 if float(threshold_str) > 1 else float(threshold_str)
        except ValueError:
            pass

    job.status = 'processing'
    db.session.commit()

    # Launch async background thread
    from backend.services.analysis_pipeline import AnalysisPipeline
    pipeline = AnalysisPipeline(current_app._get_current_object())
    pipeline.run_analysis_async(analysis_id)

    if request.is_json:
        return jsonify({"success": True, "message": "Analysis initiated in background worker."})
    flash('Analysis pipeline initiated. Monitoring stage progress...', 'info')
    return redirect(url_for('analysis.view_analysis', analysis_id=analysis_id))


@analysis_bp.route('/cancel/<analysis_id>', methods=['POST'])
@login_required
def cancel_analysis(analysis_id):
    """Cancel a pending or processing job."""
    job = AnalysisJob.query.filter_by(analysis_id=analysis_id).first_or_404()

    if not current_user.is_admin and job.user_id != current_user.id:
        flash('Unauthorized to cancel this job.', 'danger')
        return redirect(url_for('analysis.queue'))

    if job.status in ['pending', 'processing']:
        job.status = 'cancelled'
        job.stage_name = 'Cancelled by user'
        db.session.commit()
        flash('Analysis job successfully cancelled.', 'warning')

    return redirect(url_for('analysis.queue'))


@analysis_bp.route('/queue')
@login_required
def queue():
    """Analysis Queue view displaying active and historical pipeline jobs."""
    query = AnalysisJob.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    jobs = query.order_by(AnalysisJob.created_at.desc()).all()
    return render_template('dashboard/analysis_queue.html', jobs=jobs)


@analysis_bp.route('/api/status/<analysis_id>')
@login_required
def api_status(analysis_id):
    """JSON telemetry endpoint polled by frontend during analysis."""
    job = AnalysisJob.query.filter_by(analysis_id=analysis_id).first()
    if not job:
        return jsonify({"success": False, "error": "Job not found"}), 404

    if not current_user.is_admin and job.user_id != current_user.id:
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    detection = Detection.query.get(job.detection_id)

    return jsonify({
        "success": True,
        "analysis_id": job.analysis_id,
        "status": job.status,
        "current_stage": job.current_stage,
        "stage_name": job.stage_name,
        "progress": round(job.progress, 1),
        "error_message": job.error_message,
        "completed": job.status in ['completed', 'failed', 'cancelled'],
        "similarity_score": detection.similarity_score if detection else 0.0,
        "match_count": detection.match_count if detection else 0,
        "detection_id": detection.detection_id if detection else None
    })
