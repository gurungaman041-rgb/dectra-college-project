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
from xml.sax.saxutils import escape as xml_escape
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
    @staticmethod
    def _xml_safe(value: Any, default: str = "") -> str:
        """Safely convert any value (including None) to XML-escaped string for ReportLab."""
        if value is None:
            return xml_escape(default)
        text = str(value)
        if not text:
            return xml_escape(default)
        return xml_escape(text)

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

        # Fetch latest analysis job summary if available (for search_scope & status)
        from backend.models.analysis import AnalysisJob
        job = AnalysisJob.query.filter_by(detection_id=detection.id).order_by(
            AnalysisJob.created_at.desc()
        ).first()
        job_results = {}
        if job and job.results_json:
            try:
                job_results = json.loads(job.results_json)
            except Exception:
                job_results = {}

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
            textColor=colors.HexColor("#080D18")
        )
        subtitle_style = ParagraphStyle(
            'SubtitleStyle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#2687FF")
        )
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#111D31"),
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
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2687FF"), spaceAfter=12))

        # Risk Classification Banner
        score = round(detection.similarity_score or 0.0, 2)
        originality = round(job_results.get("originality_score", max(0.0, 100.0 - score)), 2)
        top_details = {}
        if top_match and top_match.comparison_data:
            try:
                top_details = json.loads(top_match.comparison_data)
            except Exception:
                top_details = {}

        det_status = job_results.get("detection_status") or top_details.get("detection_status")
        if not det_status:
            if score >= 70:
                det_status = "Confirmed Match" if detection.detection_type != 'code' else "Possible Similarity"
            elif score >= 35:
                det_status = "Possible Similarity"
            else:
                det_status = "No Significant Match"

        if det_status == "Confirmed Match" or (detection.detection_type != 'code' and score >= 70):
            badge_bg = colors.HexColor("#FEE2E2")
            badge_text_color = "#991B1B"
            risk_label = det_status.upper()
        elif det_status == "Possible Similarity" or (detection.detection_type != 'code' and score >= 35):
            badge_bg = colors.HexColor("#FEF3C7")
            badge_text_color = "#92400E"
            risk_label = det_status.upper()
        else:
            badge_bg = colors.HexColor("#DCFCE7")
            badge_text_color = "#166534"
            risk_label = "NO SIGNIFICANT MATCH"

        risk_banner = Table([
            [
                Paragraph(f"<b>Similarity:</b> <font size='13' color='{badge_text_color}'><b>{score:.1f}%</b></font>", body_style),
                Paragraph(f"<b>Originality:</b> <font size='13' color='#166534'><b>{originality:.1f}%</b></font>", body_style),
                Paragraph(f"<b>Status:</b> <font color='{badge_text_color}'><b>{cls._xml_safe(risk_label)}</b></font>", body_style)
            ]
        ], colWidths=[2.0 * inch, 2.0 * inch, 2.7 * inch])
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
        if detection.detection_type in ('text', 'code'):
            metric_label = f"{detection.word_count} words / {detection.char_count} chars"
        else:
            metric_label = "Visual / Acoustic Feature Map"
        target_data = [
            [Paragraph("<b>Detection ID:</b>", body_style), Paragraph(cls._xml_safe(detection.detection_id), code_style)],
            [Paragraph("<b>Filename:</b>", body_style), Paragraph(cls._xml_safe(detection.file_name), body_style)],
            [Paragraph("<b>Content Type:</b>", body_style), Paragraph(cls._xml_safe((detection.detection_type or "").upper()), body_style)],
            [Paragraph("<b>SHA-256 Hash:</b>", body_style), Paragraph(cls._xml_safe(detection.file_hash, "N/A"), code_style)],
            [Paragraph("<b>File Size:</b>", body_style), Paragraph(f"{(detection.file_size or 0) / 1024:.1f} KB", body_style)],
            [Paragraph("<b>Extracted Metric:</b>", body_style), Paragraph(metric_label, body_style)]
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
        if top_match and (top_match.reference or top_details):
            ref = top_match.reference
            is_prev_sub = top_details.get("source_origin") == "previous_detection"
            ref_id_str = (ref.reference_id if ref else None) or ("PREV-SUBMISSION" if is_prev_sub else "ONLINE-HTTPS")
            ref_name_str = top_details.get("repository_name") or (ref.file_name if ref else None) or top_details.get("reference_file_name") or "Online Source"
            src_platform_str = top_details.get("source_platform") or ("Authorized Reference Corpus" if ref else "Public Web")
            creator_str = top_details.get("creator_info") or (ref.creator_info if ref else None) or "Unknown"
            license_str = top_details.get("license_info") or (ref.license_info if ref else None) or "Unspecified"
            source_url_str = top_details.get("source_url") or (ref.source_url if ref else None) or "Authorized Reference Corpus"
            ref_hash_str = (ref.file_hash if ref else None) or top_details.get("reference_sha256") or "N/A (Remote HTTPS Source)"

            match_data = [
                [Paragraph("<b>Reference ID:</b>", body_style), Paragraph(cls._xml_safe(ref_id_str), code_style)],
                [Paragraph("<b>Source Website / Repo:</b>", body_style), Paragraph(cls._xml_safe(f"{src_platform_str} — {ref_name_str}"), body_style)],
                [Paragraph("<b>Detection Status:</b>", body_style), Paragraph(cls._xml_safe(det_status), body_style)],
                [Paragraph("<b>Match Type:</b>", body_style), Paragraph(cls._xml_safe((top_match.match_type or "").upper(), "N/A"), body_style)],
                [Paragraph("<b>Creator / Rights Holder:</b>", body_style), Paragraph(cls._xml_safe(creator_str), body_style)],
                [Paragraph("<b>License / Permission:</b>", body_style), Paragraph(cls._xml_safe(license_str), body_style)],
                [Paragraph("<b>Source URL:</b>", body_style), Paragraph(cls._xml_safe(source_url_str), body_style)],
                [Paragraph("<b>Reference SHA-256:</b>", body_style), Paragraph(cls._xml_safe(ref_hash_str), code_style)]
            ]
            match_table = Table(match_data, colWidths=[1.8 * inch, 4.9 * inch])
            match_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(match_table)

            sections = top_details.get("matched_sections") or []
            if sections:
                elements.append(Spacer(1, 8))
                elements.append(Paragraph("<b>Matching Code Sections:</b>", body_style))
                for sec in sections[:3]:
                    sec_header = f"Target Lines {sec.get('target_lines')} vs Source Lines {sec.get('reference_lines')} — {sec.get('match_kind')} ({sec.get('section_similarity')}%)"
                    elements.append(Paragraph(cls._xml_safe(sec_header), body_style))
                    snippet_txt = cls._xml_safe((sec.get("reference_snippet") or "")[:450]).replace("\n", "<br/>")
                    excerpt_p = Paragraph(snippet_txt, code_style)
                    excerpt_box = Table([[excerpt_p]], colWidths=[6.7 * inch])
                    excerpt_box.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
                        ('PADDING', (0, 0), (-1, -1), 6),
                    ]))
                    elements.append(excerpt_box)
                    elements.append(Spacer(1, 4))
            elif top_match.matched_content:
                elements.append(Spacer(1, 8))
                elements.append(Paragraph("<b>Excerpt of Correlated Content:</b>", body_style))
                safe_excerpt = cls._xml_safe(top_match.matched_content[:400]).replace("\n", "<br/>")
                excerpt_p = Paragraph(f"<i>\"{safe_excerpt}\"</i>", body_style)
                excerpt_box = Table([[excerpt_p]], colWidths=[6.7 * inch])
                excerpt_box.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                    ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
                    ('PADDING', (0, 0), (-1, -1), 6),
                ]))
                elements.append(excerpt_box)
        else:
            elements.append(Paragraph("<i>No significant matching references detected in the verified reference database.</i>", body_style))

        search_scope = job_results.get("search_scope")
        if search_scope:
            elements.append(Spacer(1, 8))
            scope_parts = [
                f"Indexed local corpus checked: {search_scope.get('local_corpus_checked', 0)} item(s)",
                f"HTTPS online search: {'Enabled' if search_scope.get('online_search_enabled') else 'Disabled'}"
            ]
            if search_scope.get("sources_status"):
                src_str = ", ".join(
                    f"{s.get('platform', 'Source')}: {str(s.get('status', '')).replace('_', ' ')}"
                    for s in search_scope["sources_status"]
                )
                scope_parts.append(f"Online sources: {src_str}")
            elements.append(Paragraph(f"<b>Search Scope:</b> {cls._xml_safe(' | '.join(scope_parts))}", body_style))
            if search_scope.get("limitation_notice"):
                elements.append(Paragraph(f"<b>Limitation Notice:</b> {cls._xml_safe(search_scope['limitation_notice'])}", legal_style))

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
