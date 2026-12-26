"""
VARSA Shield AI — Seed Data & Reference Indexer
Populates baseline users, reference documents, and reference images.
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from flask import current_app
from backend.extensions import db
from backend.models.user import User
from backend.models.reference import ReferenceContent
from backend.services.image_detection import ImageSimilarityEngine
from backend.utils.security import calculate_sha256


def seed_database():
    """Seed initial administrator, demo user, and reference catalog."""
    # 1. Users
    admin = User.query.filter_by(email='admin@varsashield.ai').first()
    if not admin:
        admin = User(
            full_name='System Administrator',
            email='admin@varsashield.ai',
            role='admin',
            is_active=True
        )
        admin.set_password('Admin@123456')
        db.session.add(admin)

    demo = User.query.filter_by(email='demo@varsashield.ai').first()
    if not demo:
        demo = User(
            full_name='Enterprise Research User',
            email='demo@varsashield.ai',
            role='user',
            is_active=True
        )
        demo.set_password('Demo@123456')
        db.session.add(demo)

    db.session.commit()

    # 2. Reference Documents
    ref_folder = Path(current_app.config['REFERENCE_FOLDER'])
    ref_folder.mkdir(parents=True, exist_ok=True)

    text_samples = [
        {
            "id": "REF-TXT-001",
            "file_name": "ai_governance_framework.txt",
            "creator": "Global AI Ethics Consortium",
            "license": "Creative Commons CC-BY-4.0",
            "source_url": "https://standards.varsashield.ai/ai-governance-2026",
            "content": (
                "The Responsible Artificial Intelligence Architecture Framework mandates rigorous transparency, "
                "algorithmic explainability, verifiable data provenance, and intellectual property attribution. "
                "All automated systems deploying neural models must preserve immutable cryptographic audit trails "
                "and ensure that training data representations respect original authorial copyrights. "
                "Fair use doctrines require substantive contextual transformation and non-substitutive commercial purpose. "
                "Failure to document content provenance creates significant corporate compliance liabilities."
            )
        },
        {
            "id": "REF-TXT-002",
            "file_name": "enterprise_copyright_policy.txt",
            "creator": "VARSA Legal & Intellectual Property Council",
            "license": "All Rights Reserved - Proprietary Corporate Standard",
            "source_url": "https://legal.varsashield.ai/compliance/terms",
            "content": (
                "Digital content integrity and copyright infringement detection requires multi-layered mathematical analysis. "
                "Lexical alignment and sequence matching algorithms detect direct verbatim reproduction, while semantic vector "
                "embeddings and TF-IDF cosine similarity identify paraphrased and structured derivatives. "
                "Any reproduction exceeding twenty percent similarity across contiguous paragraphs constitutes potential unauthorized "
                "use requiring human review and verification before initiating legal notice and takedown proceedings."
            )
        },
        {
            "id": "REF-TXT-003",
            "file_name": "cybersecurity_forensic_evidence_handbook.txt",
            "creator": "Digital Evidence & Forensics Institute",
            "license": "Open Government Information License v3.0",
            "source_url": "https://forensics.org/standards/digital-custody",
            "content": (
                "Chain of custody in electronic discovery demands continuous integrity verification using asymmetric digital signatures "
                "and SHA-256 cryptographic digests. Evidence stored without tamper-evident verification is legally inadmissible in civil "
                "copyright litigation. Timestamps must be synchronized against universal coordinated time with immutable access logs."
            )
        }
    ]

    for item in text_samples:
        existing = ReferenceContent.query.filter_by(reference_id=item["id"]).first()
        if not existing:
            file_path = ref_folder / item["file_name"]
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(item["content"])

            file_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            ref_entry = ReferenceContent(
                reference_id=item["id"],
                content_type='text',
                file_name=item["file_name"],
                file_path=str(file_path),
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/plain',
                content_text=item["content"],
                source_url=item["source_url"],
                creator_info=item["creator"],
                license_info=item["license"],
                indexing_status='indexed',
                uploaded_by=admin.id
            )
            db.session.add(ref_entry)

    # 3. Reference Images
    # Create high-quality reference synthetic images using Pillow
    image_samples = [
        {
            "id": "REF-IMG-001",
            "file_name": "varsa_shield_official_seal.png",
            "creator": "VARSA Creative Studio",
            "license": "VARSA Trademark & Copyright Protected",
            "source_url": "https://assets.varsashield.ai/branding/seal",
            "bg_color": (10, 22, 40),
            "fg_color": (45, 212, 191),
            "text": "VARSA SHIELD AI"
        },
        {
            "id": "REF-IMG-002",
            "file_name": "digital_evidence_badge.png",
            "creator": "Cyber Forensics Bureau",
            "license": "Public Domain - Governmental Asset",
            "source_url": "https://forensics.org/badges/cyber",
            "bg_color": (26, 35, 50),
            "fg_color": (59, 130, 246),
            "text": "EVIDENCE SEALED"
        }
    ]

    for img_meta in image_samples:
        existing_img = ReferenceContent.query.filter_by(reference_id=img_meta["id"]).first()
        if not existing_img:
            img_path = ref_folder / img_meta["file_name"]
            img = Image.new('RGB', (400, 400), color=img_meta["bg_color"])
            draw = ImageDraw.Draw(img)
            # Draw decorative shapes
            draw.rectangle([30, 30, 370, 370], outline=img_meta["fg_color"], width=4)
            draw.ellipse([80, 80, 320, 320], outline=img_meta["fg_color"], width=3)
            draw.text((110, 190), img_meta["text"], fill=img_meta["fg_color"])
            img.save(str(img_path))

            fps = ImageSimilarityEngine.generate_fingerprints_from_path(str(img_path))
            file_hash = calculate_sha256(img_path)
            file_size = img_path.stat().st_size

            img_entry = ReferenceContent(
                reference_id=img_meta["id"],
                content_type='image',
                file_name=img_meta["file_name"],
                file_path=str(img_path),
                file_hash=file_hash,
                file_size=file_size,
                mime_type='image/png',
                image_hash_phash=fps["phash"],
                image_hash_dhash=fps["dhash"],
                source_url=img_meta["source_url"],
                creator_info=img_meta["creator"],
                license_info=img_meta["license"],
                indexing_status='indexed',
                uploaded_by=admin.id
            )
            db.session.add(img_entry)

    db.session.commit()
