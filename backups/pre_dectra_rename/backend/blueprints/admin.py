"""
VARSA Shield AI — Administration Blueprint
System supervision, user lifecycle, system audit logs, and database backup controls.
Protected: Admin role strictly enforced.
"""
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.user import User
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.models.evidence import EvidenceRecord
from backend.models.reference import ReferenceContent
from backend.models.audit import AuditLog

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Administrator privileges required to access this console.', 'danger')
            return redirect(url_for('dashboard.home'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    """Main administrative command console."""
    from backend.services.backup_service import BackupService
    from backend.services.ocr_service import OCRService
    from backend.services.assistant_service import AssistantService
    from backend.services.assistant_providers import SUPPORTED_PROVIDERS, get_provider_availability

    ai_config = AssistantService.get_or_create_config()
    ai_providers = {k: get_provider_availability(k) for k in SUPPORTED_PROVIDERS}

    users = User.query.order_by(User.created_at.desc()).all()
    detections = Detection.query.order_by(Detection.created_at.desc()).limit(10).all()
    jobs = AnalysisJob.query.order_by(AnalysisJob.created_at.desc()).limit(10).all()
    audit_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(20).all()
    backups = BackupService.list_backups()

    stats = {
        "total_users": User.query.count(),
        "total_detections": Detection.query.count(),
        "total_references": ReferenceContent.query.count(),
        "total_evidence": EvidenceRecord.query.count(),
        "ocr_status": "ONLINE" if OCRService.is_available() else "STANDBY"
    }

    return render_template(
        'dashboard/admin/dashboard.html',
        users=users,
        detections=detections,
        jobs=jobs,
        audit_logs=audit_logs,
        backups=backups,
        stats=stats,
        ai_config=ai_config,
        ai_providers=ai_providers
    )


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@login_required
@admin_required
def toggle_user_status(user_id):
    """Activate or deactivate user account."""
    if user_id == current_user.id:
        flash('You cannot deactivate your own administrative account.', 'warning')
        return redirect(url_for('admin.dashboard'))

    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()

    status_str = "activated" if user.is_active else "deactivated"
    flash(f"User {user.email} successfully {status_str}.", "info")
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/backup/create', methods=['POST'])
@login_required
@admin_required
def create_backup():
    """Create a new transactional hot backup of SQLite database."""
    from backend.services.backup_service import BackupService
    try:
        res = BackupService.create_database_backup(note="Manual admin triggered backup")
        flash(f"Hot backup created: {res['filename']} ({res['size_bytes'] / 1024:.1f} KB)", "success")
    except Exception as e:
        flash(f"Backup failed: {str(e)}", "danger")
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/backup/restore/<filename>', methods=['POST'])
@login_required
@admin_required
def restore_backup(filename):
    """Restore database from backup file."""
    from backend.services.backup_service import BackupService
    try:
        res = BackupService.restore_backup(filename)
        if res.get("success"):
            flash(f"Database successfully restored from {filename}!", "success")
        else:
            flash(f"Restore failed: {res.get('error')}", "danger")
    except Exception as e:
        flash(f"Restoration error: {str(e)}", "danger")
    return redirect(url_for('admin.dashboard'))
