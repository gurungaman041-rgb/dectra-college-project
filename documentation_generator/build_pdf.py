"""
VARSA Shield AI — Complete PDF Documentation Builder
Builds the comprehensive university-standard project report in PDF format using ReportLab.
"""
import os
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

from content_preliminary import PRELIMINARY_DATA, ABBREVIATIONS, LIST_OF_FIGURES, LIST_OF_TABLES
from content_ch01_to_ch04 import CH01_CONTENT, CH02_CONTENT, CH03_CONTENT, CH04_CONTENT
from content_ch05_to_ch08 import CH05_CONTENT, CH06_CONTENT, CH07_CONTENT, CH08_CONTENT
from content_ch09_to_ch12 import CH09_CONTENT, CH10_CONTENT, CH11_CONTENT, CH12_CONTENT
from content_ch13_to_ch17 import CH13_CONTENT, CH14_CONTENT, CH15_CONTENT, CH16_CONTENT, CH17_CONTENT


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and render exact total page count ('Page X of Y')
    along with running headers and footers on all pages except the cover page.
    """
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            # Suppress headers/footers on cover page
            return

        page_w, page_h = A4
        margin_x = 54  # 0.75 in

        # Running Header
        self.saveState()
        self.setFont("Helvetica-Oblique", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawRightString(page_w - margin_x, page_h - 40, "VARSA Shield AI — Project Documentation")
        self.drawString(margin_x, page_h - 40, "Department of Computer Science & IT")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(margin_x, page_h - 44, page_w - margin_x, page_h - 44)

        # Running Footer
        self.line(margin_x, 46, page_w - margin_x, 46)
        self.setFont("Helvetica", 8.5)
        self.setFillColor(colors.HexColor("#475569"))
        self.drawString(margin_x, 34, "Intelligent Copyright Protection & Digital Evidence Analysis System")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(page_w - margin_x, 34, page_str)
        self.restoreState()


def build_pdf_documentation(output_path):
    print("[*] Initializing PDF document builder with ReportLab...")
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom Color Palette
    PRIMARY = colors.HexColor("#1E3A8A")     # Navy Blue
    DARK_TITLE = colors.HexColor("#0F172A")  # Deep Slate
    CYAN_ACC = colors.HexColor("#0E7490")    # Dark Cyan / Teal
    BODY_COLOR = colors.HexColor("#1F2937")  # Charcoal Text
    MUTED_GRAY = colors.HexColor("#4B5563")  # Gray

    # Typography Styles
    style_cover_inst = ParagraphStyle(
        'CoverInst',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=PRIMARY,
        alignment=1,
        spaceAfter=4
    )
    style_cover_univ = ParagraphStyle(
        'CoverUniv',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=14,
        textColor=MUTED_GRAY,
        alignment=1,
        spaceAfter=48
    )
    style_cover_title = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=32,
        textColor=DARK_TITLE,
        alignment=1,
        spaceAfter=12
    )
    style_cover_sub = ParagraphStyle(
        'CoverSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=17,
        textColor=CYAN_ACC,
        alignment=1,
        spaceAfter=40
    )
    style_cover_degree = ParagraphStyle(
        'CoverDegree',
        parent=styles['Normal'],
        fontName='Times-Italic',
        fontSize=11,
        leading=16,
        textColor=BODY_COLOR,
        alignment=1,
        spaceAfter=36
    )
    style_h1_num = ParagraphStyle(
        'ChapNum',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=CYAN_ACC,
        spaceBefore=14,
        spaceAfter=3,
        keepWithNext=True
    )
    style_h1_title = ParagraphStyle(
        'ChapTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=DARK_TITLE,
        spaceAfter=14,
        keepWithNext=True
    )
    style_h2 = ParagraphStyle(
        'SecHead',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=PRIMARY,
        spaceBefore=11,
        spaceAfter=4,
        keepWithNext=True
    )
    style_body = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=10,
        leading=13.5,
        textColor=BODY_COLOR,
        spaceAfter=5
    )
    style_code = ParagraphStyle(
        'CodeStyle',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.2,
        leading=9.0,
        textColor=colors.HexColor("#E2E8F0")
    )
    style_diagram = ParagraphStyle(
        'DiagStyle',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=6.5,
        leading=8.5,
        textColor=colors.HexColor("#1E293B")
    )
    style_caption = ParagraphStyle(
        'CapStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=PRIMARY,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True
    )
    style_th = ParagraphStyle(
        'THStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.white,
        alignment=1
    )
    style_td = ParagraphStyle(
        'TDStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=9.5,
        textColor=BODY_COLOR
    )

    story = []

    # -------------------------------------------------------------
    # 1. COVER PAGE
    # -------------------------------------------------------------
    print("  -> Adding PDF Cover Page...")
    story.append(Spacer(1, 20))
    story.append(Paragraph(PRELIMINARY_DATA["institution"].upper(), style_cover_inst))
    story.append(Paragraph(PRELIMINARY_DATA["university"].upper(), style_cover_univ))
    story.append(Paragraph("VARSA SHIELD AI", style_cover_title))
    story.append(Paragraph(
        "Intelligent Copyright Protection & Digital Evidence Analysis System<br/>"
        "A Multi-Modal Forensic Detection & Cryptographic Vault Architecture",
        style_cover_sub
    ))
    story.append(Paragraph(
        "A Comprehensive Project Documentation Report Submitted in Partial Fulfillment<br/>"
        f"of the Requirements for the Award of the Degree of<br/>"
        f"<b>{PRELIMINARY_DATA['degree'].upper()}</b><br/>"
        f"Academic Year: {PRELIMINARY_DATA['academic_year']}",
        style_cover_degree
    ))

    # Candidate and Guide Table
    tbl_cov_data = [
        [
            Paragraph("<b>SUBMITTED BY:</b><br/>Aman Roman<br/>Register No: BCA-2023-8841<br/>Final Year BCA Candidate", style_body),
            Paragraph(f"<b>UNDER THE GUIDANCE OF:</b><br/>{PRELIMINARY_DATA['guide']}<br/>{PRELIMINARY_DATA['guide_designation']}<br/>Department of Computer Science", style_body)
        ]
    ]
    tbl_cov = Table(tbl_cov_data, colWidths=[240, 240])
    tbl_cov.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(tbl_cov)
    story.append(PageBreak())

    # -------------------------------------------------------------
    # 2. PRELIMINARY PAGES
    # -------------------------------------------------------------
    print("  -> Adding Preliminary Pages...")
    
    # Certificate
    story.append(Paragraph("CERTIFICATE OF APPROVAL", style_cover_inst))
    story.append(Spacer(1, 14))
    story.append(Paragraph(PRELIMINARY_DATA["certificate"], style_body))
    story.append(Spacer(1, 40))

    sig_data = [
        [Paragraph("___________________<br/>Project Guide<br/>(Dr. S. K. Raman)", style_body),
         Paragraph("___________________<br/>Head of Department<br/>(Computer Science)", style_body),
         Paragraph("___________________<br/>Principal / Dean<br/>Academic Affairs", style_body)],
        [Paragraph("<br/><br/>___________________<br/>Internal Examiner", style_body),
         Paragraph("", style_body),
         Paragraph("<br/><br/>___________________<br/>External Examiner", style_body)]
    ]
    sig_tbl = Table(sig_data, colWidths=[160, 160, 160])
    sig_tbl.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
    story.append(sig_tbl)
    story.append(PageBreak())

    # Declaration
    story.append(Paragraph("DECLARATION", style_cover_inst))
    story.append(Spacer(1, 14))
    story.append(Paragraph(PRELIMINARY_DATA["declaration"], style_body))
    story.append(Spacer(1, 30))
    story.append(Paragraph(
        "<b>Aman Roman</b><br/>"
        "Register No: BCA-2023-8841<br/>"
        "Department of Computer Science & IT<br/>"
        "Date: November 10, 2026",
        ParagraphStyle('DecSig', parent=style_body, alignment=2)
    ))
    story.append(PageBreak())

    # Acknowledgements
    story.append(Paragraph("ACKNOWLEDGEMENTS", style_cover_inst))
    story.append(Spacer(1, 14))
    for p_ack in PRELIMINARY_DATA["acknowledgements"].split("\n\n"):
        story.append(Paragraph(p_ack, style_body))
    story.append(PageBreak())

    # Abstract
    story.append(Paragraph("ABSTRACT", style_cover_inst))
    story.append(Spacer(1, 14))
    for p_ab in PRELIMINARY_DATA["abstract"].split("\n\n"):
        story.append(Paragraph(p_ab, style_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Keywords:</b> <i>Digital Copyright Protection, Multi-Modal Forensics, Sublinear TF-IDF, "
        "k-Shingling, Jaccard Containment, 2D-DCT Perceptual Hashing (pHash), ORB Feature Keypoints, "
        "Digital Evidence Vault, Ed25519 Digital Signatures, RFC 8785 Manifest, Python Flask, SQLite.</i>",
        style_body
    ))
    story.append(PageBreak())

    # List of Figures
    story.append(Paragraph("LIST OF FIGURES", style_cover_inst))
    story.append(Spacer(1, 10))
    fig_tbl_data = []
    for f_id, f_desc, f_pg in LIST_OF_FIGURES:
        fig_tbl_data.append([
            Paragraph(f"<b>{f_id}</b>", style_td),
            Paragraph(f_desc, style_td),
            Paragraph(f"<b>{f_pg}</b>", ParagraphStyle('FigPg', parent=style_td, alignment=2))
        ])
    tbl_fig_list = Table(fig_tbl_data, colWidths=[80, 360, 40])
    tbl_fig_list.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(tbl_fig_list)
    story.append(PageBreak())

    # List of Tables
    story.append(Paragraph("LIST OF TABLES", style_cover_inst))
    story.append(Spacer(1, 10))
    tbl_list_data = []
    for t_id, t_desc, t_pg in LIST_OF_TABLES:
        tbl_list_data.append([
            Paragraph(f"<b>{t_id}</b>", style_td),
            Paragraph(t_desc, style_td),
            Paragraph(f"<b>{t_pg}</b>", ParagraphStyle('TblPg', parent=style_td, alignment=2))
        ])
    tbl_tab_list = Table(tbl_list_data, colWidths=[80, 360, 40])
    tbl_tab_list.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(tbl_tab_list)
    story.append(PageBreak())

    # List of Abbreviations
    story.append(Paragraph("LIST OF ABBREVIATIONS", style_cover_inst))
    story.append(Spacer(1, 10))
    abbr_data = [[Paragraph("<b>Abbreviation</b>", style_th), Paragraph("<b>Full Expansion / Terminology</b>", style_th)]]
    for idx, (abbr, exp) in enumerate(ABBREVIATIONS):
        abbr_data.append([
            Paragraph(f"<b>{abbr}</b>", style_td),
            Paragraph(exp, style_td)
        ])
    tbl_abbr = Table(abbr_data, colWidths=[120, 360])
    tbl_abbr.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor("#F8FAFC"), colors.white])
    ]))
    story.append(tbl_abbr)
    story.append(PageBreak())

    # -------------------------------------------------------------
    # 3. CHAPTERS 1 TO 17
    # -------------------------------------------------------------
    all_chapters = [
        CH01_CONTENT, CH02_CONTENT, CH03_CONTENT, CH04_CONTENT,
        CH05_CONTENT, CH06_CONTENT, CH07_CONTENT, CH08_CONTENT,
        CH09_CONTENT, CH10_CONTENT, CH11_CONTENT, CH12_CONTENT,
        CH13_CONTENT, CH14_CONTENT, CH15_CONTENT, CH16_CONTENT, CH17_CONTENT
    ]

    for chap in all_chapters:
        c_num = chap["chapter_number"]
        c_title = chap["title"]
        print(f"  -> Building PDF Chapter {c_num}: {c_title}...")

        story.append(Paragraph(f"CHAPTER {c_num}", style_h1_num))
        story.append(Paragraph(c_title, style_h1_title))

        for sec in chap["sections"]:
            s_num = sec["num"]
            s_head = sec["heading"]
            s_body = sec["body"]

            story.append(Paragraph(f"{s_num}  {s_head}", style_h2))

            for bp in s_body.split("\n\n"):
                story.append(Paragraph(bp, style_body))

            if "table" in sec:
                t_info = sec["table"]
                story.append(Paragraph(t_info["caption"], style_caption))

                t_headers = [Paragraph(h, style_th) for h in t_info["headers"]]
                t_rows = []
                for r in t_info["rows"]:
                    t_rows.append([Paragraph(str(val), style_td) for val in r])

                t_table_data = [t_headers] + t_rows
                col_w = int(480 / len(t_info["headers"]))
                tbl_sec = Table(t_table_data, colWidths=[col_w] * len(t_info["headers"]))
                tbl_sec.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), PRIMARY),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
                    ('TOPPADDING', (0,0), (-1,-1), 4),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor("#F8FAFC"), colors.white])
                ]))
                story.append(tbl_sec)
                story.append(Spacer(1, 8))

            if "code" in sec:
                c_info = sec["code"]
                story.append(Paragraph(c_info["caption"], style_caption))
                code_lines = c_info["code"].strip().split("\n")
                chunk_size = 35
                for i in range(0, len(code_lines), chunk_size):
                    sub_code = "\n".join(code_lines[i : i + chunk_size])
                    code_p = Preformatted(sub_code, style_code)
                    code_tbl = Table([[code_p]], colWidths=[485])
                    code_tbl.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#0F172A")),
                        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#334155")),
                        ('TOPPADDING', (0,0), (-1,-1), 5),
                        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                        ('LEFTPADDING', (0,0), (-1,-1), 8),
                        ('RIGHTPADDING', (0,0), (-1,-1), 8),
                    ]))
                    story.append(code_tbl)
                    story.append(Spacer(1, 3))
                story.append(Spacer(1, 6))

            if "figure" in sec:
                f_info = sec["figure"]
                story.append(Paragraph(f_info["caption"], style_caption))
                diag_lines = f_info["diagram"].strip().split("\n")
                chunk_size = 35
                for i in range(0, len(diag_lines), chunk_size):
                    sub_diag = "\n".join(diag_lines[i : i + chunk_size])
                    diag_p = Preformatted(sub_diag, style_diagram)
                    diag_tbl = Table([[diag_p]], colWidths=[485])
                    diag_tbl.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
                        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
                        ('TOPPADDING', (0,0), (-1,-1), 5),
                        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                        ('LEFTPADDING', (0,0), (-1,-1), 8),
                        ('RIGHTPADDING', (0,0), (-1,-1), 8),
                    ]))
                    story.append(diag_tbl)
                    story.append(Spacer(1, 3))
                story.append(Spacer(1, 6))

        story.append(PageBreak())

    print(f"[*] Building and compiling PDF: {output_path}...")
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[✓] PDF compilation complete! File size: {os.path.getsize(output_path):,} bytes.")


if __name__ == "__main__":
    out_dir = Path(r"c:\Users\aman roman\OneDrive\Desktop\what")
    out_pdf = out_dir / "VARSA_Shield_AI_Complete_Documentation.pdf"
    build_pdf_documentation(str(out_pdf))
