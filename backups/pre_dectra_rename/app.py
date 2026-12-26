"""
VARSA Shield AI — Application Factory & Entry Point
Intelligent Copyright Protection & Digital Evidence Analysis System
"""
import os
from pathlib import Path
from flask import Flask, render_template
from config import config_map
from backend.extensions import db, login_manager, csrf, limiter

# Import blueprints
from backend.blueprints.auth import auth_bp
from backend.blueprints.landing import landing_bp
from backend.blueprints.dashboard import dashboard_bp
from backend.blueprints.detection import detection_bp
from backend.blueprints.analysis import analysis_bp
from backend.blueprints.results import results_bp
from backend.blueprints.evidence import evidence_bp
from backend.blueprints.history import history_bp
from backend.blueprints.reports import reports_bp
from backend.blueprints.review import review_bp
from backend.blueprints.references import references_bp
from backend.blueprints.notifications import notifications_bp
from backend.blueprints.profile import profile_bp
from backend.blueprints.admin import admin_bp
from backend.blueprints.api import api_bp
from backend.blueprints.malware import malware_bp
from backend.blueprints.assistant import assistant_bp

from backend.services.notification_service import NotificationService

# Bridge package path for backend/app modules to prevent namespace collision
__path__ = [str(Path(__file__).resolve().parent / "backend" / "app")]

from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        try:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()
        except Exception:
            pass


def create_app(config_name=None):
    """Factory function to instantiate VARSA Shield AI."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    base_dir = Path(__file__).resolve().parent

    app = Flask(
        __name__,
        template_folder=str(base_dir / 'frontend' / 'templates'),
        static_folder=str(base_dir / 'frontend' / 'static')
    )

    # Load configuration
    cfg = config_map.get(config_name, config_map['default'])
    app.config.from_object(cfg)

    # Ensure required storage directories exist
    for folder_key in ['UPLOAD_FOLDER', 'REFERENCE_FOLDER', 'EVIDENCE_FOLDER', 'REPORT_FOLDER', 'BACKUP_FOLDER', 'MALWARE_QUARANTINE_FOLDER', 'MALWARE_REPORT_FOLDER']:
        folder_path = Path(app.config[folder_key])
        folder_path.mkdir(parents=True, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Exclude REST API and live status endpoints from CSRF for AJAX ease
    csrf.exempt(api_bp)
    csrf.exempt(analysis_bp)

    # Register blueprints
    app.register_blueprint(landing_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(detection_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(results_bp)
    app.register_blueprint(evidence_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(references_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(malware_bp)
    app.register_blueprint(assistant_bp)

    # Global template context processor
    @app.context_processor
    def inject_global_vars():
        from flask_login import current_user
        unread_count = 0
        if current_user.is_authenticated:
            try:
                unread_count = NotificationService.get_unread_count(current_user.id)
            except Exception:
                pass
        return {
            "current_year": 2026,
            "app_name": "VARSA Shield AI",
            "app_version": "2.4.0",
            "unread_notifications_count": unread_count
        }

    # Custom HTTP error pages
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('components/error_404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('components/error_500.html'), 500

    # Initialize database & seed data on startup (only if first run)
    with app.app_context():
        db.create_all()
        if not app.config.get('TESTING'):
            try:
                from backend.models.user import User
                if User.query.first() is None:
                    from backend.utils.seed_data import seed_database
                    seed_database()
            except Exception as e:
                app.logger.warning(f"Database seed notice: {e}")
            try:
                from backend.services.malware_service import HashAnalysisEngine
                HashAnalysisEngine.ensure_default_hashes()
            except Exception as e:
                app.logger.warning(f"Malware hash DB seed notice: {e}")
            try:
                from backend.services.assistant_service import AssistantService
                AssistantService.get_or_create_config()
            except Exception as e:
                app.logger.warning(f"DECTRA AI config seed notice: {e}")

    return app


if __name__ == '__main__':
    app = create_app('development')
    print("=" * 65)
    print("  VARSA SHIELD AI — Intelligent Copyright Protection System")
    print("  Server running at: http://127.0.0.1:5000")
    print("  Administrator:    admin@varsashield.ai / Admin@123456")
    print("  Demo Enterprise:  demo@varsashield.ai  / Demo@123456")
    print("=" * 65)
    app.run(host='127.0.0.1', port=5000, debug=True)
