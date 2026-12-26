"""
VARSA Shield AI — Forensic PDF Report Generator
Generates courtroom-ready, cryptographic PDF audits with ReportLab & QR code.
"""
import io
import json
import secrets
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from flask import current_app
from backend.extensions import db
from backend.models.report import Report
from backend.models.detection import Detection, DetectionMatch
from backend.utils.security import calculate_sha256

import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, HRFlowable, KeepTogether
)
from reportlab.lib.units import inch


class ReportGeneratorService:
    @classmethod
    def generate_pdf_report(cls, detection: Detection, user_id: int) -> Report:
        """Generate a complete forensic PDF report and save it to storage/reports."""
        report_folder = Path(current_app.config['REPORT_FOLDER'])
        report_folder.mkdir(parents=True, exist_ok=True)

        report_id = f"REP-{secrets.token_hex(4).upper()}"
        pdf_filename = f"{report_id}_{detection.detection_id[:8]}.pdf"
        pdf_path = report_folder / pdf_filename

        # Fetch matches
        matches = DetectionMatch.query.filter_by(detection_id=detection.id).order_by(
            DetectionMatch.similarity_score.desc()
        ).all()

        top_match = matches[0] if matches else None

        # Build PDF doc
        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0A1628")
        )
        subtitle_style = ParagraphStyle(
            'SubtitleStyle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#64748B")
        )
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1A2332"),
            spaceBefore=12,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155")
        )
        code_style = ParagraphStyle(
            'CodeText',
            parent=styles['Normal'],
            fontName='Courier',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#0F172A")
        )
        legal_style = ParagraphStyle(
            'LegalDisclaimer',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#64748B")
        )

        elements = []

        # Header with branding and QR code
        qr_io = io.BytesIO()
        qr = qrcode.QRCode(box_size=4, border=1)
        qr.add_data(f"VARSA-SHIELD-AI://VERIFY/{detection.detection_id}")
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="#0A1628", back_color="white")
        qr_img.save(qr_io, format='PNG')
        qr_io.seek(0)
        qr_flowable = RLImage(qr_io, width=1.0 * inch, height=1.0 * inch)

        header_text = [
            Paragraph("<b>VARSA SHIELD AI</b> | Forensic Copyright Audit", title_style),
            Paragraph("Intelligent Digital Content Integrity & Mathematical Similarity Dossier", subtitle_style),
            Spacer(1, 4),
            Paragraph(f"<b>Report ID:</b> <font color='#3B82F6'>{report_id}</font> &nbsp;|&nbsp; <b>Date:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}", body_style)
        ]

        header_table = Table([[header_text, qr_flowable]], colWidths=[5.5 * inch, 1.2 * inch])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2DD4BF"), spaceAfter=12))

        # Risk Classification Banner
        score = detection.similarity_score or 0.0
        if score >= 70:
            badge_bg = colors.HexColor("#FEE2E2")
            badge_text_color = "#991B1B"
            risk_label = "HIGH SIMILARITY DETECTED"
        elif score >= 35:
            badge_bg = colors.HexColor("#FEF3C7")
            badge_text_color = "#92400E"
            risk_label = "POTENTIAL SIMILARITY DETECTED"
        else:
            badge_bg = colors.HexColor("#DCFCE7")
            badge_text_color = "#166534"
            risk_label = "NO SIGNIFICANT MATCH DETECTED"

        risk_banner = Table([
            [
                Paragraph(f"<b>Overall Similarity Score:</b> <font size='14' color='{badge_text_color}'><b>{score:.1f}%</b></font>", body_style),
                Paragraph(f"<b>Status:</b> <font color='{badge_text_color}'><b>{risk_label}</b></font>", body_style)
            ]
        ], colWidths=[3.3 * inch, 3.4 * inch])
        risk_banner.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), badge_bg),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#E2E8F0")),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(risk_banner)
        elements.append(Spacer(1, 10))

        # Target Content Metadata
        elements.append(Paragraph("1. Audit Target Asset Specification", heading_style))
        target_data = [
            [Paragraph("<b>Detection ID:</b>", body_style), Paragraph(detection.detection_id, code_style)],
            [Paragraph("<b>Filename:</b>", body_style), Paragraph(detection.file_name, body_style)],
            [Paragraph("<b>Content Type:</b>", body_style), Paragraph(detection.detection_type.upper(), body_style)],
            [Paragraph("<b>SHA-256 Hash:</b>", body_style), Paragraph(detection.file_hash or "N/A", code_style)],
            [Paragraph("<b>File Size:</b>", body_style), Paragraph(f"{(detection.file_size or 0) / 1024:.1f} KB", body_style)],
            [Paragraph("<b>Extracted Metric:</b>", body_style), Paragraph(f"{detection.word_count} words / {detection.char_count} chars" if detection.detection_type == 'text' else "Visual Feature Map", body_style)]
        ]
        target_table = Table(target_data, colWidths=[1.8 * inch, 4.9 * inch])
        target_table.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(target_table)
        elements.append(Spacer(1, 12))

        # Matched Reference Details
        elements.append(Paragraph("2. Reference Repository Matches", heading_style))
        if top_match and top_match.reference:
            ref = top_match.reference
            match_data = [
                [Paragraph("<b>Reference ID:</b>", body_style), Paragraph(ref.reference_id, code_style)],
                [Paragraph("<b>Reference Asset:</b>", body_style), Paragraph(ref.file_name, body_style)],
                [Paragraph("<b>Match Type:</b>", body_style), Paragraph((top_match.match_type or "").upper(), body_style)],
                [Paragraph("<b>Creator / Rights Holder:</b>", body_style), Paragraph(ref.creator_info or "Unknown", body_style)],
                [Paragraph("<b>License / Permission:</b>", body_style), Paragraph(ref.license_info or "All Rights Reserved", body_style)],
                [Paragraph("<b>Source URL:</b>", body_style), Paragraph(ref.source_url or "Authorized Reference Corpus", body_style)],
                [Paragraph("<b>Reference SHA-256:</b>", body_style), Paragraph(ref.file_hash or "N/A", code_style)]
            ]
            match_table = Table(match_data, colWidths=[1.8 * inch, 4.9 * inch])
            match_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(match_table)

            if top_match.matched_content:
                elements.append(Spacer(1, 8))
                elements.append(Paragraph("<b>Excerpt of Correlated Content:</b>", body_style))
                excerpt_p = Paragraph(f"<i>\"{top_match.matched_content[:400]}\"</i>", body_style)
                excerpt_box = Table([[excerpt_p]], colWidths=[6.7 * inch])
                excerpt_box.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                    ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
                    ('PADDING', (0, 0), (-1, -1), 6),
                ]))
                elements.append(excerpt_box)
        else:
            elements.append(Paragraph("<i>No significant matching references detected in the verified reference database.</i>", body_style))

        elements.append(Spacer(1, 14))

        # Legal Disclaimer
        elements.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#CBD5E1"), spaceAfter=8))
        disclaimer_text = (
            "<b>LEGAL & FORENSIC DISCLAIMER:</b> VARSA Shield AI generates probabilistic and mathematical content similarity "
            "assessments based on automated text alignment and perceptual media hashing algorithms. A similarity score or match "
            "classification indicates correspondence with verified database entries and does NOT constitute a binding judicial "
            "or legal determination of copyright infringement. Independent human and intellectual property counsel review is recommended."
        )
        elements.append(Paragraph(disclaimer_text, legal_style))

        # Build document
        doc.build(elements)

        # File stats
        file_size = pdf_path.stat().st_size

        report = Report(
            report_id=report_id,
            detection_id=detection.id,
            user_id=user_id,
            file_name=pdf_filename,
            file_path=str(pdf_path),
            report_type='forensic_detection',
            status='generated',
            file_size=file_size
        )
        db.session.add(report)
        db.session.commit()

        return report
