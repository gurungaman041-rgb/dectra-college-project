"""
VARSA Shield AI — Profile & Settings Blueprint
User profile management, credential updates, security audit, and data privacy rights.
"""
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user, logout_user
from backend.extensions import db
from backend.models.user import User
from backend.models.audit import AuditLog
from backend.models.detection import Detection
from backend.models.evidence import EvidenceRecord

profile_bp = Blueprint('profile', __name__, url_prefix='/profile')


@profile_bp.route('/')
@login_required
def view_profile():
    """Display user profile, security stats, and data footprint."""
    scans_count = Detection.query.filter_by(user_id=current_user.id).count()
    evidence_count = EvidenceRecord.query.filter_by(user_id=current_user.id).count()
    return render_template(
        'dashboard/profile.html',
        scans_count=scans_count,
        evidence_count=evidence_count
    )


@profile_bp.route('/update', methods=['POST'])
@login_required
def update_profile():
    """Update profile information."""
    full_name = request.form.get('full_name', '').strip()
    if not full_name:
        flash('Full name cannot be empty.', 'danger')
        return redirect(url_for('profile.view_profile'))

    current_user.full_name = full_name
    db.session.commit()

    flash('Profile updated successfully.', 'success')
    return redirect(url_for('profile.view_profile'))


@profile_bp.route('/settings')
@login_required
def settings():
    """Security and preferences configuration."""
    recent_activity = AuditLog.query.filter_by(user_id=current_user.id).order_by(
        AuditLog.created_at.desc()
    ).limit(10).all()
    return render_template('dashboard/settings.html', recent_activity=recent_activity)


@profile_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Secure password rotation."""
    current_pw = request.form.get('current_password', '')
    new_pw = request.form.get('new_password', '')
    confirm_pw = request.form.get('confirm_password', '')

    if not current_user.check_password(current_pw):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('profile.settings'))

    if new_pw != confirm_pw:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('profile.settings'))

    if len(new_pw) < 8:
        flash('Password must be at least 8 characters long.', 'danger')
        return redirect(url_for('profile.settings'))

    current_user.set_password(new_pw)
    db.session.commit()

    log = AuditLog(
        user_id=current_user.id,
        action='PASSWORD_CHANGED',
        resource_type='user',
        resource_id=str(current_user.id),
        details="User rotated login password",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    flash('Password changed successfully.', 'success')
    return redirect(url_for('profile.settings'))


@profile_bp.route('/delete-account', methods=['POST'])
@login_required
def delete_account():
    """GDPR / User data privacy right: remove user account with confirmation."""
    confirm = request.form.get('confirm_text')
    if confirm != 'DELETE MY ACCOUNT':
        flash('Please type "DELETE MY ACCOUNT" exactly to confirm account deletion.', 'warning')
        return redirect(url_for('profile.settings'))

    user_id = current_user.id
    logout_user()

    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()

    flash('Your account and associated private data have been removed.', 'info')
    return redirect(url_for('landing.index'))
