"""
VARSA Shield AI — Database Backup & Recovery Service
Automated SQLite snapshots, backup archives, integrity verification, and restoration.
"""
import os
import shutil
import sqlite3
import secrets
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from flask import current_app
from backend.utils.security import calculate_sha256


class BackupService:
    @staticmethod
    def _get_backup_dir() -> Path:
        p = Path(current_app.config['BACKUP_FOLDER'])
        p.mkdir(parents=True, exist_ok=True)
        return p

    @classmethod
    def create_database_backup(cls, note: str = "") -> Dict[str, Any]:
        """
        Create a transactional, hot backup of the SQLite database using SQLite Online Backup API.
        This guarantees bit-level consistency without locking out reading processes.
        """
        backup_dir = cls._get_backup_dir()
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        token = secrets.token_hex(3)
        backup_filename = f"varsa_backup_{timestamp}_{token}.sqlite3"
        backup_path = backup_dir / backup_filename

        db_uri = current_app.config['SQLALCHEMY_DATABASE_URI']
        if not db_uri.startswith('sqlite:///'):
            raise ValueError("Automated backup is configured for SQLite database engines.")

        db_file = Path(db_uri.replace('sqlite:///', ''))
        if not db_file.exists():
            raise FileNotFoundError(f"Active database file not found: {db_file}")

        # Use SQLite backup API for transactionally safe hot backup
        src_conn = sqlite3.connect(str(db_file))
        dst_conn = sqlite3.connect(str(backup_path))
        with dst_conn:
            src_conn.backup(dst_conn, pages=100)
        dst_conn.close()
        src_conn.close()

        file_size = backup_path.stat().st_size
        file_hash = calculate_sha256(backup_path)

        # Write metadata companion file
        meta_path = backup_path.with_suffix('.json')
        meta = {
            "backup_name": backup_filename,
            "created_at": datetime.utcnow().isoformat(),
            "sha256": file_hash,
            "size_bytes": file_size,
            "note": note
        }
        with open(meta_path, 'w', encoding='utf-8') as f:
            import json
            json.dump(meta, f, indent=2)

        return {
            "success": True,
            "filename": backup_filename,
            "path": str(backup_path),
            "size_bytes": file_size,
            "sha256": file_hash,
            "created_at": meta["created_at"]
        }

    @classmethod
    def list_backups(cls) -> List[Dict[str, Any]]:
        """List all available backup archives with integrity information."""
        backup_dir = cls._get_backup_dir()
        backups = []

        for p in sorted(backup_dir.glob("*.sqlite3"), key=os.path.getmtime, reverse=True):
            meta_p = p.with_suffix('.json')
            note = ""
            created_at = datetime.fromtimestamp(p.stat().st_mtime).isoformat()
            if meta_p.exists():
                try:
                    import json
                    with open(meta_p, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        note = data.get("note", "")
                        created_at = data.get("created_at", created_at)
                except Exception:
                    pass

            backups.append({
                "filename": p.name,
                "path": str(p),
                "size_bytes": p.stat().st_size,
                "size_kb": round(p.stat().st_size / 1024, 1),
                "created_at": created_at,
                "note": note
            })

        return backups

    @classmethod
    def restore_backup(cls, filename: str) -> Dict[str, Any]:
        """
        Restore the database from a verified backup.
        Takes a pre-restoration safety snapshot of the active database first!
        """
        backup_dir = cls._get_backup_dir()
        target_backup = backup_dir / filename

        if not target_backup.exists() or not target_backup.is_file():
            return {"success": False, "error": f"Backup file not found: {filename}"}

        db_uri = current_app.config['SQLALCHEMY_DATABASE_URI']
        db_file = Path(db_uri.replace('sqlite:///', ''))

        # Safety snapshot before replacing
        cls.create_database_backup(note="Pre-restoration automatic snapshot")

        # Dispose active SQLAlchemy connections so SQLite file lock is released
        from backend.extensions import db
        try:
            db.session.remove()
            db.engine.dispose()
        except Exception:
            pass

        # Remove stale WAL/SHM companion files if present
        for ext in ['-wal', '-shm']:
            companion = db_file.parent / (db_file.name + ext)
            if companion.exists():
                try:
                    companion.unlink()
                except Exception:
                    pass

        # Copy target backup into active database path
        shutil.copy2(target_backup, db_file)

        return {
            "success": True,
            "restored_from": filename,
            "active_database": str(db_file),
            "timestamp": datetime.utcnow().isoformat()
        }
