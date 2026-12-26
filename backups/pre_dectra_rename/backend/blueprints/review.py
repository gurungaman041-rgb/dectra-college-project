"""
VARSA Shield AI — Manual Review & False Positive Blueprint
Human-in-the-loop audit verification, match confirmation, and false positive dismissal.
"""
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.detection import DetectionMatch, Detection
from backend.models.audit import ManualReview

review_bp = Blueprint('review', __name__, url_prefix='/review')


@review_bp.route('/')
@login_required
def index():
    """List matches requiring or pending manual review."""
    query = DetectionMatch.query.join(Detection)
    if not current_user.is_admin:
        query = query.filter(Detection.user_id == current_user.id)

    matches = query.order_by(DetectionMatch.created_at.desc()).all()
    return render_template('dashboard/manual_review.html', matches=matches)


@review_bp.route('/<int:match_id>/decision', methods=['POST'])
@login_required
def submit_decision(match_id):
    """Record reviewer determination (confirmed infringement vs dismissed false positive)."""
    match = DetectionMatch.query.get_or_404(match_id)
    detection = Detection.query.get(match.detection_id)

    if not current_user.is_admin and detection.user_id != current_user.id:
        flash('Unauthorized to submit review on this match.', 'danger')
        return redirect(url_for('review.index'))

    decision = request.form.get('decision')  # 'confirmed', 'dismissed', or 'inconclusive'
    notes = request.form.get('notes', '').strip()

    if decision not in ['confirmed', 'dismissed', 'inconclusive']:
        flash('Invalid decision selected. Choose Accept, Dismiss, or Inconclusive.', 'danger')
        return redirect(url_for('review.index'))

    match.review_status = decision

    review_entry = ManualReview(
        match_id=match.id,
        reviewer_id=current_user.id,
        decision=decision,
        notes=notes,
        reviewed_at=datetime.utcnow()
    )
    db.session.add(review_entry)
    db.session.commit()

    if decision == 'confirmed':
        flash('Match accepted/confirmed as verified similarity correspondence.', 'warning')
    elif decision == 'inconclusive':
        flash('Match recorded as inconclusive pending further evidentiary discovery.', 'info')
    else:
        flash('Match dismissed as false positive / non-infringing reference.', 'info')

    return redirect(url_for('review.index'))
