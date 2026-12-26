"""
VARSA Shield AI — Notification Service
In-app event notifications for analysis completions, match alerts, reports, and security events.
"""
from typing import List, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.notification import Notification


class NotificationService:
    @staticmethod
    def create_notification(
        user_id: int,
        notification_type: str,
        title: str,
        message: str,
        link: Optional[str] = None
    ) -> Notification:
        """Create and store a persistent notification for a user."""
        notif = Notification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            link=link,
            is_read=False
        )
        db.session.add(notif)
        db.session.commit()
        return notif

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """Get count of unread notifications for navigation badge."""
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()

    @staticmethod
    def get_user_notifications(user_id: int, limit: int = 50) -> List[Notification]:
        """Fetch chronological notifications for user."""
        return Notification.query.filter_by(user_id=user_id).order_by(
            Notification.created_at.desc()
        ).limit(limit).all()

    @staticmethod
    def mark_as_read(notification_id: int, user_id: int) -> bool:
        """Mark single notification as read."""
        notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
        if notif:
            notif.is_read = True
            db.session.commit()
            return True
        return False

    @staticmethod
    def mark_all_as_read(user_id: int) -> int:
        """Mark all notifications for user as read."""
        updated = Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
        db.session.commit()
        return updated
