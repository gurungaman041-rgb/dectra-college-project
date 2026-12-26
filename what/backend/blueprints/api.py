"""
VARSA Shield AI — REST API Blueprint
JSON endpoints for programmatic inspection and AJAX components.
"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from backend.models.detection import Detection
from backend.models.evidence import EvidenceRecord
from backend.services.evidence_service import EvidenceService

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


@api_bp.route('/health')
def health():
    """System health probe."""
    return jsonify({
        "status": "healthy",
        "service": "VARSA Shield AI",
        "version": "2.4.0",
        "engine": "active"
    })


@api_bp.route('/detections/<detection_id>')
@login_required
def get_detection(detection_id):
    """Retrieve detection record payload."""
    det = Detection.query.filter_by(detection_id=detection_id).first_or_404()
    if not current_user.is_admin and det.user_id != current_user.id:
        return jsonify({"error": "Unauthorized"}), 403

    return jsonify({
        "detection_id": det.detection_id,
        "type": det.detection_type,
        "filename": det.file_name,
        "similarity_score": det.similarity_score,
        "match_count": det.match_count,
        "status": det.status,
        "created_at": det.created_at.isoformat()
    })


@api_bp.route('/evidence/verify/<evidence_id>')
@login_required
def verify_evidence(evidence_id):
    """Verify evidence integrity via REST."""
    rec = EvidenceRecord.query.filter_by(evidence_id=evidence_id).first_or_404()
    if not current_user.is_admin and rec.user_id != current_user.id:
        return jsonify({"error": "Unauthorized"}), 403

    res = EvidenceService.verify_integrity(rec, user_id=current_user.id)
    return jsonify(res)
