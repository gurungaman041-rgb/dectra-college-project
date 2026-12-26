"""
VARSA Shield AI — Reports Blueprint
Download, view, and generate courtroom-grade PDF forensic reports.
"""
from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from backend.models.report import Report
from backend.models.detection import Detection

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/')
@login_required
def index():
    """List all generated forensic PDF dossiers."""
    query = Report.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    reports = query.order_by(Report.generated_at.desc()).all()
    return render_template('dashboard/reports.html', reports=reports)


@reports_bp.route('/<report_id>/download')
@login_required
def download_report(report_id):
    """Download forensic PDF report."""
    report = Report.query.filter_by(report_id=report_id).first_or_404()

    if not current_user.is_admin and report.user_id != current_user.id:
        flash('Unauthorized to download this report.', 'danger')
        return redirect(url_for('reports.index'))

    p = Path(report.file_path)
    if not p.exists():
        flash('Report file is not present on disk.', 'danger')
        return redirect(url_for('reports.index'))

    return send_file(
        str(p),
        as_attachment=True,
        download_name=report.file_name or f"{report.report_id}.pdf",
        mimetype='application/pdf'
    )


@reports_bp.route('/generate/<detection_id>', methods=['POST'])
@login_required
def generate_report(detection_id):
    """Generate a new PDF report on demand for a detection."""
    detection = Detection.query.filter_by(detection_id=detection_id).first_or_404()

    if not current_user.is_admin and detection.user_id != current_user.id:
        flash('Unauthorized to generate a report for this detection.', 'danger')
        return redirect(url_for('dashboard.home'))

    try:
        from backend.services.report_service import ReportGeneratorService
        report = ReportGeneratorService.generate_pdf_report(detection, current_user.id)
        flash(f'Forensic PDF report {report.report_id} generated successfully!', 'success')
        return redirect(url_for('reports.download_report', report_id=report.report_id))
    except Exception as e:
        flash(f'Failed to generate report: {str(e)}', 'danger')
        return redirect(url_for('results.view_results', detection_id=detection_id))
