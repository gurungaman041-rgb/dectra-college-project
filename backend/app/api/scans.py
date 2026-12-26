from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, status
from sqlalchemy.orm import Session
from app.core.database import get_db, SessionLocal
from app.api.auth import get_current_user
from app.models.db_models import User, Asset, ScanJob, Match, ReviewDecision
from app.models.schemas import (
    ScanRequest, ScanResponse, MatchResponse, MatchEvidenceSegmentResponse, 
    EvidencePackageResponse, ReviewDecisionCreate, ReviewDecisionResponse
)
from app.services.scan_service import ScanService

router = APIRouter(prefix="/scans", tags=["Scans"])

def run_background_scan(scan_id: str, host_base_url: str):
    """Background worker function executed off the main HTTP thread."""
    db = SessionLocal()
    try:
        ScanService.execute_scan(db, scan_id, host_base_url=host_base_url)
    finally:
        db.close()

def format_scan_response(scan: ScanJob, request: Request) -> dict:
    base_url = str(request.base_url).rstrip("/")
    matches_out = []
    for m in scan.matches:
        segments_out = []
        for s in m.evidence_segments:
            segments_out.append(MatchEvidenceSegmentResponse(
                id=s.id,
                target_segment_index=s.target_segment_index,
                reference_segment_index=s.reference_segment_index,
                target_excerpt=s.target_excerpt,
                reference_excerpt=s.reference_excerpt,
                similarity_score=s.similarity_score,
                method=s.method
            ))
        matches_out.append(MatchResponse(
            id=m.id,
            reference_asset_id=m.reference_asset_id,
            reference_asset_filename=m.reference_asset.filename if m.reference_asset else "External Source",
            external_source_url=m.external_source_url,
            external_source_name=m.external_source_name,
            similarity_score=m.similarity_score,
            detection_method=m.detection_method,
            risk_level=m.risk_level,
            evidence_segments=segments_out
        ))

    evidence_pkg_out = None
    if scan.evidence_package:
        pkg = scan.evidence_package
        evidence_pkg_out = EvidencePackageResponse(
            id=pkg.id,
            scan_id=pkg.scan_id,
            manifest_sha256=pkg.manifest_sha256,
            digital_signature=pkg.digital_signature,
            verification_code=pkg.verification_code,
            created_at=pkg.created_at,
            download_bundle_url=f"{base_url}/api/v1/evidence/{pkg.id}/download-bundle",
            download_report_url=f"{base_url}/api/v1/evidence/{pkg.id}/download-report"
        )

    reviews_out = []
    for r in scan.review_decisions:
        reviews_out.append(ReviewDecisionResponse(
            id=r.id,
            scan_id=r.scan_id,
            verdict=r.verdict,
            reviewer_notes=r.reviewer_notes,
            decided_at=r.decided_at,
            reviewer_name=r.reviewer.full_name if r.reviewer else "Auditor"
        ))

    return ScanResponse(
        id=scan.id,
        target_asset_id=scan.target_asset_id,
        target_filename=scan.target_asset.filename if scan.target_asset else None,
        scan_mode=scan.scan_mode,
        status=scan.status,
        overall_similarity_score=scan.overall_similarity_score,
        risk_level=scan.risk_level,
        review_status=scan.review_status,
        error_message=scan.error_message,
        created_at=scan.created_at,
        completed_at=scan.completed_at,
        matches=matches_out,
        evidence_package=evidence_pkg_out,
        review_decisions=reviews_out
    )

@router.post("/execute", response_model=ScanResponse, status_code=status.HTTP_202_ACCEPTED)
def execute_scan(
    scan_req: ScanRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset = db.query(Asset).filter(Asset.id == scan_req.asset_id, Asset.user_id == current_user.id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Target asset not found.")

    # Create asynchronous scan job record
    scan_job = ScanJob(
        user_id=current_user.id,
        target_asset_id=asset.id,
        scan_mode=scan_req.scan_mode or "inbound_detection",
        status="queued",
        review_status="unreviewed"
    )
    db.add(scan_job)
    db.commit()
    db.refresh(scan_job)

    # Dispatch to background task runner (non-blocking!)
    base_url = str(request.base_url).rstrip("/")
    background_tasks.add_task(run_background_scan, scan_job.id, base_url)

    return format_scan_response(scan_job, request)

@router.get("/pending-reviews", response_model=List[ScanResponse])
def list_pending_reviews(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scans = (
        db.query(ScanJob)
        .filter(
            ScanJob.user_id == current_user.id,
            ScanJob.status == "completed",
            ScanJob.overall_similarity_score > 30.0,
            ScanJob.review_status != "adjudicated"
        )
        .order_by(ScanJob.overall_similarity_score.desc())
        .all()
    )
    return [format_scan_response(s, request) for s in scans]

@router.post("/{scan_id}/review", response_model=ScanResponse)
def submit_review_decision(
    scan_id: str,
    decision_in: ReviewDecisionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scan = db.query(ScanJob).filter(ScanJob.id == scan_id, ScanJob.user_id == current_user.id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan job not found.")

    decision = ReviewDecision(
        scan_id=scan.id,
        reviewer_id=current_user.id,
        verdict=decision_in.verdict,
        reviewer_notes=decision_in.reviewer_notes
    )
    db.add(decision)
    scan.review_status = "adjudicated"
    db.commit()
    db.refresh(scan)

    return format_scan_response(scan, request)

@router.get("", response_model=List[ScanResponse])
def list_scans(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scans = db.query(ScanJob).filter(ScanJob.user_id == current_user.id).order_by(ScanJob.created_at.desc()).all()
    return [format_scan_response(s, request) for s in scans]

@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scan = db.query(ScanJob).filter(ScanJob.id == scan_id, ScanJob.user_id == current_user.id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan job not found.")
    return format_scan_response(scan, request)

@router.get("", response_model=List[ScanResponse])
def list_scans(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scans = db.query(ScanJob).filter(ScanJob.user_id == current_user.id).order_by(ScanJob.created_at.desc()).all()
    return [format_scan_response(s, request) for s in scans]

@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    scan = db.query(ScanJob).filter(ScanJob.id == scan_id, ScanJob.user_id == current_user.id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan job not found.")
    return format_scan_response(scan, request)
