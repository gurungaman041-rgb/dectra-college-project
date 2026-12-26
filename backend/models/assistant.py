"""
DECTRA AI — Assistant Models
Stores non-sensitive assistant configuration, user conversations, and messages.
API keys are NEVER stored in the database (environment variables only).
"""
import secrets
from datetime import datetime
from backend.extensions import db


class AssistantConfig(db.Model):
    __tablename__ = 'assistant_config'

    id = db.Column(db.Integer, primary_key=True)
    provider = db.Column(db.String(20), nullable=False, default='gemini')  # 'gemini' or 'openai'
    model = db.Column(db.String(100), nullable=False, default='gemini-3.5-flash-lite')
    temperature = db.Column(db.Float, nullable=False, default=0.3)
    max_tokens = db.Column(db.Integer, nullable=False, default=700)
    persistence_enabled = db.Column(db.Boolean, nullable=False, default=True)
    retention_days = db.Column(db.Integer, nullable=False, default=30)
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_safe_dict(self):
        return {
            "provider": self.provider,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "persistence_enabled": bool(self.persistence_enabled),
            "retention_days": self.retention_days,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class AssistantConversation(db.Model):
    __tablename__ = 'assistant_conversations'

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.String(24),
        unique=True,
        nullable=False,
        default=lambda: f"CONV-{secrets.token_hex(4).upper()}",
        index=True,
    )
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False, default='New Conversation')
    page_endpoint = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, index=True)

    messages = db.relationship(
        'AssistantMessage',
        backref='conversation',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='AssistantMessage.created_at.asc()',
    )


class AssistantMessage(db.Model):
    __tablename__ = 'assistant_messages'

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey('assistant_conversations.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    role = db.Column(db.String(16), nullable=False)  # 'user' or 'assistant'
    content = db.Column(db.Text, nullable=False)
    provider = db.Column(db.String(20))
    model = db.Column(db.String(100))
    page_endpoint = db.Column(db.String(120))
    context_summary = db.Column(db.String(255))
    status = db.Column(db.String(20), default='ok')  # 'ok' or 'error'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "provider": self.provider,
            "model": self.model,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
