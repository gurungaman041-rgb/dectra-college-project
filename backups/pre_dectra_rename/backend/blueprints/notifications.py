"""
VARSA Shield AI — Notifications Blueprint
User alert inbox, unread counts, status transitions, and quick navigation.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from backend.services.notification_service import NotificationService
from backend.models.notification import Notification

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')


@notifications_bp.route('/')
@login_required
def index():
    """Display user notifications feed."""
    notifs = NotificationService.get_user_notifications(current_user.id, limit=50)
    return render_template('dashboard/notifications.html', notifications=notifs)


@notifications_bp.route('/<int:id>/read', methods=['POST'])
@login_required
def mark_read(id):
    """Mark single notification as read."""
    NotificationService.mark_as_read(id, current_user.id)
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    """Mark all notifications as read."""
    NotificationService.mark_all_as_read(current_user.id)
    flash('All notifications marked as read.', 'info')
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/api/unread-count')
@login_required
def api_unread_count():
    """Unread count for top nav dynamic pill."""
    count = NotificationService.get_unread_count(current_user.id)
    return jsonify({"count": count})
