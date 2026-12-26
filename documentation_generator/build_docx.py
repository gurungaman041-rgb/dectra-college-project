"""
VARSA Shield AI — Complete DOCX Documentation Builder
Builds the comprehensive university-standard project report using python-docx.
"""
import os
import sys
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

from content_preliminary import PRELIMINARY_DATA, ABBREVIATIONS, LIST_OF_FIGURES, LIST_OF_TABLES
from content_ch01_to_ch04 import CH01_CONTENT, CH02_CONTENT, CH03_CONTENT, CH04_CONTENT
from content_ch05_to_ch08 import CH05_CONTENT, CH06_CONTENT, CH07_CONTENT, CH08_CONTENT
from content_ch09_to_ch12 import CH09_CONTENT, CH10_CONTENT, CH11_CONTENT, CH12_CONTENT
from content_ch13_to_ch17 import CH13_CONTENT, CH14_CONTENT, CH15_CONTENT, CH16_CONTENT, CH17_CONTENT


def set_cell_background(cell, fill_hex):
    """Set background color of a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner padding of a table cell in twentieths of a point (dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def add_page_number_field(run):
    """Inserts a dynamic Word PAGE field into a text run."""
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_total_pages_field(run):
    """Inserts a dynamic Word NUMPAGES field into a text run."""
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> NUMPAGES </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def build_docx_documentation(output_path):
    print("[*] Initializing Word document builder...")
    doc = docx.Document()

    # Configure 1-inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True

        # Header for subsequent pages
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("VARSA Shield AI — Project Documentation")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.italic = True
        hrun.font.color.rgb = RGBColor(120, 130, 140)

        # Footer for subsequent pages
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        frun_left = fp.add_run("Intelligent Copyright Protection & Evidence Analysis System\t\tPage ")
        frun_left.font.name = "Calibri"
        frun_left.font.size = Pt(9.0)
        frun_left.font.color.rgb = RGBColor(120, 130, 140)
        
        prun = fp.add_run()
        prun.font.name = "Calibri"
        prun.font.size = Pt(9.0)
        prun.font.bold = True
        prun.font.color.rgb = RGBColor(40, 50, 60)
        add_page_number_field(prun)

        ofrun = fp.add_run(" of ")
        ofrun.font.name = "Calibri"
        ofrun.font.size = Pt(9.0)
        ofrun.font.color.rgb = RGBColor(120, 130, 140)

        totrun = fp.add_run()
        totrun.font.name = "Calibri"
        totrun.font.size = Pt(9.0)
        totrun.font.color.rgb = RGBColor(40, 50, 60)
        add_total_pages_field(totrun)

    # Base Styles Configuration
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11.5)
    normal_style.font.color.rgb = RGBColor(30, 30, 30)
    normal_style.paragraph_format.line_spacing = 1.3
    normal_style.paragraph_format.space_after = Pt(6)

    # -------------------------------------------------------------
    # 1. COVER PAGE
    # -------------------------------------------------------------
    print("  -> Assembling Academic Cover Page...")
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(36)
    p_inst.paragraph_format.space_after = Pt(6)
    r_inst = p_inst.add_run(PRELIMINARY_DATA["institution"].upper())
    r_inst.font.name = "Arial"
    r_inst.font.size = Pt(13)
    r_inst.font.bold = True
    r_inst.font.color.rgb = RGBColor(30, 58, 138)

    p_univ = doc.add_paragraph()
    p_univ.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_univ.paragraph_format.space_after = Pt(40)
    r_univ = p_univ.add_run(PRELIMINARY_DATA["university"].upper())
    r_univ.font.name = "Arial"
    r_univ.font.size = Pt(11)
    r_univ.font.color.rgb = RGBColor(75, 85, 99)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(12)
    r_title = p_title.add_run("VARSA SHIELD AI")
    r_title.font.name = "Arial"
    r_title.font.size = Pt(28)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(15, 23, 42)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(36)
    r_sub = p_sub.add_run("Intelligent Copyright Protection & Digital Evidence Analysis System\n"
                          "A Multi-Modal Forensic Detection & Cryptographic Vault Architecture")
    r_sub.font.name = "Arial"
    r_sub.font.size = Pt(13)
    r_sub.font.bold = True
    r_sub.font.color.rgb = RGBColor(14, 116, 144)

    p_rep = doc.add_paragraph()
    p_rep.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rep.paragraph_format.space_after = Pt(36)
    r_rep = p_rep.add_run(
        "A Comprehensive Project Documentation Report Submitted in Partial Fulfillment\n"
        f"of the Requirements for the Award of the Degree of\n"
        f"{PRELIMINARY_DATA['degree'].upper()}\n"
        f"Academic Year: {PRELIMINARY_DATA['academic_year']}"
    )
    r_rep.font.name = "Times New Roman"
    r_rep.font.size = Pt(12)
    r_rep.font.italic = True

    # Candidate and Guide Table
    tbl_cover = doc.add_table(rows=1, cols=2)
    tbl_cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_cover.autofit = False
    for col in tbl_cover.columns:
        col.width = Inches(3.2)

    c00 = tbl_cover.cell(0, 0)
    c00.paragraphs[0].add_run("SUBMITTED BY:").bold = True
    c00.paragraphs[0].runs[0].font.size = Pt(10)
    c00.paragraphs[0].runs[0].font.color.rgb = RGBColor(75, 85, 99)
    p00 = c00.add_paragraph()
    r00 = p00.add_run("AMAN ROMAN\nUniversity Reg. No: BCA-2023-8841\nFinal Year BCA Candidate")
    r00.font.bold = True
    r00.font.size = Pt(11)

    c01 = tbl_cover.cell(0, 1)
    c01.paragraphs[0].add_run("UNDER THE GUIDANCE OF:").bold = True
    c01.paragraphs[0].runs[0].font.size = Pt(10)
    c01.paragraphs[0].runs[0].font.color.rgb = RGBColor(75, 85, 99)
    p01 = c01.add_paragraph()
    r01 = p01.add_run(f"{PRELIMINARY_DATA['guide']}\n{PRELIMINARY_DATA['guide_designation']}\nDepartment of Computer Science")
    r01.font.bold = True
    r01.font.size = Pt(11)

    doc.add_page_break()

    # -------------------------------------------------------------
    # 2. CERTIFICATE OF APPROVAL
    # -------------------------------------------------------------
    print("  -> Adding Certificate...")
    p_cert_h = doc.add_paragraph()
    p_cert_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cert_h.paragraph_format.space_before = Pt(18)
    p_cert_h.paragraph_format.space_after = Pt(24)
    r_cert_h = p_cert_h.add_run("CERTIFICATE OF APPROVAL")
    r_cert_h.font.name = "Arial"
    r_cert_h.font.size = Pt(18)
    r_cert_h.font.bold = True
    r_cert_h.font.color.rgb = RGBColor(30, 58, 138)

    p_cert_b = doc.add_paragraph(PRELIMINARY_DATA["certificate"])
    p_cert_b.paragraph_format.line_spacing = 1.35
    p_cert_b.paragraph_format.space_after = Pt(40)

    # Signature blocks
    tbl_sig = doc.add_table(rows=2, cols=3)
    tbl_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    for col in tbl_sig.columns:
        col.width = Inches(2.1)
    
    tbl_sig.cell(0, 0).paragraphs[0].add_run("_____________________\nProject Guide\n(Dr. S. K. Raman)").font.size = Pt(10.5)
    tbl_sig.cell(0, 1).paragraphs[0].add_run("_____________________\nHead of Department\n(Computer Science)").font.size = Pt(10.5)
    tbl_sig.cell(0, 2).paragraphs[0].add_run("_____________________\nPrincipal / Dean\nAcademic Affairs").font.size = Pt(10.5)

    tbl_sig.cell(1, 0).paragraphs[0].add_run("\n\n_____________________\nInternal Examiner").font.size = Pt(10.5)
    tbl_sig.cell(1, 2).paragraphs[0].add_run("\n\n_____________________\nExternal Examiner").font.size = Pt(10.5)

    doc.add_page_break()

    # -------------------------------------------------------------
    # 3. DECLARATION
    # -------------------------------------------------------------
    print("  -> Adding Declaration...")
    p_dec_h = doc.add_paragraph()
    p_dec_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dec_h.paragraph_format.space_before = Pt(18)
    p_dec_h.paragraph_format.space_after = Pt(24)
    r_dec_h = p_dec_h.add_run("DECLARATION")
    r_dec_h.font.name = "Arial"
    r_dec_h.font.size = Pt(18)
    r_dec_h.font.bold = True
    r_dec_h.font.color.rgb = RGBColor(30, 58, 138)

    p_dec_b = doc.add_paragraph(PRELIMINARY_DATA["declaration"])
    p_dec_b.paragraph_format.line_spacing = 1.35
    p_dec_b.paragraph_format.space_after = Pt(50)

    p_dec_sig = doc.add_paragraph()
    p_dec_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_dec_sig = p_dec_sig.add_run(
        "Aman Roman\n"
        "Register No: BCA-2023-8841\n"
        "Department of Computer Science & IT\n"
        "Date: November 10, 2026"
    )
    r_dec_sig.font.size = Pt(11)
    r_dec_sig.font.bold = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # 4. ACKNOWLEDGEMENTS
    # -------------------------------------------------------------
    print("  -> Adding Acknowledgement...")
    p_ack_h = doc.add_paragraph()
    p_ack_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ack_h.paragraph_format.space_before = Pt(18)
    p_ack_h.paragraph_format.space_after = Pt(24)
    r_ack_h = p_ack_h.add_run("ACKNOWLEDGEMENTS")
    r_ack_h.font.name = "Arial"
    r_ack_h.font.size = Pt(18)
    r_ack_h.font.bold = True
    r_ack_h.font.color.rgb = RGBColor(30, 58, 138)

    p_ack_b = doc.add_paragraph(PRELIMINARY_DATA["acknowledgements"])
    p_ack_b.paragraph_format.line_spacing = 1.35

    doc.add_page_break()

    # -------------------------------------------------------------
    # 5. ABSTRACT
    # -------------------------------------------------------------
    print("  -> Adding Abstract...")
    p_abs_h = doc.add_paragraph()
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_h.paragraph_format.space_before = Pt(18)
    p_abs_h.paragraph_format.space_after = Pt(24)
    r_abs_h = p_abs_h.add_run("ABSTRACT")
    r_abs_h.font.name = "Arial"
    r_abs_h.font.size = Pt(18)
    r_abs_h.font.bold = True
    r_abs_h.font.color.rgb = RGBColor(30, 58, 138)

    p_abs_b = doc.add_paragraph(PRELIMINARY_DATA["abstract"])
    p_abs_b.paragraph_format.line_spacing = 1.35
    p_abs_b.paragraph_format.space_after = Pt(18)

    p_kw = doc.add_paragraph()
    p_kw.add_run("Keywords: ").bold = True
    p_kw.add_run(
        "Digital Copyright Protection, Multi-Modal Forensics, Sublinear TF-IDF, k-Shingling, "
        "Jaccard Containment, 2D-DCT Perceptual Hashing (pHash), ORB Feature Keypoints, "
        "Digital Evidence Vault, Ed25519 Digital Signatures, RFC 8785 Canonical Manifest, Python Flask, SQLite."
    ).italic = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # 6. TABLE OF CONTENTS
    # -------------------------------------------------------------
    print("  -> Adding Table of Contents...")
    p_toc_h = doc.add_paragraph()
    p_toc_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_h.paragraph_format.space_before = Pt(18)
    p_toc_h.paragraph_format.space_after = Pt(20)
    r_toc_h = p_toc_h.add_run("TABLE OF CONTENTS")
    r_toc_h.font.name = "Arial"
    r_toc_h.font.size = Pt(18)
    r_toc_h.font.bold = True
    r_toc_h.font.color.rgb = RGBColor(30, 58, 138)

    toc_items = [
        ("Preliminary Pages", [
            ("Certificate of Approval", "ii"),
            ("Declaration of Originality", "iii"),
            ("Acknowledgements", "iv"),
            ("Abstract", "v"),
            ("List of Abbreviations", "vii"),
            ("List of Figures", "viii"),
            ("List of Tables", "ix")
        ]),
        ("Chapter 1: Introduction", [
            ("1.1 Background of the Study", "1"),
            ("1.2 Introduction to Copyright Protection", "2"),
            ("1.3 Problem Identification", "3"),
            ("1.4 Project Motivation", "5"),
            ("1.5 Project Objectives", "6"),
            ("1.6 Scope of the Project", "7"),
            ("1.7 Proposed Solution Overview", "8"),
            ("1.8 Importance of the Project", "9"),
            ("1.9 Limitations of the System", "10")
        ]),
        ("Chapter 2: Literature Review", [
            ("2.1 Review of Existing Copyright Protection Systems", "12"),
            ("2.2 Traditional Copyright Detection Approaches", "13"),
            ("2.3 AI and Modern Machine Learning in Copyright Detection", "15"),
            ("2.4 Text Similarity Techniques", "17"),
            ("2.5 Image Similarity Techniques", "19"),
            ("2.6 Comparative Analysis of Existing Systems", "21"),
            ("2.7 Identified Research and Engineering Gaps", "23"),
            ("2.8 Proposed Improvements in VARSA Shield AI", "24")
        ]),
        ("Chapter 3: Existing and Proposed System", [
            ("3.1 Analysis of the Existing System", "26"),
            ("3.2 Disadvantages and Vulnerabilities of the Existing System", "27"),
            ("3.3 Proposed System Architecture (VARSA Shield AI)", "28"),
            ("3.4 Key Advantages of the Proposed System", "30"),
            ("3.5 Functional Requirements", "31"),
            ("3.6 Non-Functional Requirements", "33"),
            ("3.7 User Requirements and Operational Roles", "35"),
            ("3.8 System Boundaries and Limitations", "36")
        ]),
        ("Chapter 4: Feasibility Study", [
            ("4.1 Technical Feasibility", "38"),
            ("4.2 Economic Feasibility", "40"),
            ("4.3 Operational Feasibility", "42"),
            ("4.4 Schedule and Milestone Feasibility", "43"),
            ("4.5 Legal and Ethical Considerations", "44")
        ]),
        ("Chapter 5: Software Requirements Specification (SRS)", [
            ("5.1 Purpose of the SRS Document", "46"),
            ("5.2 Scope of the Software Product", "46"),
            ("5.3 Overall Description and System Perspective", "47"),
            ("5.4 Detailed Functional Requirements Specifications", "48"),
            ("5.5 Non-Functional Requirements Specification", "50"),
            ("5.6 Hardware Requirements", "52"),
            ("5.7 Software Requirements", "53"),
            ("5.8 User Roles and Characteristics", "54"),
            ("5.9 External Interface Requirements", "55"),
            ("5.10 System Constraints and Design Assumptions", "56")
        ]),
        ("Chapter 6: System Analysis and Design", [
            ("6.1 System Architectural Overview", "58"),
            ("6.2 High-Level Architecture Diagram", "59"),
            ("6.3 Low-Level Modular Architecture", "61"),
            ("6.4 Data Flow Diagrams (DFD Level 0, 1, 2)", "62"),
            ("6.5 Use Case Modeling", "65"),
            ("6.6 Activity Diagrams", "67"),
            ("6.7 Sequence Diagrams", "69"),
            ("6.8 UML Class Diagram", "71"),
            ("6.9 Component and Deployment Diagrams", "72")
        ]),
        ("Chapter 7: Database Design", [
            ("7.1 Database Architectural Overview & SQLite Rationale", "74"),
            ("7.2 Entity-Relationship (ER) Diagram", "75"),
            ("7.3 Database Data Dictionary (10 Tables)", "77"),
            ("7.4 Database Security and Integrity Protection", "81")
        ]),
        ("Chapter 8: User Interface Design", [
            ("8.1 UI Design Philosophy and Visual Language", "83"),
            ("8.2 Public Landing Page Interface", "84"),
            ("8.3 Authentication Interfaces", "85"),
            ("8.4 Forensic Command Dashboard", "86"),
            ("8.5 Detection Workspaces (Text and Image)", "87"),
            ("8.6 Live Analysis Progress Interface", "88"),
            ("8.7 Forensic Results & Side-by-Side Diff Interface", "89"),
            ("8.8 Cryptographic Evidence Vault Interface", "90"),
            ("8.9 System Administration & Backup Interface", "91"),
            ("8.10 Responsive Mobile Layout and Accessibility", "92")
        ]),
        ("Chapter 9: System Implementation", [
            ("9.1 Development Environment and Implementation Stack", "94"),
            ("9.2 Application Factory and Extension Initialization", "95"),
            ("9.3 Database Persistence and SQLAlchemy Models Implementation", "97"),
            ("9.4 Text Ingestion and Document Parsing Implementation", "99"),
            ("9.5 Text Similarity Engine Implementation", "101"),
            ("9.6 Image Similarity Engine Implementation", "103"),
            ("9.7 Asynchronous 7-Stage Pipeline Orchestration", "105"),
            ("9.8 Cryptographic Evidence Vault Implementation", "107"),
            ("9.9 Courtroom-Grade PDF Report Generation Implementation", "109")
        ]),
        ("Chapter 10: AI and Copyright Detection Methodology", [
            ("10.1 Theoretical Foundations of AI-Assisted Copyright Analysis", "111"),
            ("10.2 Text Preprocessing and Tokenization Pipeline", "112"),
            ("10.3 Sublinear TF-IDF Vectorization and Cosine Similarity", "113"),
            ("10.4 Lexical Shingling and Jaccard Containment", "115"),
            ("10.5 Visual Perceptual Hashing (pHash, dHash, and aHash)", "117"),
            ("10.6 Color Histogram Correlation and ORB Feature Matching", "119"),
            ("10.7 Composite Calibration and Risk Score Categorization", "121"),
            ("10.8 Evaluation Metrics and Error Analysis", "123")
        ]),
        ("Chapter 11: Digital Evidence Management", [
            ("11.1 Principles of Digital Forensics and Evidence Integrity", "125"),
            ("11.2 Evidence Collection and Ingestion Isolation", "126"),
            ("11.3 Cryptographic Hash-Based Integrity Verification", "127"),
            ("11.4 Asymmetric Digital Signatures (Ed25519) and Canonical Manifests", "128"),
            ("11.5 Chain of Custody and Audit Trail Maintenance", "129"),
            ("11.6 Forensic & Legal Limitations of the Evidence Module", "130")
        ]),
        ("Chapter 12: Security and Privacy", [
            ("12.1 Threat Modeling and Security Architecture", "132"),
            ("12.2 Authentication Security and Password Protection", "133"),
            ("12.3 Session Management and CSRF Defense", "134"),
            ("12.4 Input Validation and File Upload Hardening", "135"),
            ("12.5 Role-Based Access Control and Object Ownership", "136"),
            ("12.6 Data Privacy and GDPR Article 17 Erasure", "137")
        ]),
        ("Chapter 13: Software Testing", [
            ("13.1 Testing Objectives and Quality Assurance Strategy", "139"),
            ("13.2 Unit and Integration Testing Strategy", "140"),
            ("13.3 Formal Test Cases Specification", "141"),
            ("13.4 Actual Executed Test Suite Results (6 Auth + 3 Engine Tests)", "143"),
            ("13.5 Bug Reports and Defect Resolution Tracking", "145")
        ]),
        ("Chapter 14: Results and Discussion", [
            ("14.1 System Output Analysis", "147"),
            ("14.2 Text Detection Experimental Results", "147"),
            ("14.3 Image Detection Experimental Results", "149"),
            ("14.4 Evidence Vault and Integrity Verification Output", "150"),
            ("14.5 Performance and Execution Latency Benchmarking", "151"),
            ("14.6 Analytical Discussion and Comparative Strengths", "152")
        ]),
        ("Chapter 15: Project Management", [
            ("15.1 Software Development Life Cycle (SDLC) Methodology", "154"),
            ("15.2 Work Breakdown Structure (WBS)", "155"),
            ("15.3 Gantt Chart and Schedule Tracking", "157"),
            ("15.4 Risk Management and Mitigation Strategies", "158")
        ]),
        ("Chapter 16: Conclusion and Future Enhancements", [
            ("16.1 Project Summary and Concluding Synthesis", "160"),
            ("16.2 Key Architectural Achievements", "161"),
            ("16.3 Identified System Limitations", "162"),
            ("16.4 Future Enhancements and Roadmap", "163")
        ]),
        ("Chapter 17: References and Appendices", [
            ("17.1 Academic and Scientific References", "165"),
            ("17.2 Technical Documentation and Software Libraries", "167"),
            ("17.3 Appendix A: User Manual and Operational Walkthrough", "168"),
            ("17.4 Appendix B: Administrator Installation and Deployment Guide", "170"),
            ("17.5 Appendix C: Key Architectural Source Code References", "172"),
            ("17.6 Appendix D: Sample Forensic Analysis Dossier & Case Studies", "175")
        ])
    ]

    for chap_title, subsections in toc_items:
        p_c = doc.add_paragraph()
        p_c.paragraph_format.space_before = Pt(8)
        p_c.paragraph_format.space_after = Pt(2)
        r_c = p_c.add_run(chap_title)
        r_c.font.bold = True
        r_c.font.size = Pt(11)
        r_c.font.color.rgb = RGBColor(30, 58, 138)

        for sub_name, pg in subsections:
            p_s = doc.add_paragraph()
            p_s.paragraph_format.left_indent = Inches(0.25)
            p_s.paragraph_format.space_after = Pt(1)
            p_s.add_run(f"{sub_name} ").font.size = Pt(10)
            p_s.add_run("." * (70 - len(sub_name))).font.color.rgb = RGBColor(180, 180, 180)
            p_s.add_run(f" {pg}").bold = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # 7. LIST OF FIGURES
    # -------------------------------------------------------------
    print("  -> Adding List of Figures...")
    p_fig_h = doc.add_paragraph()
    p_fig_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig_h.paragraph_format.space_before = Pt(18)
    p_fig_h.paragraph_format.space_after = Pt(20)
    r_fig_h = p_fig_h.add_run("LIST OF FIGURES")
    r_fig_h.font.name = "Arial"
    r_fig_h.font.size = Pt(18)
    r_fig_h.font.bold = True
    r_fig_h.font.color.rgb = RGBColor(30, 58, 138)

    for f_id, f_desc, f_pg in LIST_OF_FIGURES:
        p_fl = doc.add_paragraph()
        p_fl.paragraph_format.space_after = Pt(3)
        r_fid = p_fl.add_run(f"{f_id}: ")
        r_fid.bold = True
        r_fid.font.size = Pt(10)
        p_fl.add_run(f"{f_desc} ").font.size = Pt(10)
        dots_count = max(5, 75 - len(f_id) - len(f_desc))
        p_fl.add_run("." * dots_count).font.color.rgb = RGBColor(180, 180, 180)
        p_fl.add_run(f" {f_pg}").bold = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # 8. LIST OF TABLES
    # -------------------------------------------------------------
    print("  -> Adding List of Tables...")
    p_tbl_h = doc.add_paragraph()
    p_tbl_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tbl_h.paragraph_format.space_before = Pt(18)
    p_tbl_h.paragraph_format.space_after = Pt(20)
    r_tbl_h = p_tbl_h.add_run("LIST OF TABLES")
    r_tbl_h.font.name = "Arial"
    r_tbl_h.font.size = Pt(18)
    r_tbl_h.font.bold = True
    r_tbl_h.font.color.rgb = RGBColor(30, 58, 138)

    for t_id, t_desc, t_pg in LIST_OF_TABLES:
        p_tl = doc.add_paragraph()
        p_tl.paragraph_format.space_after = Pt(3)
        r_tid = p_tl.add_run(f"{t_id}: ")
        r_tid.bold = True
        r_tid.font.size = Pt(10)
        p_tl.add_run(f"{t_desc} ").font.size = Pt(10)
        dots_count = max(5, 75 - len(t_id) - len(t_desc))
        p_tl.add_run("." * dots_count).font.color.rgb = RGBColor(180, 180, 180)
        p_tl.add_run(f" {t_pg}").bold = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # 9. LIST OF ABBREVIATIONS
    # -------------------------------------------------------------
    print("  -> Adding List of Abbreviations...")
    p_abb_h = doc.add_paragraph()
    p_abb_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abb_h.paragraph_format.space_before = Pt(18)
    p_abb_h.paragraph_format.space_after = Pt(20)
    r_abb_h = p_abb_h.add_run("LIST OF ABBREVIATIONS")
    r_abb_h.font.name = "Arial"
    r_abb_h.font.size = Pt(18)
    r_abb_h.font.bold = True
    r_abb_h.font.color.rgb = RGBColor(30, 58, 138)

    tbl_abb = doc.add_table(rows=1, cols=2)
    tbl_abb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_abb.autofit = False
    tbl_abb.columns[0].width = Inches(1.8)
    tbl_abb.columns[1].width = Inches(4.7)

    hdr = tbl_abb.rows[0]
    set_cell_background(hdr.cells[0], "1E3A8A")
    set_cell_background(hdr.cells[1], "1E3A8A")
    hdr.cells[0].paragraphs[0].add_run("Abbreviation").bold = True
    hdr.cells[0].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    hdr.cells[1].paragraphs[0].add_run("Full Expansion / Terminology").bold = True
    hdr.cells[1].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)

    for idx, (abbr, expansion) in enumerate(ABBREVIATIONS):
        row = tbl_abb.add_row()
        fill = "F9FAFB" if idx % 2 == 1 else "FFFFFF"
        set_cell_background(row.cells[0], fill)
        set_cell_background(row.cells[1], fill)
        set_cell_margins(row.cells[0], 60, 60, 100, 100)
        set_cell_margins(row.cells[1], 60, 60, 100, 100)

        p0 = row.cells[0].paragraphs[0]
        r0 = p0.add_run(abbr)
        r0.bold = True
        r0.font.size = Pt(10)
        r0.font.color.rgb = RGBColor(14, 116, 144)

        p1 = row.cells[1].paragraphs[0]
        r1 = p1.add_run(expansion)
        r1.font.size = Pt(10)

    doc.add_page_break()

    # -------------------------------------------------------------
    # 10. CHAPTER RENDERER HELPER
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
        print(f"  -> Building Chapter {c_num}: {c_title}...")

        # Chapter Banner
        p_c_num = doc.add_paragraph()
        p_c_num.paragraph_format.space_before = Pt(28)
        p_c_num.paragraph_format.space_after = Pt(4)
        r_c_num = p_c_num.add_run(f"CHAPTER {c_num}")
        r_c_num.font.name = "Arial"
        r_c_num.font.size = Pt(14)
        r_c_num.font.bold = True
        r_c_num.font.color.rgb = RGBColor(14, 116, 144)

        p_c_title = doc.add_paragraph()
        p_c_title.paragraph_format.space_after = Pt(24)
        r_c_title = p_c_title.add_run(c_title)
        r_c_title.font.name = "Arial"
        r_c_title.font.size = Pt(22)
        r_c_title.font.bold = True
        r_c_title.font.color.rgb = RGBColor(15, 23, 42)

        # Process each section
        for sec in chap["sections"]:
            s_num = sec["num"]
            s_head = sec["heading"]
            s_body = sec["body"]

            # Section Heading
            p_s_head = doc.add_paragraph()
            p_s_head.paragraph_format.space_before = Pt(14)
            p_s_head.paragraph_format.space_after = Pt(6)
            p_s_head.paragraph_format.keep_with_next = True
            r_s_head = p_s_head.add_run(f"{s_num}  {s_head}")
            r_s_head.font.name = "Arial"
            r_s_head.font.size = Pt(13)
            r_s_head.font.bold = True
            r_s_head.font.color.rgb = RGBColor(30, 58, 138)

            # Body Paragraphs
            body_paragraphs = s_body.split("\n\n")
            for bp in body_paragraphs:
                p_b = doc.add_paragraph(bp)
                p_b.paragraph_format.line_spacing = 1.3
                p_b.paragraph_format.space_after = Pt(6)

            # Optional Table
            if "table" in sec:
                t_info = sec["table"]
                doc.add_paragraph()
                p_cap = doc.add_paragraph()
                p_cap.paragraph_format.space_before = Pt(8)
                p_cap.paragraph_format.space_after = Pt(4)
                r_cap = p_cap.add_run(t_info["caption"])
                r_cap.font.name = "Arial"
                r_cap.font.size = Pt(10)
                r_cap.font.bold = True
                r_cap.font.color.rgb = RGBColor(30, 58, 138)

                col_count = len(t_info["headers"])
                tbl = doc.add_table(rows=1, cols=col_count)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl.autofit = False

                # Format header
                hdr_row = tbl.rows[0]
                for c_idx, h_text in enumerate(t_info["headers"]):
                    set_cell_background(hdr_row.cells[c_idx], "1E3A8A")
                    set_cell_margins(hdr_row.cells[c_idx], 80, 80, 100, 100)
                    ph = hdr_row.cells[c_idx].paragraphs[0]
                    rh = ph.add_run(h_text)
                    rh.bold = True
                    rh.font.name = "Arial"
                    rh.font.size = Pt(9.5)
                    rh.font.color.rgb = RGBColor(255, 255, 255)

                # Format rows
                for r_idx, r_data in enumerate(t_info["rows"]):
                    row = tbl.add_row()
                    fill = "F9FAFB" if r_idx % 2 == 1 else "FFFFFF"
                    for c_idx, cell_value in enumerate(r_data):
                        cell = row.cells[c_idx]
                        set_cell_background(cell, fill)
                        set_cell_margins(cell, 60, 60, 80, 80)
                        pr = cell.paragraphs[0]
                        rr = pr.add_run(str(cell_value))
                        rr.font.name = "Calibri"
                        rr.font.size = Pt(9.0)

                doc.add_paragraph()

            # Optional Code Listing
            if "code" in sec:
                c_info = sec["code"]
                p_code_cap = doc.add_paragraph()
                p_code_cap.paragraph_format.space_before = Pt(8)
                p_code_cap.paragraph_format.space_after = Pt(4)
                r_code_cap = p_code_cap.add_run(c_info["caption"])
                r_code_cap.font.name = "Arial"
                r_code_cap.font.size = Pt(10)
                r_code_cap.font.bold = True
                r_code_cap.font.color.rgb = RGBColor(14, 116, 144)

                tbl_code = doc.add_table(rows=1, cols=1)
                tbl_code.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl_code.autofit = False
                tbl_code.columns[0].width = Inches(6.5)
                c_cell = tbl_code.cell(0, 0)
                set_cell_background(c_cell, "0F172A")
                set_cell_margins(c_cell, 100, 100, 140, 140)

                p_cblock = c_cell.paragraphs[0]
                r_cblock = p_cblock.add_run(c_info["code"])
                r_cblock.font.name = "Consolas"
                r_cblock.font.size = Pt(8.5)
                r_cblock.font.color.rgb = RGBColor(226, 232, 240)

                doc.add_paragraph()

            # Optional Diagram / Figure
            if "figure" in sec:
                f_info = sec["figure"]
                p_fig_cap = doc.add_paragraph()
                p_fig_cap.paragraph_format.space_before = Pt(10)
                p_fig_cap.paragraph_format.space_after = Pt(4)
                r_fig_cap = p_fig_cap.add_run(f_info["caption"])
                r_fig_cap.font.name = "Arial"
                r_fig_cap.font.size = Pt(10)
                r_fig_cap.font.bold = True
                r_fig_cap.font.color.rgb = RGBColor(15, 23, 42)

                tbl_fig = doc.add_table(rows=1, cols=1)
                tbl_fig.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl_fig.autofit = False
                tbl_fig.columns[0].width = Inches(6.5)
                f_cell = tbl_fig.cell(0, 0)
                set_cell_background(f_cell, "F8FAFC")
                set_cell_margins(f_cell, 120, 120, 140, 140)

                p_fblock = f_cell.paragraphs[0]
                r_fblock = p_fblock.add_run(f_info["diagram"])
                r_fblock.font.name = "Consolas"
                r_fblock.font.size = Pt(7.5)
                r_fblock.font.color.rgb = RGBColor(30, 41, 59)

                doc.add_paragraph()

        # Page break after every chapter
        doc.add_page_break()

    print(f"[*] Saving complete DOCX documentation to: {output_path}")
    doc.save(output_path)
    print(f"[✓] DOCX generation complete! Output file size: {os.path.getsize(output_path):,} bytes.")


if __name__ == "__main__":
    out_dir = Path(r"c:\Users\aman roman\OneDrive\Desktop\what")
    out_file = out_dir / "VARSA_Shield_AI_Complete_Documentation.docx"
    build_docx_documentation(str(out_file))
