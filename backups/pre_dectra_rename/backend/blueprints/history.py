"""
VARSA Shield AI — Detection History Blueprint
Searchable, filterable audit history with pagination, multi-category filters, and CSV export.
"""
import csv
import io
from flask import Blueprint, render_template, request, Response
from flask_login import login_required, current_user
from backend.models.detection import Detection

history_bp = Blueprint('history', __name__, url_prefix='/history')


@history_bp.route('/')
@login_required
def list_history():
    """Search and filter historical detection scans."""
    page = request.args.get('page', 1, type=int)
    search = (request.args.get('search') or request.args.get('q') or '').strip()
    det_type = request.args.get('type', '').strip().lower()
    status = request.args.get('status', '').strip().lower()
    sort_by = request.args.get('sort', 'newest').strip()

    query = Detection.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    # Global search query
    if search:
        query = query.filter(
            (Detection.file_name.ilike(f'%{search}%')) |
            (Detection.detection_id.ilike(f'%{search}%')) |
            (Detection.file_hash.ilike(f'%{search}%')) |
            (Detection.detection_type.ilike(f'%{search}%'))
        )

    # Multi-modality type filter
    if det_type in ['text', 'image', 'video', 'audio', 'code', 'website', 'link']:
        query = query.filter_by(detection_type=det_type)

    # Status filter
    if status:
        query = query.filter_by(status=status)

    # Sorting
    if sort_by == 'oldest':
        query = query.order_by(Detection.created_at.asc())
    elif sort_by == 'highest_score':
        query = query.order_by(Detection.similarity_score.desc())
    elif sort_by == 'lowest_score':
        query = query.order_by(Detection.similarity_score.asc())
    else:  # newest
        query = query.order_by(Detection.created_at.desc())

    pagination = query.paginate(page=page, per_page=12, error_out=False)

    return render_template(
        'dashboard/history.html',
        pagination=pagination,
        search=search,
        selected_type=det_type,
        selected_status=status,
        selected_sort=sort_by
    )


@history_bp.route('/export')
@login_required
def export_history():
    """Export filtered history records as standard CSV audit spreadsheet."""
    query = Detection.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    records = query.order_by(Detection.created_at.desc()).limit(1000).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Detection ID', 'Asset Filename', 'Modality', 'Status',
        'Similarity Score (%)', 'Matches Count', 'SHA-256 Hash', 'Created At (UTC)'
    ])

    for r in records:
        writer.writerow([
            r.detection_id,
            r.file_name,
            r.detection_type,
            r.status,
            r.similarity_score,
            r.match_count,
            r.file_hash or 'N/A',
            r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else ''
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=varsa_detection_history.csv"}
    )
