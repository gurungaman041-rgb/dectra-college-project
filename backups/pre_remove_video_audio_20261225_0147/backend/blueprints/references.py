"""
VARSA Shield AI — Reference Content Management Blueprint
Authorized reference corpus curation, source attribution, perceptual indexing, and licensing tracking.
"""
import secrets
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.reference import ReferenceContent
from backend.utils.file_handler import FileHandler
from backend.utils.security import is_allowed_file, validate_file_signature, decode_text_bytes

references_bp = Blueprint('references', __name__, url_prefix='/references')


@references_bp.route('/')
@login_required
def index():
    """List all indexed reference assets with provenance and licensing metadata."""
    references = ReferenceContent.query.order_by(ReferenceContent.uploaded_at.desc()).all()
    return render_template('dashboard/references.html', references=references)


@references_bp.route('/add', methods=['POST'])
@login_required
def add_reference():
    """Upload and index new authorized reference material."""
    content_type = request.form.get('content_type', 'text')
    source_url = request.form.get('source_url', '').strip() or "Verified Reference Repository"
    creator_info = request.form.get('creator_info', '').strip() or "Unknown / Unspecified"
    license_info = request.form.get('license_info', '').strip() or "All Rights Reserved"
    description = request.form.get('description', '').strip()
    raw_text = request.form.get('raw_text', '').strip()

    uploaded_file = request.files.get('reference_file')

    if not raw_text and (not uploaded_file or uploaded_file.filename == ''):
        flash('Please upload a reference file or input text.', 'warning')
        return redirect(url_for('references.index'))

    ref_id = f"REF-{secrets.token_hex(4).upper()}"
    saved_name = ""
    full_path = ""
    file_hash = ""
    file_size = 0
    extracted_text = ""
    phash = None
    dhash = None

    try:
        if uploaded_file and uploaded_file.filename != '':
            orig_name = uploaded_file.filename
            file_bytes = uploaded_file.read()

            if not validate_file_signature(file_bytes, orig_name):
                flash('File validation failed: corrupt or unrecognized signature.', 'danger')
                return redirect(url_for('references.index'))

            uploaded_file.seek(0)
            saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                uploaded_file, folder_key='REFERENCE_FOLDER', prefix='ref'
            )

            # Extract or fingerprint based on modality
            if content_type == 'text':
                from backend.services.parser_service import DocumentParser
                parsed = DocumentParser.extract_content(file_bytes, orig_name)
                extracted_text = parsed.get("extracted_text", "")
            elif content_type == 'image':
                from backend.services.image_detection import ImageSimilarityEngine
                fps = ImageSimilarityEngine.generate_fingerprints_from_bytes(file_bytes)
                phash = fps["phash"]
                dhash = fps["dhash"]
            elif content_type == 'video':
                from backend.services.video_detection import VideoSimilarityEngine
                kfs = VideoSimilarityEngine.extract_keyframes_and_hashes(full_path, max_frames=8)
                extracted_text = f"VIDEO REFERENCE: {orig_name} | Keyframes Indexed: {len(kfs)}"
                if kfs:
                    phash = kfs[0]["phash"]
                    dhash = kfs[0]["dhash"]
            elif content_type == 'audio':
                from backend.services.audio_detection import AudioSimilarityEngine
                afp = AudioSimilarityEngine.generate_acoustic_fingerprint(full_path)
                extracted_text = f"AUDIO REFERENCE: {orig_name} | Landmarks: {afp['landmarks_count']} | Duration: {afp['duration_sec']}s"
            elif content_type == 'code':
                extracted_text = decode_text_bytes(file_bytes).replace('\x00', '')
            else:
                extracted_text = decode_text_bytes(file_bytes)

        elif raw_text:
            content_type = request.form.get('content_type', 'text')
            ext = 'py' if content_type == 'code' else 'txt'
            saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                raw_text, filename=f"{ref_id}.{ext}", prefix=f'ref_{content_type}'
            )
            extracted_text = raw_text

        mime_type = 'text/x-code' if content_type == 'code' else ('text/plain' if content_type in ('text', 'website', 'link') else 'application/octet-stream')
        ref_entry = ReferenceContent(
            reference_id=ref_id,
            content_type=content_type,
            file_name=saved_name,
            file_path=full_path,
            file_hash=file_hash,
            file_size=file_size,
            mime_type=mime_type,
            content_text=extracted_text,
            image_hash_phash=phash,
            image_hash_dhash=dhash,
            source_url=source_url,
            creator_info=creator_info,
            license_info=license_info,
            description=description,
            indexing_status='indexed',
            uploaded_by=current_user.id
        )
        db.session.add(ref_entry)
        db.session.commit()

        flash(f'Reference asset {ref_id} successfully indexed into verification catalog.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Failed to index reference: {str(e)}', 'danger')

    return redirect(url_for('references.index'))


@references_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete_reference(id):
    """Remove reference record with confirmation."""
    if not current_user.is_admin:
        flash('Only administrators can remove reference content from the corpus.', 'danger')
        return redirect(url_for('references.index'))

    ref = ReferenceContent.query.get_or_404(id)
    FileHandler.safe_delete(ref.file_path)
    db.session.delete(ref)
    db.session.commit()

    flash(f'Reference asset {ref.reference_id} removed from index.', 'info')
    return redirect(url_for('references.index'))
