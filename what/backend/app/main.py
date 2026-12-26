import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.models.db_models import User, Asset, OwnershipClaim, Fingerprint
from app.detection.image_detector import ImageCopyrightDetector
from app.api import auth, assets, scans, evidence, monitoring, stats

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Initialize Database Schema & Safe Column Migrations
    Base.metadata.create_all(bind=engine)
    from sqlalchemy import text
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE scan_jobs ADD COLUMN review_status VARCHAR(30) DEFAULT 'unreviewed'"))
            conn.commit()
        except Exception:
            pass # Column already exists
    
    # 2. Seed Initial Reference Dataset (Ensures zero-friction demo)
    db = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.email == "demo@copyshield.ai").first()
        if not admin_user:
            admin_user = User(
                email="demo@copyshield.ai",
                hashed_password=get_password_hash("CopyShield2026!"),
                full_name="Alex Vance (Lead Auditor)",
                organization_name="Global Intellectual Property Lab",
                role="enterprise"
            )
            db.add(admin_user)
            db.flush()

            # Seed Registered Reference Text Assets
            ref_paper_text = (
                "The rapid proliferation of generative artificial intelligence and large language models has "
                "transformed modern digital software engineering and intellectual property creation. Modern deep learning "
                "systems rely on multi-head attention mechanisms that project input sequence embeddings across parallel "
                "subspaces. As algorithmic systems synthesize literary passages, programmatic source code, and artistic media, "
                "the necessity of verifiable digital content provenance becomes paramount. Cryptographic content fingerprinting, "
                "such as perceptual discrete cosine transforms and localized n-gram shingling, provides immutable evidence "
                "records capable of distinguishing original authorial craftsmanship from derivative algorithmic replication."
            )
            ref_path = settings.UPLOADS_DIR / "reference_ai_provenance_whitepaper.txt"
            with open(ref_path, "w", encoding="utf-8") as f:
                f.write(ref_paper_text)

            import hashlib
            ref_sha256 = hashlib.sha256(ref_paper_text.encode("utf-8")).hexdigest()

            ref_asset = Asset(
                user_id=admin_user.id,
                filename="reference_ai_provenance_whitepaper.txt",
                file_type="text",
                mime_type="text/plain",
                file_size_bytes=len(ref_paper_text.encode("utf-8")),
                sha256_hash=ref_sha256,
                storage_path=str(ref_path),
                extracted_text=ref_paper_text,
                is_registered_work=True
            )
            db.add(ref_asset)
            db.flush()

            # Registered Claim
            claim = OwnershipClaim(
                asset_id=ref_asset.id,
                user_id=admin_user.id,
                claim_type="copyright_holder",
                registration_identifier="US-TX-9281-2026-A",
                rights_scope="Exclusive Worldwide Rights",
                notes="Published IEEE content and verified research whitepaper."
            )
            db.add(claim)

            # Check if there is a sample image in workspace to index as reference
            sample_img_path = settings.BASE_DIR / "WhatsApp Image 2026-11-06 at 01.12.05.jpeg"
            if sample_img_path.exists():
                try:
                    with open(sample_img_path, "rb") as img_f:
                        img_bytes = img_f.read()
                    img_sha = hashlib.sha256(img_bytes).hexdigest()
                    dest_img = settings.UPLOADS_DIR / f"{img_sha[:16]}_registered_brand_photo.jpeg"
                    with open(dest_img, "wb") as out_f:
                        out_f.write(img_bytes)

                    img_asset = Asset(
                        user_id=admin_user.id,
                        filename="registered_brand_artwork.jpeg",
                        file_type="image",
                        mime_type="image/jpeg",
                        file_size_bytes=len(img_bytes),
                        sha256_hash=img_sha,
                        storage_path=str(dest_img),
                        is_registered_work=True
                    )
                    db.add(img_asset)
                    db.flush()

                    img_fps = ImageCopyrightDetector.generate_all_fingerprints(img_bytes)
                    for ft, fv in img_fps.items():
                        db.add(Fingerprint(
                            asset_id=img_asset.id,
                            fingerprint_type=ft,
                            hash_value=fv
                        ))

                    db.add(OwnershipClaim(
                        asset_id=img_asset.id,
                        user_id=admin_user.id,
                        claim_type="author",
                        registration_identifier="VA-002-819-332",
                        rights_scope="All Commercial Rights Reserved"
                    ))
                except Exception:
                    pass

            db.commit()
    finally:
        db.close()

    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Enterprise-grade AI Copyright Detection, Digital Evidence & Content Protection Platform",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(assets.router, prefix=settings.API_V1_STR)
app.include_router(scans.router, prefix=settings.API_V1_STR)
app.include_router(evidence.router, prefix=settings.API_V1_STR)
app.include_router(monitoring.router, prefix=settings.API_V1_STR)
app.include_router(stats.router, prefix=settings.API_V1_STR)

# Static and Web Frontend
frontend_dir = settings.BASE_DIR / "frontend" / "static"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

@app.get("/")
def serve_index():
    index_path = settings.BASE_DIR / "frontend" / "static" / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "CopyShield AI Backend API is running. Access /docs for swagger specifications."}
