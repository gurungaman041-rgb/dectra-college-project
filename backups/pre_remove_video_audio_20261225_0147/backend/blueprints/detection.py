"""
VARSA Shield AI — Multi-Modal Detection Workspace Blueprint
Handles Text, Image, Video, Audio, Source Code, Website, and Link forensic ingest.
"""
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.services.video_detection import VideoSimilarityEngine
from backend.utils.security import is_allowed_file, validate_file_signature, sanitize_input, decode_text_bytes
from backend.utils.file_handler import FileHandler

detection_bp = Blueprint('detection', __name__, url_prefix='/detection')


@detection_bp.route('/new')
@login_required
def new_detection():
    """Hub page to choose between all supported detection modalities."""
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
                clean_text = sanitize_input(pasted_text)
                extracted_text = clean_text
                saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                    clean_text, filename='manual_input.txt', prefix='txt'
                )

            words = extracted_text.split()
            word_count = len(words)
            char_count = len(extracted_text)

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
            db.session.rollback()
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


@detection_bp.route('/video', methods=['GET', 'POST'])
@login_required
def video_detection():
    """Video detection workspace: upload video files (MP4, AVI, MKV, MOV, WEBM)."""
    if request.method == 'POST':
        uploaded_file = request.files.get('video_file')
        if not uploaded_file or uploaded_file.filename == '':
            flash('Please select a video file to upload.', 'warning')
            return render_template('dashboard/video_detection.html')

        orig_name = uploaded_file.filename
        if not is_allowed_file(orig_name, current_app.config['ALLOWED_VIDEO_EXTENSIONS']):
            flash('Invalid video format. Supported formats: MP4, AVI, MKV, MOV, WEBM.', 'danger')
            return render_template('dashboard/video_detection.html')

        file_bytes = uploaded_file.read()
        if not file_bytes:
            flash('Uploaded video file is empty (0 bytes).', 'danger')
            return render_template('dashboard/video_detection.html')

        max_size = current_app.config.get('MAX_CONTENT_LENGTH', 50 * 1024 * 1024)
        if len(file_bytes) > max_size:
            flash(f'Video file exceeds maximum allowable upload size ({max_size // (1024 * 1024)}MB).', 'danger')
            return render_template('dashboard/video_detection.html')

        if not validate_file_signature(file_bytes, orig_name):
            flash('Video file header validation failed or file is corrupted.', 'danger')
            return render_template('dashboard/video_detection.html')

        try:
            uploaded_file.seek(0)
            saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                uploaded_file, folder_key='UPLOAD_FOLDER', prefix='vid'
            )

            # Validate video integrity and decodability immediately
            meta = VideoSimilarityEngine.extract_metadata(full_path)
            if not meta.get("valid", False) or meta.get("frame_count", 0) <= 0:
                FileHandler.safe_delete(full_path)
                flash(f"Invalid or corrupted video stream: {meta.get('error', 'No decodable frames found')}", 'danger')
                return render_template('dashboard/video_detection.html')

            detection = Detection(
                user_id=current_user.id,
                detection_type='video',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                word_count=meta.get('frame_count', 0),
                char_count=int(meta.get('duration_sec', 0)),
                extracted_text=f"VIDEO ASSET: {orig_name} | Res: {meta.get('resolution')} | Duration: {meta.get('duration_formatted')} | Codec: {meta.get('codec')}",
                mime_type='video/' + Path(orig_name).suffix.lower().replace('.', ''),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='video',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash(f'Video asset "{orig_name}" uploaded and verified ({meta.get("resolution")}, {meta.get("duration_formatted")}). Ready for keyframe analysis.', 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))
        except Exception as e:
            flash(f'Error uploading video: {str(e)}', 'danger')

    return render_template('dashboard/video_detection.html')


@detection_bp.route('/audio', methods=['GET', 'POST'])
@login_required
def audio_detection():
    """Audio detection workspace: upload audio files (WAV, MP3, OGG, FLAC, M4A)."""
    if request.method == 'POST':
        uploaded_file = request.files.get('audio_file')
        if not uploaded_file or uploaded_file.filename == '':
            flash('Please select an audio file to upload.', 'warning')
            return render_template('dashboard/audio_detection.html')

        orig_name = uploaded_file.filename
        if not is_allowed_file(orig_name, current_app.config['ALLOWED_AUDIO_EXTENSIONS']):
            flash('Invalid audio format. Supported formats: WAV, MP3, OGG, FLAC, M4A.', 'danger')
            return render_template('dashboard/audio_detection.html')

        file_bytes = uploaded_file.read()
        if not validate_file_signature(file_bytes, orig_name):
            flash('Audio file header validation failed.', 'danger')
            return render_template('dashboard/audio_detection.html')

        try:
            uploaded_file.seek(0)
            saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                uploaded_file, folder_key='UPLOAD_FOLDER', prefix='aud'
            )

            detection = Detection(
                user_id=current_user.id,
                detection_type='audio',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='audio/' + Path(orig_name).suffix.lower().replace('.', ''),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='audio',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash('Audio asset verified. Ready for acoustic landmark fingerprinting.', 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))
        except Exception as e:
            flash(f'Error uploading audio: {str(e)}', 'danger')

    return render_template('dashboard/audio_detection.html')


@detection_bp.route('/code', methods=['GET', 'POST'])
@login_required
def code_detection():
    """Source code detection workspace: paste code or upload source file."""
    if request.method == 'POST':
        import json
        import textwrap
        from backend.services.code_detection import CodeSimilarityEngine

        raw_pasted_code = request.form.get('pasted_code', '')
        pasted_code = textwrap.dedent(raw_pasted_code).strip('\r\n') if raw_pasted_code.strip() else ''
        uploaded_file = request.files.get('code_file')
        target_source_url = request.form.get('target_source_url', '').strip()
        if 'online_search_submitted' in request.form:
            enable_online_search = 'enable_online_search' in request.form
        else:
            enable_online_search = request.form.get('enable_online_search', 'true').lower() in ('1', 'true', 'on', 'yes')

        if not pasted_code and (not uploaded_file or uploaded_file.filename == ''):
            flash('Please paste source code or upload a code file.', 'warning')
            return render_template('dashboard/code_detection.html')

        try:
            if uploaded_file and uploaded_file.filename != '':
                orig_name = uploaded_file.filename
                if not is_allowed_file(orig_name, current_app.config['ALLOWED_CODE_EXTENSIONS']):
                    flash('Invalid code format. Allowed: PY, JS, TS, JAVA, C, CPP, GO, HTML, CSS, JSON, TXT, etc.', 'danger')
                    return render_template('dashboard/code_detection.html')

                file_bytes = uploaded_file.read()
                if not file_bytes or not file_bytes.strip():
                    flash('Uploaded code file is empty. Please upload a non-empty source code file.', 'warning')
                    return render_template('dashboard/code_detection.html')

                if not validate_file_signature(file_bytes, orig_name):
                    flash('Uploaded file appears to be binary or corrupted and cannot be parsed as source code.', 'danger')
                    return render_template('dashboard/code_detection.html')

                uploaded_file.seek(0)
                saved_name, full_path, file_hash, file_size = FileHandler.save_upload(
                    uploaded_file, folder_key='UPLOAD_FOLDER', prefix='src'
                )
                code_text = decode_text_bytes(file_bytes).replace('\x00', '')
                if not code_text.strip():
                    flash('No readable source code found in uploaded file.', 'warning')
                    return render_template('dashboard/code_detection.html')
                if pasted_code:
                    flash('Both a source file and pasted code were provided. Analyzing the uploaded file; submit pasted code separately to compare both.', 'info')
            else:
                code_text = pasted_code
                detected_lang = CodeSimilarityEngine.detect_language_from_content(code_text)
                ext = CodeSimilarityEngine.get_extension_for_language(detected_lang)
                if ext == 'txt':
                    ext = 'py'
                saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                    code_text, filename=f'source_input.{ext}', prefix='src'
                )

            detection = Detection(
                user_id=current_user.id,
                detection_type='code',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/x-code',
                extracted_text=code_text,
                word_count=len(code_text.split()),
                char_count=len(code_text),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='code',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0,
                settings_json=json.dumps({
                    "enable_online_search": enable_online_search,
                    "target_source_url": target_source_url
                })
            )
            db.session.add(job)
            db.session.commit()

            flash('Source code verified. Ready for structural AST, token normalization, and public repository analysis.', 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error processing source code: {str(e)}', 'danger')

    return render_template('dashboard/code_detection.html')


def _extract_code_input(file_storage, pasted_text: str, label: str, default_filename: str, allowed_exts: set, code_engine):
    """Extract and validate a single source code input (uploaded file or pasted buffer)."""
    import textwrap

    if file_storage and file_storage.filename and file_storage.filename.strip() != '':
        orig_name = file_storage.filename.strip()
        if not is_allowed_file(orig_name, allowed_exts):
            return None, f'{label}: invalid file format "{orig_name}". Allowed: PY, JS, TS, JAVA, C, CPP, GO, HTML, CSS, JSON, TXT, etc.'

        file_bytes = file_storage.read()
        if not file_bytes or not file_bytes.strip():
            return None, f'{label}: uploaded file "{orig_name}" is empty.'

        if not validate_file_signature(file_bytes, orig_name):
            return None, f'{label}: file "{orig_name}" appears to be binary or corrupted and cannot be parsed as source code.'

        decoded = decode_text_bytes(file_bytes).replace('\x00', '')
        if not decoded.strip():
            return None, f'{label}: no readable source code found in "{orig_name}".'

        lang = code_engine.detect_language(orig_name, decoded)
        return {
            "code": decoded,
            "filename": orig_name,
            "source": "file",
            "language": lang,
            "chars": len(decoded),
            "lines": len(decoded.splitlines())
        }, None

    raw_text = pasted_text or ''
    if not raw_text.strip():
        return None, None

    cleaned = textwrap.dedent(raw_text).strip('\r\n')
    lang = code_engine.detect_language_from_content(cleaned)
    ext = code_engine.get_extension_for_language(lang)
    if ext == 'txt' and lang == 'JSON':
        ext = 'json'
    elif ext == 'txt' and lang == 'Source Code':
        ext = 'txt'
    display_name = f"{default_filename}.{ext}"
    return {
        "code": cleaned,
        "filename": display_name,
        "source": "paste",
        "language": lang,
        "chars": len(cleaned),
        "lines": len(cleaned.splitlines())
    }, None


@detection_bp.route('/code/compare', methods=['POST'])
@login_required
def compare_two_codes():
    """
    Direct two-box Source Code comparison API endpoint.
    Compares Original Source Code (file or pasted) against Copyright / Reference Code (file or pasted)
    and returns a structured JSON forensic comparison report.
    """
    from backend.services.code_detection import CodeSimilarityEngine

    logger = current_app.logger
    allowed_exts = current_app.config['ALLOWED_CODE_EXTENSIONS']

    try:
        orig_file = request.files.get('original_file')
        ref_file = request.files.get('reference_file')
        orig_text = request.form.get('original_code', '')
        ref_text = request.form.get('reference_code', '')

        original_payload, orig_err = _extract_code_input(
            orig_file, orig_text, 'Original Source Code', 'original_source_input', allowed_exts, CodeSimilarityEngine
        )
        if orig_err:
            logger.warning("[code_compare] Original validation failed: %s", orig_err)
            return jsonify({"success": False, "error": orig_err}), 400

        reference_payload, ref_err = _extract_code_input(
            ref_file, ref_text, 'Copyright / Reference Code', 'reference_code_input', allowed_exts, CodeSimilarityEngine
        )
        if ref_err:
            logger.warning("[code_compare] Reference validation failed: %s", ref_err)
            return jsonify({"success": False, "error": ref_err}), 400

        orig_received = original_payload is not None
        ref_received = reference_payload is not None
        logger.info(
            "[code_compare] Inputs received | original_received=%s (%s, %d lines, %d chars) | reference_received=%s (%s, %d lines, %d chars)",
            orig_received,
            original_payload["source"] if orig_received else "none",
            original_payload["lines"] if orig_received else 0,
            original_payload["chars"] if orig_received else 0,
            ref_received,
            reference_payload["source"] if ref_received else "none",
            reference_payload["lines"] if ref_received else 0,
            reference_payload["chars"] if ref_received else 0,
        )

        if not orig_received and not ref_received:
            return jsonify({
                "success": False,
                "error": "Please provide both Original Source Code and Copyright / Reference Code (upload files or paste code)."
            }), 400
        if not orig_received:
            return jsonify({
                "success": False,
                "error": "Please provide Original Source Code (upload a file or paste code)."
            }), 400
        if not ref_received:
            return jsonify({
                "success": False,
                "error": "Please provide Copyright / Reference Code (upload a file or paste code)."
            }), 400

        logger.info(
            "[code_compare] Passing both inputs to CodeSimilarityEngine.compare_code | orig_lang=%s | ref_lang=%s",
            original_payload["language"],
            reference_payload["language"],
        )
        comparison = CodeSimilarityEngine.compare_code(
            target_code=original_payload["code"],
            reference_code=reference_payload["code"],
            target_lang=original_payload["language"],
            reference_lang=reference_payload["language"],
            threshold=0.30
        )
        logger.info(
            "[code_compare] Comparison executed | similarity=%s%% | status=%s | matched_sections=%d | matched_functions=%d",
            comparison.get("similarity_score", 0.0),
            comparison.get("detection_status", "Unknown"),
            len(comparison.get("matched_sections") or []),
            len(comparison.get("matched_functions") or []),
        )

        response_payload = {
            "success": True,
            "original": {
                "filename": original_payload["filename"],
                "source": original_payload["source"],
                "language": comparison.get("target_language", original_payload["language"]),
                "lines": comparison.get("target_lines", original_payload["lines"]),
                "chars": original_payload["chars"]
            },
            "reference": {
                "filename": reference_payload["filename"],
                "source": reference_payload["source"],
                "language": comparison.get("reference_language", reference_payload["language"]),
                "lines": comparison.get("reference_lines", reference_payload["lines"]),
                "chars": reference_payload["chars"]
            },
            **comparison
        }
        logger.info("[code_compare] Returning comparison JSON response successfully.")
        return jsonify(response_payload), 200

    except Exception as exc:
        logger.exception("[code_compare] Unexpected error during code comparison: %s", exc)
        return jsonify({
            "success": False,
            "error": f"Comparison failed due to an internal error: {str(exc)}"
        }), 500


@detection_bp.route('/website', methods=['GET', 'POST'])
@login_required
def website_detection():
    """Website content detection workspace: input public website URL."""
    if request.method == 'POST':
        target_url = request.form.get('target_url', '').strip()
        if not target_url:
            flash('Please enter a target website URL.', 'warning')
            return render_template('dashboard/web_detection.html')

        from backend.services.web_detection import WebAndLinkEngine
        res = WebAndLinkEngine.fetch_and_parse_website(target_url)

        if not res.get("success"):
            flash(f"Website analysis error: {res.get('error')}", 'danger')
            return render_template('dashboard/web_detection.html')

        try:
            # Save extracted snapshot text
            saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                res["extracted_text"], filename=f"web_{res['domain']}.txt", prefix='web'
            )

            detection = Detection(
                user_id=current_user.id,
                detection_type='website',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/html',
                extracted_text=res["extracted_text"],
                word_count=res["word_count"],
                char_count=len(res["extracted_text"]),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='website',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash(f"Successfully captured snapshot for {res['title']}. Launching analysis.", 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))
        except Exception as e:
            flash(f"Error persisting website detection: {str(e)}", 'danger')

    return render_template('dashboard/web_detection.html')


@detection_bp.route('/link', methods=['GET', 'POST'])
@login_required
def link_detection():
    """Link analysis workspace: inspect domain hierarchy and relationship graph."""
    if request.method == 'POST':
        target_url = request.form.get('target_url', '').strip()
        if not target_url:
            flash('Please enter a URL to inspect.', 'warning')
            return render_template('dashboard/link_detection.html')

        from backend.services.web_detection import WebAndLinkEngine
        res = WebAndLinkEngine.analyze_link_relationships(target_url)

        if not res.get("success"):
            flash(f"Link analysis error: {res.get('error')}", 'danger')
            return render_template('dashboard/link_detection.html')

        try:
            saved_name, full_path, file_hash, file_size = FileHandler.save_raw_text(
                res["extracted_text"], filename=f"link_{res['domain']}.txt", prefix='link'
            )

            detection = Detection(
                user_id=current_user.id,
                detection_type='link',
                file_name=saved_name,
                file_path=full_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/uri-list',
                extracted_text=res["extracted_text"],
                word_count=res["word_count"],
                char_count=len(res["extracted_text"]),
                status='uploaded'
            )
            db.session.add(detection)
            db.session.commit()

            job = AnalysisJob(
                detection_id=detection.id,
                user_id=current_user.id,
                analysis_type='link',
                status='pending',
                current_stage=0,
                stage_name='Queued',
                progress=0.0
            )
            db.session.add(job)
            db.session.commit()

            flash(f"Link relationships mapped for {res['domain']}. Launching analysis.", 'success')
            return redirect(url_for('analysis.view_analysis', analysis_id=job.analysis_id))
        except Exception as e:
            flash(f"Error processing link: {str(e)}", 'danger')

    return render_template('dashboard/link_detection.html')
