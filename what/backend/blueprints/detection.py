"""
VARSA Shield AI — Detection Workspace Blueprint
Text & Image ingest workspace, document parsing, extraction preview, and analysis trigger.
"""
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.utils.security import is_allowed_file, validate_file_signature, sanitize_input
from backend.utils.file_handler import FileHandler

detection_bp = Blueprint('detection', __name__, url_prefix='/detection')


@detection_bp.route('/new')
@login_required
def new_detection():
    """Hub page to choose between Text and Image detection."""
    return render_template('dashboard/detection_new.html')


@detection_bp.route('/text', methods=['GET', 'POST'])
@login_required
def text_detection():
    """Text detection workspace: paste text or upload document (TXT, PDF, DOCX)."""
    if request.method == 'POST':
        pasted_text = request.form.get('pasted_text', '').strip()
        uploaded_file = request.files.get('document_file')

        if not pasted_text and (not uploaded_file or uploaded_file.filename == ''):
            flash('Please enter text or upload a document file to analyze.', 'warning')
            return render_template('dashboard/text_detection.html')

        saved_name = ""
        full_path = ""
        file_hash = ""
        file_size = 0
        extracted_text = ""

        try:
            if uploaded_file and uploaded_file.filename != '':
                orig_name = uploaded_file.filename
                if not is_allowed_file(orig_name, current_app.config['ALLOWED_TEXT_EXTENSIONS']):
                    flash('Invalid file extension. Allowed formats: TXT, PDF, DOCX.', 'danger')
                    return render_template('dashboard/text_detection.html')

                file_bytes = uploaded_file.read()
                if not validate_file_signature(file_bytes, orig_name):
                    flash('File integrity or signature check failed. Rejected for security.', 'danger')
                    return render_template('dashboard/text_detection.html')

                uploaded_file.seek(0)
                saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                    uploaded_file, folder_key='UPLOAD_FOLDER', prefix='doc'
                )

                from backend.services.parser_service import DocumentParser
                parsed = DocumentParser.extract_content(file_bytes, orig_name)
                extracted_text = parsed.get("extracted_text", "")
            else:
                # User submitted raw pasted text
                clean_text = sanitize_input(pasted_text)
                extracted_text = clean_text
                saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                    clean_text, filename='manual_input.txt', prefix='txt'
                )

            words = extracted_text.split()
            word_count = len(words)
            char_count = len(extracted_text)

            # Create Detection Record
            detection = Detection(
                user_id=current_user.id,
                detection_type='text',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/plain',
                extracted_text=extracted_text,
                word_count=word_count,
                char_count=char_count,
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            # Create Analysis Job
            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='text',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash('Text successfully processed. Launching analysis workspace.', 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))

        except Exception as e:
            flash(f'Error processing text content: {str(e)}', 'danger')

    return render_template('dashboard/text_detection.html')


@detection_bp.route('/image', methods=['GET', 'POST'])
@login_required
def image_detection():
    """Image detection workspace: upload visual assets (PNG, JPG, BMP, WEBP)."""
    if request.method == 'POST':
        uploaded_file = request.files.get('image_file')

        if not uploaded_file or uploaded_file.filename == '':
            flash('Please select an image file to upload.', 'warning')
            return render_template('dashboard/image_detection.html')

        orig_name = uploaded_file.filename
        if not is_allowed_file(orig_name, current_app.config['ALLOWED_IMAGE_EXTENSIONS']):
            flash('Invalid image format. Supported formats: PNG, JPG, JPEG, BMP, WEBP.', 'danger')
            return render_template('dashboard/image_detection.html')

        file_bytes = uploaded_file.read()
        if not validate_file_signature(file_bytes, orig_name):
            flash('Image file header validation failed.', 'danger')
            return render_template('dashboard/image_detection.html')

        try:
            uploaded_file.seek(0)
            saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                uploaded_file, folder_key='UPLOAD_FOLDER', prefix='img'
            )

            # Create Detection Record
            detection = Detection(
                user_id=current_user.id,
                detection_type='image',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='image/' + Path(orig_name).suffix.lower().replace('.', ''),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            # Create Analysis Job
            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='image',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash('Image asset verified. Ready for perceptual similarity analysis.', 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))

        except Exception as e:
            flash(f'Error uploading image: {str(e)}', 'danger')

    return render_template('dashboard/image_detection.html')
