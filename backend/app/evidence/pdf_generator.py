import io
from pathlib import Path
from typing import Dict, Any, List
import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable, KeepTogether
)
from reportlab.lib.units import inch

class PDFReportGenerator:
    @classmethod
    def generate_report(
        cls,
        output_path: Path,
        verification_code: str,
        manifest_data: Dict[str, Any],
        signature_b64: str,
        verification_url: str
    ):
        """Builds a courtroom-ready, tamper-evident forensic PDF report."""
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Custom Typography
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0F172A")
        )
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#64748B")
        )
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=10,
            spaceAfter=4
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155")
        )
        code_style = ParagraphStyle(
            'CodeText',
            parent=styles['Normal'],
            fontName='Courier',
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#0F172A")
        )
        excerpt_style = ParagraphStyle(
            'ExcerptText',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#1E293B")
        )

        elements = []

        # 1. Header with QR Code
        qr_io = io.BytesIO()
        qr_img = qrcode.make(verification_url)
        qr_img.save(qr_io, format='PNG')
        qr_io.seek(0)
        qr_flowable = Image(qr_io, width=1.1*inch, height=1.1*inch)

        header_text = [
            Paragraph("<b>COPYSHIELD AI</b> | Forensic Copyright Audit", title_style),
            Paragraph("Cryptographic Content Provenance & Mathematical Similarity Dossier", subtitle_style),
            Spacer(1, 4),
            Paragraph(f"<b>Verification Identifier:</b> <font color='#2563EB'>{verification_code}</font>", body_style),
            Paragraph(f"<b>Audit Timestamp:</b> {manifest_data.get('timestamp_utc')} UTC", body_style),
            Paragraph(f"<b>Signing Authority Fingerprint:</b> {manifest_data.get('public_key_fingerprint')}", code_style)
        ]

        header_table = Table([[header_text, qr_flowable]], colWidths=[5.4*inch, 1.4*inch])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#CBD5E1"), spaceAfter=10))

        # 2. Risk Meter & Assessment Card
        score = manifest_data.get("audit_evaluation", {}).get("overall_similarity_score", 0.0)
        risk = manifest_data.get("audit_evaluation", {}).get("risk_level", "low").upper()
        risk_color = colors.HexColor("#DC2626") if risk == "HIGH" else (colors.HexColor("#D97706") if risk == "MEDIUM" else colors.HexColor("#16A34A"))

        assessment_data = [
            [
                Paragraph("<b>Overall Similarity Metric</b>", body_style),
                Paragraph("<b>Risk Determination</b>", body_style),
                Paragraph("<b>Total Matches Documented</b>", body_style)
            ],
            [
                Paragraph(f"<font size=16 color='{risk_color.hexval()}'><b>{score}%</b></font>", body_style),
                Paragraph(f"<font size=14 color='{risk_color.hexval()}'><b>{risk} POTENTIAL RISK</b></font>", body_style),
                Paragraph(f"<font size=14><b>{len(manifest_data.get('matches', []))}</b></font>", body_style)
            ]
        ]
        assessment_table = Table(assessment_data, colWidths=[2.2*inch, 2.8*inch, 1.8*inch])
        assessment_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#E2E8F0")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(assessment_table)
        elements.append(Spacer(1, 10))

        # 3. Subject Asset Specification
        elements.append(Paragraph("1. Subject Asset (Original Ingested Evidence)", section_heading))
        target = manifest_data.get("target_asset", {})
        target_info = [
            [Paragraph("<b>Filename:</b>", body_style), Paragraph(str(target.get("filename")), body_style)],
            [Paragraph("<b>Detected Media Type:</b>", body_style), Paragraph(str(target.get("file_type", "")).upper(), body_style)],
            [Paragraph("<b>File Size:</b>", body_style), Paragraph(f"{target.get('file_size_bytes', 0):,} bytes", body_style)],
            [Paragraph("<b>SHA-256 Digest:</b>", body_style), Paragraph(str(target.get("sha256_hash")), code_style)],
        ]
        t_table = Table(target_info, colWidths=[1.8*inch, 5.0*inch])
        t_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        elements.append(t_table)
        elements.append(Spacer(1, 10))

        # 4. Matched References & Evidence Excerpts
        elements.append(Paragraph("2. Forensic Match Findings & Segment Analysis", section_heading))
        matches = manifest_data.get("matches", [])
        if not matches:
            elements.append(Paragraph("No significant similarities detected exceeding security thresholds against the registered reference catalog.", body_style))
        else:
            for idx, m in enumerate(matches[:5], 1):
                m_score = m.get("similarity_score", 0.0)
                m_color = "#DC2626" if m_score >= 70 else "#D97706"
                match_header = [
                    Paragraph(f"<b>Match finding #{idx}</b> — <font color='{m_color}'><b>{m_score}% Match</b></font>", body_style),
                    Paragraph(f"Method: <i>{m.get('detection_method')}</i>", subtitle_style)
                ]
                elements.append(Table([[match_header]], colWidths=[6.8*inch], style=[
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                
                # Check for segment excerpts
                segments = m.get("evidence_segments", [])
                if segments:
                    for seg in segments[:3]:
                        seg_data = [
                            [Paragraph("<b>Target Ingested Excerpt:</b>", body_style), Paragraph("<b>Reference Catalog Excerpt:</b>", body_style)],
                            [
                                Paragraph(f"\"{seg.get('target_excerpt', '')[:220]}...\"", excerpt_style),
                                Paragraph(f"\"{seg.get('reference_excerpt', '')[:220]}...\"", excerpt_style)
                            ]
                        ]
                        seg_table = Table(seg_data, colWidths=[3.4*inch, 3.4*inch])
                        seg_table.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#FFFFFF")),
                            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                            ('TOPPADDING', (0, 0), (-1, -1), 4),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                        ]))
                        elements.append(Spacer(1, 3))
                        elements.append(seg_table)
                elements.append(Spacer(1, 6))

        # 5. Cryptographic Proof & Chain of Custody
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("3. Cryptographic Signature & Verification Seal", section_heading))
        crypto_info = [
            [Paragraph("<b>Manifest SHA-256 Digest:</b>", body_style), Paragraph(manifest_data.get("manifest_sha256", "CALCULATED"), code_style)],
            [Paragraph("<b>Ed25519 Signature:</b>", body_style), Paragraph(signature_b64[:70] + "..." if signature_b64 else "N/A", code_style)],
            [Paragraph("<b>Online Verification URL:</b>", body_style), Paragraph(f"<font color='#2563EB'>{verification_url}</font>", code_style)],
        ]
        c_table = Table(crypto_info, colWidths=[2.2*inch, 4.6*inch])
        c_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        elements.append(c_table)
        elements.append(Spacer(1, 10))

        # 6. Legal Disclaimer Footer
        elements.append(Paragraph(
            "<b>NOTICE & LEGAL LIMITATIONS:</b> This document constitutes an automated algorithmic similarity audit. "
            "A high similarity metric does not inherently constitute legal copyright infringement, which requires independent "
            "judicial determination regarding ownership, jurisdiction, license scopes, and statutory exceptions (e.g., Fair Use). "
            "Digital integrity can be independently verified via the QR code or public key signature.",
            subtitle_style
        ))

        doc.build(elements)
