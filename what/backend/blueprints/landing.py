"""
VARSA Shield AI — Public Landing Blueprint
Public-facing showcase, features, architecture breakdown, and contact form.
Accessible without authentication.
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from backend.models.reference import ReferenceContent
from backend.models.detection import Detection

landing_bp = Blueprint('landing', __name__)


@landing_bp.route('/')
def index():
    # Public stats from actual database
    ref_count = ReferenceContent.query.count()
    completed_scans = Detection.query.filter_by(status='completed').count()
    return render_template(
        'landing.html',
        ref_count=ref_count,
        completed_scans=completed_scans
    )


@landing_bp.route('/contact', methods=['POST'])
def contact():
    name = request.form.get('name')
    email = request.form.get('email')
    message = request.form.get('message')
    flash("Thank you for contacting VARSA Shield AI. Our compliance team will review your inquiry.", "success")
    return redirect(url_for('landing.index') + "#contact")
