from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.db_models import User, Asset, ScanJob, MonitoringJob, EvidencePackage
from app.models.schemas import StatsResponse

router = APIRouter(prefix="/stats", tags=["Statistics"])

@router.get("", response_model=StatsResponse)
def get_user_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total_assets = db.query(Asset).filter(Asset.user_id == current_user.id).count()
    protected_assets = db.query(Asset).filter(Asset.user_id == current_user.id, Asset.is_registered_work == True).count()
    scans_completed = db.query(ScanJob).filter(ScanJob.user_id == current_user.id, ScanJob.status == "completed").count()
    high_risk_matches = db.query(ScanJob).filter(ScanJob.user_id == current_user.id, ScanJob.risk_level == "high").count()
    active_monitoring = db.query(MonitoringJob).filter(MonitoringJob.user_id == current_user.id, MonitoringJob.status == "active").count()
    
    evidence_packages = (
        db.query(EvidencePackage)
        .join(ScanJob, EvidencePackage.scan_id == ScanJob.id)
        .filter(ScanJob.user_id == current_user.id)
        .count()
    )

    return StatsResponse(
        total_assets=total_assets,
        protected_assets=protected_assets,
        scans_completed=scans_completed,
        high_risk_matches=high_risk_matches,
        active_monitoring_jobs=active_monitoring,
        evidence_packages_issued=evidence_packages
    )
