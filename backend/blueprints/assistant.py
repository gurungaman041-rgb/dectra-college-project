"""
DECTRA AI — Flask Blueprint
Authenticated REST API for conversational assistant, conversation management,
and admin-only provider configuration (API keys remain strictly in env vars).
"""
from flask import Blueprint, flash, jsonify, redirect, request, url_for
from flask_login import current_user, login_required

from backend.extensions import db, limiter
from backend.models.assistant import AssistantMessage
from backend.services.assistant_context import validate_and_sanitize_message
from backend.services.assistant_providers import AIProviderError
from backend.services.assistant_service import AssistantService

assistant_bp = Blueprint('assistant', __name__, url_prefix='/assistant')


@assistant_bp.route('/api/status', methods=['GET'])
@login_required
def api_status():
    """Return non-sensitive AI provider status, model, and page-aware starter questions."""
    page_endpoint = request.args.get('page_endpoint', '').strip()
    page_path = request.args.get('page_path', '').strip()
    try:
        status = AssistantService.get_status(page_endpoint=page_endpoint, page_path=page_path)
        return jsonify({"success": True, **status}), 200
    except Exception:
        return jsonify({"success": False, "error": "Unable to retrieve DECTRA AI status."}), 500


@assistant_bp.route('/api/conversations', methods=['GET'])
@login_required
def list_conversations():
    """List authenticated user's saved conversations."""
    try:
        AssistantService.enforce_retention_policy()
        convs = AssistantService.list_conversations(current_user.id)
        return jsonify({"success": True, "conversations": convs}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Unable to load conversation list."}), 500


@assistant_bp.route('/api/conversations', methods=['POST'])
@login_required
def create_conversation():
    """Create a new conversation owned by current user."""
    data = request.get_json(silent=True) or {}
    page_endpoint = (data.get('page_endpoint') or '').strip()[:120]
    try:
        conv = AssistantService.create_conversation(current_user.id, page_endpoint=page_endpoint)
        return jsonify({
            "success": True,
            "conversation": {
                "conversation_id": conv.conversation_id,
                "title": conv.title,
                "messages": [],
            }
        }), 201
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Unable to create conversation."}), 500


@assistant_bp.route('/api/conversations/<conversation_id>', methods=['GET'])
@login_required
def get_conversation(conversation_id):
    """Fetch messages for an authorized conversation."""
    conv = AssistantService.get_owned_conversation(current_user, conversation_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found or access denied."}), 404
    msgs = [m.to_dict() for m in conv.messages.all()]
    return jsonify({
        "success": True,
        "conversation_id": conv.conversation_id,
        "title": conv.title,
        "messages": msgs,
    }), 200


@assistant_bp.route('/api/conversations/<conversation_id>/clear', methods=['POST', 'DELETE'])
@login_required
def clear_conversation(conversation_id):
    """Clear all messages inside an authorized conversation."""
    conv = AssistantService.get_owned_conversation(current_user, conversation_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found or access denied."}), 404
    try:
        AssistantMessage.query.filter_by(conversation_id=conv.id).delete()
        conv.title = "New Conversation"
        db.session.commit()
        return jsonify({"success": True, "message": "Conversation cleared."}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to clear conversation."}), 500


@assistant_bp.route('/api/conversations/<conversation_id>', methods=['DELETE'])
@login_required
def delete_conversation(conversation_id):
    """Delete an authorized conversation."""
    conv = AssistantService.get_owned_conversation(current_user, conversation_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found or access denied."}), 404
    try:
        db.session.delete(conv)
        db.session.commit()
        return jsonify({"success": True, "message": "Conversation deleted."}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to delete conversation."}), 500


@assistant_bp.route('/api/chat', methods=['POST'])
@login_required
@limiter.limit("20 per minute")
def chat():
    """Send a message to DECTRA AI and return a real provider response or honest error."""
    data = request.get_json(silent=True) or {}
    cleaned_msg, err = validate_and_sanitize_message(data.get('message', ''))
    if err:
        return jsonify({"success": False, "code": "invalid_input", "error": err}), 400

    conversation_id = (data.get('conversation_id') or '').strip() or None
    page_endpoint = (data.get('page_endpoint') or '').strip()[:120]
    page_path = (data.get('page_path') or '').strip()[:255]
    client_history = data.get('history') if isinstance(data.get('history'), list) else None

    if conversation_id and not AssistantService.get_owned_conversation(current_user, conversation_id):
        return jsonify({"success": False, "code": "forbidden", "error": "Conversation not found or access denied."}), 403

    try:
        result = AssistantService.handle_chat(
            user=current_user,
            message_text=cleaned_msg,
            conversation_id=conversation_id,
            page_endpoint=page_endpoint,
            page_path=page_path,
            client_history=client_history,
        )
        return jsonify(result), 200
    except AIProviderError as api_err:
        return jsonify({
            "success": False,
            "code": api_err.code,
            "error": api_err.message,
        }), api_err.status_code
    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "code": "internal_error",
            "error": "An internal server error occurred while processing your DECTRA AI request.",
        }), 500


@assistant_bp.route('/admin/config', methods=['POST'])
@login_required
def admin_update_config():
    """Admin-only configuration update (provider, model, temperature, persistence, retention)."""
    if not current_user.is_admin:
        flash('Administrator privileges required to configure DECTRA AI.', 'danger')
        return redirect(url_for('dashboard.home'))

    provider = request.form.get('provider', 'gemini')
    model = request.form.get('model', '')
    temperature = request.form.get('temperature', 0.3)
    max_tokens = request.form.get('max_tokens', 700)
    persistence_enabled = 'persistence_enabled' in request.form
    retention_days = request.form.get('retention_days', 30)

    cfg, err = AssistantService.update_config(
        admin_user_id=current_user.id,
        provider=provider,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        persistence_enabled=persistence_enabled,
        retention_days=retention_days,
    )
    if err:
        flash(f'DECTRA AI config error: {err}', 'danger')
    else:
        flash(f'DECTRA AI updated: provider={cfg.provider.upper()}, model={cfg.model}, retention={cfg.retention_days} days.', 'success')
    return redirect(url_for('admin.dashboard'))
