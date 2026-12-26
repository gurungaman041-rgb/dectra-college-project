from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.db_models import User, Asset, MonitoringJob, MonitoringAlert
from app.models.schemas import (
    MonitoringJobCreate, MonitoringJobResponse, MonitoringAlertResponse, MonitoringAlertUpdate
)
from app.services.monitoring_service import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["Monitoring & Protection"])

@router.post("/jobs", response_model=MonitoringJobResponse)
def create_monitoring_job(
    job_in: MonitoringJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset = db.query(Asset).filter(Asset.id == job_in.asset_id, Asset.user_id == current_user.id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found.")

    if not asset.is_registered_work:
        asset.is_registered_work = True

    existing = db.query(MonitoringJob).filter(MonitoringJob.asset_id == asset.id).first()
    if existing:
        return MonitoringJobResponse(
            id=existing.id,
            asset_id=existing.asset_id,
            asset_filename=asset.filename,
            status=existing.status,
            frequency_hours=existing.frequency_hours,
            last_run_at=existing.last_run_at,
            next_run_at=existing.next_run_at,
            alerts_count=len(existing.alerts),
            created_at=existing.created_at
        )

    job = MonitoringJob(
        asset_id=asset.id,
        user_id=current_user.id,
        status="active",
        frequency_hours=job_in.frequency_hours or 24
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Run immediate initial crawl cycle
    MonitoringService.run_monitoring_cycle(db, job.id)
    db.refresh(job)

    return MonitoringJobResponse(
        id=job.id,
        asset_id=job.asset_id,
        asset_filename=asset.filename,
        status=job.status,
        frequency_hours=job.frequency_hours,
        last_run_at=job.last_run_at,
        next_run_at=job.next_run_at,
        alerts_count=len(job.alerts),
        created_at=job.created_at
    )

@router.get("/jobs", response_model=List[MonitoringJobResponse])
def list_monitoring_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    jobs = db.query(MonitoringJob).filter(MonitoringJob.user_id == current_user.id).order_by(MonitoringJob.created_at.desc()).all()
    out = []
    for j in jobs:
        out.append(MonitoringJobResponse(
            id=j.id,
            asset_id=j.asset_id,
            asset_filename=j.asset.filename if j.asset else "Unknown",
            status=j.status,
            frequency_hours=j.frequency_hours,
            last_run_at=j.last_run_at,
            next_run_at=j.next_run_at,
            alerts_count=len(j.alerts),
            created_at=j.created_at
        ))
    return out

@router.post("/jobs/{job_id}/run-now")
def run_job_now(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(MonitoringJob).filter(MonitoringJob.id == job_id, MonitoringJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Monitoring job not found.")

    new_alerts = MonitoringService.run_monitoring_cycle(db, job.id)
    return {
        "message": f"Monitoring cycle completed. Discovered {len(new_alerts)} potential match alerts.",
        "new_alerts_count": len(new_alerts)
    }

@router.get("/alerts", response_model=List[MonitoringAlertResponse])
def list_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Join with jobs owned by current user
    alerts = (
        db.query(MonitoringAlert)
        .join(MonitoringJob, MonitoringAlert.monitoring_job_id == MonitoringJob.id)
        .filter(MonitoringJob.user_id == current_user.id)
        .order_by(MonitoringAlert.detected_at.desc())
        .all()
    )
    out = []
    for a in alerts:
        out.append(MonitoringAlertResponse(
            id=a.id,
            asset_id=a.asset_id,
            asset_filename=a.asset.filename if a.asset else "Unknown",
            source_url=a.source_url,
            source_name=a.source_name,
            similarity_score=a.similarity_score,
            evidence_snippet=a.evidence_snippet,
            status=a.status,
            detected_at=a.detected_at
        ))
    return out

@router.patch("/alerts/{alert_id}", response_model=MonitoringAlertResponse)
def update_alert_status(
    alert_id: str,
    update_in: MonitoringAlertUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    alert = (
        db.query(MonitoringAlert)
        .join(MonitoringJob, MonitoringAlert.monitoring_job_id == MonitoringJob.id)
        .filter(MonitoringAlert.id == alert_id, MonitoringJob.user_id == current_user.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")

    alert.status = update_in.status
    db.commit()
    db.refresh(alert)
    return MonitoringAlertResponse(
        id=alert.id,
        asset_id=alert.asset_id,
        asset_filename=alert.asset.filename if alert.asset else "Unknown",
        source_url=alert.source_url,
        source_name=alert.source_name,
        similarity_score=alert.similarity_score,
        evidence_snippet=alert.evidence_snippet,
        status=alert.status,
        detected_at=alert.detected_at
    )
