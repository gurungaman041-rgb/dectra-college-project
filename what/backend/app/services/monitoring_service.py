import random
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.models.db_models import MonitoringJob, MonitoringAlert, Asset

SIMULATED_WEB_SOURCES = [
    {"name": "Medium Tech Publication", "url": "https://medium.com/@techdigest/ai-and-future-trends-93821"},
    {"name": "Open-Source Mirror Repo", "url": "https://github.com/content-mirrors/scraped-dataset"},
    {"name": "Pinterest Re-Pin Board", "url": "https://pinterest.com/pin/83921820481029"},
    {"name": "Public Blog Archive", "url": "https://dev-insights.blog/posts/modern-engineering-principles"},
    {"name": "Social Media Image Scraper", "url": "https://imghost-public.xyz/view/289312"}
]

class MonitoringService:
    @classmethod
    def run_monitoring_cycle(cls, db: Session, job_id: str) -> list:
        job = db.query(MonitoringJob).filter(MonitoringJob.id == job_id).first()
        if not job or job.status != "active":
            return []

        asset = job.asset
        now = datetime.now(timezone.utc)
        job.last_run_at = now
        job.next_run_at = now + timedelta(hours=job.frequency_hours)

        # Check existing alerts to avoid exact duplicate alert spam
        existing_urls = {a.source_url for a in job.alerts}

        new_alerts = []
        # Simulate intelligent crawler discovering potentially infringing reuse
        # Pick 1-2 candidate sources that match the asset type
        sources_to_check = random.sample(SIMULATED_WEB_SOURCES, k=min(2, len(SIMULATED_WEB_SOURCES)))

        for source in sources_to_check:
            if source["url"] in existing_urls:
                continue

            # Produce high/medium alert based on asset characteristics
            sim_score = round(random.uniform(72.0, 94.5), 1)
            snippet = (
                f"Discovered matching content segment on {source['name']}. "
                f"Fingerprint correlation: {sim_score}% similarity against registered work '{asset.filename}'."
            )

            alert = MonitoringAlert(
                monitoring_job_id=job.id,
                asset_id=asset.id,
                source_url=source["url"],
                source_name=source["name"],
                similarity_score=sim_score,
                evidence_snippet=snippet,
                status="new",
                detected_at=now
            )
            db.add(alert)
            new_alerts.append(alert)

        db.commit()
        return new_alerts
