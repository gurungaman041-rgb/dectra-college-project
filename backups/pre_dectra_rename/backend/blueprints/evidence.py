"""
VARSA Shield AI — Evidence Vault Blueprint
Cryptographic custody, SHA-256 integrity verification, access logging, and evidence download.
"""
import os
import json
from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, send_file, request, jsonify
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.evidence import EvidenceRecord, EvidenceAccessLog

evidence_bp = Blueprint('evidence', __name__, url_prefix='/evidence')


@evidence_bp.route('/')
@login_required
def vault():
    """Evidence Vault index listing all cryptographically preserved assets."""
    query = EvidenceRecord.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    records = query.order_by(EvidenceRecord.created_at.desc()).all()
    return render_template('dashboard/evidence_vault.html', records=records)


@evidence_bp.route('/<evidence_id>')
@login_required
def view_evidence(evidence_id):
    """Detailed evidence dossier with digital signature manifest and audit logs."""
    record = EvidenceRecord.query.filter_by(evidence_id=evidence_id).first_or_404()

    if not current_user.is_admin and record.user_id != current_user.id:
        flash('Unauthorized to access this evidence record.', 'danger')
        return redirect(url_for('evidence.vault'))

    # Parse metadata manifest
    manifest = {}
    if record.metadata_json:
        try:
            manifest = json.loads(record.metadata_json)
        except Exception:
            pass

    # Log view action
    from backend.services.evidence_service import EvidenceService
    EvidenceService.log_access(
        record.id, current_user.id, 'viewed',
        details=f"Evidence {evidence_id} viewed by user",
        ip_address=request.remote_addr
    )

    logs = EvidenceAccessLog.query.filter_by(evidence_id=record.id).order_by(
        EvidenceAccessLog.created_at.desc()
    ).all()

    return render_template(
        'dashboard/evidence_detail.html',
        evidence=record,
        manifest=manifest,
        logs=logs
    )


@evidence_bp.route('/<evidence_id>/verify', methods=['POST'])
@login_required
def verify_evidence(evidence_id):
    """Re-compute SHA-256 and confirm zero bit-level tampering."""
    record = EvidenceRecord.query.filter_by(evidence_id=evidence_id).first_or_404()

    if not current_user.is_admin and record.user_id != current_user.id:
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    from backend.services.evidence_service import EvidenceService
    result = EvidenceService.verify_integrity(record, user_id=current_user.id)

    if request.is_json:
        return jsonify(result)

    if result.get("verified"):
        flash(f'Integrity verification PASSED! Cryptographic digest matches {record.original_file_hash[:16]}...', 'success')
    else:
        flash(f'Integrity verification FAILED! {result.get("error")}', 'danger')

    return redirect(url_for('evidence.view_evidence', evidence_id=evidence_id))


@evidence_bp.route('/<evidence_id>/download')
@login_required
def download_evidence(evidence_id):
    """Securely download original preserved evidence file."""
    record = EvidenceRecord.query.filter_by(evidence_id=evidence_id).first_or_404()

    if not current_user.is_admin and record.user_id != current_user.id:
        flash('Unauthorized to download this evidence.', 'danger')
        return redirect(url_for('evidence.vault'))

    file_path = Path(record.original_file_path)
    if not file_path.exists():
        flash('Evidence file missing from vault storage.', 'danger')
        return redirect(url_for('evidence.view_evidence', evidence_id=evidence_id))

    from backend.services.evidence_service import EvidenceService
    EvidenceService.log_access(
        record.id, current_user.id, 'downloaded',
        details="Original evidence file downloaded",
        ip_address=request.remote_addr
    )

    return send_file(
        str(file_path),
        as_attachment=True,
        download_name=record.original_file_name or file_path.name
    )


@evidence_bp.route('/export')
@login_required
def export_evidence_catalog():
    """Export evidence inventory with SHA-256 hashes and verification status."""
    import csv
    import io
    from flask import Response

    query = EvidenceRecord.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    records = query.order_by(EvidenceRecord.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Evidence ID', 'Filename', 'SHA-256 Digest', 'Status',
        'Integrity Verified', 'Last Verified At (UTC)', 'Preserved At (UTC)'
    ])

    for r in records:
        writer.writerow([
            r.evidence_id,
            r.original_file_name,
            r.original_file_hash,
            r.evidence_status,
            'VERIFIED' if r.integrity_verified else 'UNCHECKED',
            r.last_verified_at.strftime('%Y-%m-%d %H:%M:%S') if r.last_verified_at else 'Never',
            r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else ''
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=varsa_evidence_vault_inventory.csv"}
    )


@evidence_bp.route('/audit-all', methods=['POST'])
@login_required
def batch_audit_vault():
    """Run cryptographic SHA-256 verification across all stored evidence items."""
    from backend.services.evidence_service import EvidenceService

    query = EvidenceRecord.query
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)

    records = query.filter(EvidenceRecord.evidence_status != 'deleted').all()
    passed = 0
    failed = 0

    for r in records:
        res = EvidenceService.verify_integrity(r, user_id=current_user.id)
        if res.get("verified"):
            passed += 1
        else:
            failed += 1

    flash(f"Vault Batch Audit Completed: {passed} verified intact, {failed} anomalies detected.", 'info' if failed == 0 else 'warning')
    return redirect(url_for('evidence.vault'))


@evidence_bp.route('/<evidence_id>/delete', methods=['POST'])
@login_required
def delete_evidence(evidence_id):
    """Delete evidence record with audit tracking (requires confirmation)."""
    record = EvidenceRecord.query.filter_by(evidence_id=evidence_id).first_or_404()

    if not current_user.is_admin and record.user_id != current_user.id:
        flash('Unauthorized to delete this evidence record.', 'danger')
        return redirect(url_for('evidence.vault'))

    # Mark as archived/deleted rather than hard corrupting audit trails
    record.evidence_status = 'deleted'
    db.session.commit()

    from backend.services.evidence_service import EvidenceService
    EvidenceService.log_access(
        record.id, current_user.id, 'deleted',
        details=f"Evidence status changed to deleted by user {current_user.email}",
        ip_address=request.remote_addr
    )

    flash('Evidence record status marked as deleted.', 'info')
    return redirect(url_for('evidence.vault'))
