"""
VARSA Shield AI — Documentation Generator Content Module (Chapters 5 to 8)
Chapter 5: Software Requirements Specification (SRS)
Chapter 6: System Analysis and Design
Chapter 7: Database Design
Chapter 8: User Interface Design
"""

CH05_CONTENT = {
    "chapter_number": "5",
    "title": "Software Requirements Specification (SRS)",
    "sections": [
        {
            "num": "5.1",
            "heading": "Purpose of the SRS Document",
            "body": (
                "The primary purpose of this Software Requirements Specification (SRS) document is to delineate a rigorous, unambiguous, "
                "and comprehensive specification of the functional, non-functional, interface, and behavioral requirements for VARSA Shield AI "
                "(Intelligent Copyright Protection & Digital Evidence Analysis System). Formulated in strict conformance with the IEEE Std 830-1998 "
                "Recommended Practice for Software Requirements Specifications, this document establishes the formal engineering contract between "
                "system stakeholders, academic evaluators, and software engineers.\n\n"
                "It serves as the definitive reference baseline for architectural validation, implementation verification, software testing "
                "traceability, and post-deployment maintenance."
            )
        },
        {
            "num": "5.2",
            "heading": "Scope of the Software Product",
            "body": (
                "VARSA Shield AI is an autonomous, standalone, multi-modal digital copyright intelligence and cryptographic evidence management "
                "system. The product is designed to execute on local workstation environments and campus intranet networks, eliminating external "
                "cloud dependencies. The core software scope encompasses:\n"
                "1. Multi-format text ingestion (.txt, .md, .py, .pdf, .docx) and visual raster image ingestion (.png, .jpg, .bmp, .webp).\n"
                "2. Multi-algorithm text similarity analysis combining sublinear TF-IDF vectorization, cosine similarity, k-shingle Jaccard "
                "containment, and Ratcliff-Obershelp sequence alignment.\n"
                "3. Multi-algorithmic visual similarity analysis combining 2D-DCT Perceptual Hashing (pHash), Gradient Difference Hashing (dHash), "
                "Average Hashing (aHash), HSV color histogram correlation, and ORB keypoint feature matching.\n"
                "4. Non-blocking asynchronous 7-stage pipeline orchestration with real-time JSON status polling.\n"
                "5. Cryptographic evidence vaulting featuring bit-level SHA-256 verification, RFC 8785 canonical JSON manifests, and Ed25519 digital "
                "signatures.\n"
                "6. Human-in-the-loop manual review console and automated PDF forensic dossier generation with embedded verification QR codes.\n"
                "7. SQLite persistence with ACID compliance, role-based access control, and hot online backups."
            )
        },
        {
            "num": "5.3",
            "heading": "Overall Description and System Perspective",
            "body": (
                "VARSA Shield AI operates as a self-contained, three-tier web application adhering to the Model-View-Controller (MVC) architectural "
                "pattern. It is completely independent of external proprietary software suites or SaaS cloud providers. The three architectural tiers comprise:\n\n"
                "- Presentation Tier: Responsive web client rendering HTML5, CSS3, and vanilla JavaScript in modern browsers (Chrome, Firefox, "
                "Edge, Safari).\n"
                "- Application Logic Tier: Python 3.10+ WSGI application running Flask 3.0, modular blueprints, Scikit-Learn NLP algorithms, OpenCV "
                "computer vision routines, ReportLab PDF rendering, and cryptographic hashing utilities.\n"
                "- Data Persistence Tier: Relational SQLite database engine (`varsa_shield.db`) accessed via SQLAlchemy ORM, coupled with a structured "
                "local file repository hierarchy (`storage/uploads/`, `storage/references/`, `storage/evidence/`, `storage/reports/`, `storage/backups/`)."
            )
        },
        {
            "num": "5.4",
            "heading": "Detailed Functional Requirements Specifications",
            "body": (
                "The functional requirements of VARSA Shield AI are formally enumerated, categorized, and detailed in Table 5.1."
            ),
            "table": {
                "caption": "Table 5.1: Formal Software Functional Requirements Specification Matrix",
                "headers": ["Requirement ID", "Module", "Description", "Inputs", "Processing Rules", "Expected Output"],
                "rows": [
                    ["SRS-FR-01", "Auth", "User Registration", "Name, Email, Password, Confirm Password, Terms", "Validate email format, check uniqueness, enforce >=8 char password, hash via PBKDF2:SHA256, create User record, emit welcome alert.", "Redirect to Login with confirmation flash."],
                    ["SRS-FR-02", "Auth", "User Authentication", "Email, Password, Remember Me checkbox", "Rate-limit check (10/min), verify user existence and active status, verify password hash, initialize Flask-Login session, record AuditLog.", "Redirect to Dashboard; set HTTPOnly session cookie."],
                    ["SRS-FR-03", "Ingest", "Text Input Ingestion", "Pasted text or file (.txt, .pdf, .docx)", "Sanitize input, validate magic byte signature, extract text stream, calculate SHA-256, word count, char count, persist Detection record.", "Create Detection & pending AnalysisJob; redirect to Analysis view."],
                    ["SRS-FR-04", "Ingest", "Image Input Ingestion", "Raster image (.png, .jpg, .bmp, .webp)", "Verify 50MB ceiling, validate image magic bytes, generate thumbnail, extract dimensions/format, save to uploads, persist Detection record.", "Create Detection & pending AnalysisJob; redirect to Analysis view."],
                    ["SRS-FR-05", "Pipeline", "7-Stage Background Execution", "AnalysisJob ID, sensitivity threshold", "Spawn daemon thread; execute 7 stages: Validation -> Extraction -> Fingerprinting -> Comparison -> Matching -> Summary -> Evidence/Report.", "Job status 'completed', progress 100%, update Detection score."],
                    ["SRS-FR-06", "Similarity", "Text Similarity Computation", "Target text, Reference repository items", "Compute sublinear TF-IDF cosine, k-shingle Jaccard ($k=4$), paragraph SequenceMatcher; compute weighted composite score; extract matching excerpts.", "List of DetectionMatch records with similarity percentage and excerpts."],
                    ["SRS-FR-07", "Similarity", "Image Similarity Computation", "Target image, Reference repository items", "Compute 2D-DCT pHash, dHash, aHash, HSV histogram correlation, ORB keypoints; evaluate Hamming distance; calculate composite visual score.", "List of DetectionMatch records with score, Hamming distance, match type."],
                    ["SRS-FR-08", "Evidence", "Cryptographic Evidence Sealing", "Completed Detection, matched Reference", "Copy target file to evidence vault, compute SHA-256 digest, build RFC 8785 canonical JSON manifest, apply Ed25519 signature, log creation.", "Create EvidenceRecord with 'preserved' status and access log."],
                    ["SRS-FR-09", "Evidence", "Evidence Integrity Verification", "EvidenceRecord ID", "Re-read physical file from disk, calculate chunked SHA-256, compare with recorded hash, update last_verified_at, log audit trail.", "Return verification status (Pass/Fail) and match details."],
                    ["SRS-FR-10", "Review", "Human-in-the-Loop Adjudication", "Match ID, Decision ('confirmed'/'dismissed'), Notes", "Verify investigator ownership, update DetectionMatch review_status, persist ManualReview record with reviewer ID and timestamp.", "Updated match status pill, persist audit log entry."],
                    ["SRS-FR-11", "Report", "Forensic PDF Dossier Export", "Detection ID, User ID", "Construct ReportLab document, render branding, embed verification QR code, output risk classification banner, format diff excerpts and legal disclaimer.", "Generated PDF file stored in storage/reports/; create Report record."],
                    ["SRS-FR-12", "Reference", "Reference Catalog Management", "Admin file upload, creator, license, URL", "Extract text/compute perceptual hashes, compute SHA-256, persist ReferenceContent record, index for comparison queries.", "Active reference asset available for all future scans."],
                    ["SRS-FR-13", "Admin", "User Lifecycle Management", "Target User ID", "Admin authorization check, toggle is_active boolean, invalidate existing sessions if deactivated, record audit log.", "User status updated; deactivated users blocked at login."],
                    ["SRS-FR-14", "Admin", "SQLite Hot Online Backup", "Admin user trigger, optional backup note", "Invoke SQLite Online Backup API, snapshot live DB to storage/backups/, compute backup SHA-256, write companion metadata JSON.", "New timestamped .sqlite3 snapshot and metadata file created."],
                    ["SRS-FR-15", "Profile", "GDPR Article 17 Data Erasure", "User password, confirmation phrase 'DELETE MY ACCOUNT'", "Verify credentials, cascade delete user detections, jobs, evidence files, access logs, and user account from database.", "Session terminated; user redirected to landing page."]
                ]
            }
        },
        {
            "num": "5.5",
            "heading": "Non-Functional Requirements Specification",
            "body": (
                "The non-functional requirements govern the architectural quality, runtime behavior, and constraints of the platform:\n\n"
                "1. Performance Requirements:\n"
                "- Text analysis of typical documents (1 to 50 pages) shall complete in less than 3.0 seconds.\n"
                "- Visual perceptual hashing and feature matching shall execute in less than 4.0 seconds for images up to 4K resolution.\n"
                "- Live status polling endpoint (`/analysis/api/status/<id>`) shall respond in under 50 milliseconds.\n"
                "- PDF dossier generation via ReportLab shall take no longer than 2.0 seconds.\n\n"
                "2. Reliability & Availability Requirements:\n"
                "- The system shall provide 99.9% uptime in local workstation and intranet deployment scenarios.\n"
                "- All relational database modifications shall adhere strictly to ACID properties, rolling back state upon any unhandled exception.\n"
                "- Threaded analysis background workers shall encapsulate job errors, logging failure states without crashing the main web application process.\n\n"
                "3. Security Requirements:\n"
                "- Passwords shall never be stored in plaintext. Hashing shall use PBKDF2 with HMAC-SHA256 and a 16-byte cryptographically secure random salt.\n"
                "- Cross-Site Request Forgery (CSRF) tokens shall be validated on all state-mutating HTTP requests (POST, PUT, DELETE).\n"
                "- Rate limiting shall restrict login attempts to 10 per minute and general browsing requests to 200 per hour per IP address.\n"
                "- File uploads shall undergo strict extension whitelisting, magic-byte signature validation, and safe filename randomization to prevent directory traversal attacks.\n\n"
                "4. Usability & Accessibility Requirements:\n"
                "- The interface shall support WCAG 2.1 Level AA color contrast ratios using a modern dark aesthetic.\n"
                "- Visual indicators (color-coded badges, progress bars) shall be accompanied by unambiguous textual labels for screen reader compatibility.\n"
                "- Responsive layout shall render cleanly on screens ranging from 375px mobile viewports to 3840px 4K displays."
            )
        },
        {
            "num": "5.6",
            "heading": "Hardware Requirements",
            "body": (
                "VARSA Shield AI is specifically engineered to run on accessible commodity hardware without requiring expensive enterprise servers or GPUs:\n\n"
                "Minimum Hardware Configuration (Development & Single-User Testing):\n"
                "- Processor: Dual-Core 64-bit x86/x64 or ARM CPU (Intel Core i3 4th Gen, AMD Athlon, or Apple M1) running at 2.0 GHz or higher.\n"
                "- System Memory (RAM): 4.0 GB total system RAM (with at least 1.5 GB free for Python runtime and image buffers).\n"
                "- Storage: 2.0 GB free local storage space (SSD recommended for rapid database I/O and file hash operations).\n"
                "- Display: 1280 x 720 minimum display resolution.\n\n"
                "Recommended Hardware Configuration (Departmental Intranet Deployment):\n"
                "- Processor: Quad-Core 64-bit CPU (Intel Core i5/i7 8th Gen+, AMD Ryzen 5/7) running at 3.0 GHz or higher.\n"
                "- System Memory (RAM): 8.0 GB to 16.0 GB DDR4/DDR5 RAM.\n"
                "- Storage: 10.0 GB NVMe SSD storage space to accommodate large reference libraries and historical evidence vaults.\n"
                "- Network: 1 Gbps Local Area Network (LAN) interface for rapid multi-client access."
            )
        },
        {
            "num": "5.7",
            "heading": "Software Requirements",
            "body": (
                "The software execution stack comprises verified open-source runtimes and libraries:\n\n"
                "- Operating System: Microsoft Windows 10/11 (64-bit), Ubuntu Linux 20.04/22.04 LTS (64-bit), or macOS 12+ (Monterey, Ventura, Sonoma).\n"
                "- Runtime Environment: Python 3.10.x, 3.11.x, or 3.12.x (64-bit).\n"
                "- Web Application Framework: Flask 3.0.0+ with Werkzeug 3.0.0+ and Jinja2 3.1.0+.\n"
                "- Object-Relational Mapping (ORM): Flask-SQLAlchemy 3.1.0+ and SQLAlchemy 2.0.0+.\n"
                "- Database Engine: SQLite 3.35.0+ (bundled natively with standard Python distributions).\n"
                "- Security & Session Management: Flask-Login 0.6.3+, Flask-WTF 1.2.0+, Flask-Limiter 3.5.0+, cryptography 41.0.0+.\n"
                "- Scientific & NLP Libraries: scikit-learn 1.3.0+, numpy 1.24.0+, scipy 1.11.0+.\n"
                "- Computer Vision & Imaging: Pillow 10.0.0+, imagehash 4.3.0+, opencv-python-headless 4.8.0+.\n"
                "- Document Parsing & Extraction: python-docx 1.0.0+, PyMuPDF (fitz) 1.23.0+.\n"
                "- Reporting & PDF Generation: reportlab 4.0.0+, qrcode 7.4.0+.\n"
                "- Optical Character Recognition (Optional): Tesseract-OCR binary engine and pytesseract 0.3.10+.\n"
                "- Client Web Browser: Google Chrome 100+, Mozilla Firefox 100+, Microsoft Edge 100+, or Safari 15+."
            )
        },
        {
            "num": "5.8",
            "heading": "User Roles and Characteristics",
            "body": (
                "The software identifies three distinct human operational roles:\n\n"
                "1. Academic Investigator / Faculty Reviewer:\n"
                "- Profile: Academic professors, teaching assistants, or research guides evaluating student reports, code submissions, or project dissertations.\n"
                "- Technical Literacy: General computer proficiency; comfortable operating standard web browsers and uploading documents.\n"
                "- Responsibilities: Ingests student submissions, executes similarity scans, reviews side-by-side diffs, adjudicates false positives, and downloads certified forensic reports.\n\n"
                "2. System Administrator:\n"
                "- Profile: Departmental laboratory technician, systems engineer, or academic department head.\n"
                "- Technical Literacy: Advanced system administration knowledge; familiar with file permissions, server ports, and database backups.\n"
                "- Responsibilities: Supervises user accounts, updates reference repository assets, performs hot SQLite database backups, and audits system access logs.\n\n"
                "3. External Auditor / Disciplinary Board Member (Consumer Role):\n"
                "- Profile: Members of university academic integrity panels, patent attorneys, or independent arbiters.\n"
                "- Technical Literacy: Legal or administrative background; non-technical.\n"
                "- Responsibilities: Inspects generated PDF forensic dossiers, scans verification QR codes to confirm document integrity, and reviews cryptographic evidence manifests."
            )
        },
        {
            "num": "5.9",
            "heading": "External Interface Requirements",
            "body": (
                "External interfaces govern interaction with users, hardware, software, and network communications:\n\n"
                "- User Interfaces: Browser-rendered HTML5 graphical interface featuring responsive CSS grid/flexbox layouts, asynchronous AJAX data "
                "binding, dynamic DOM updates for progress tracking, and accessible modal dialogs.\n"
                "- Hardware Interfaces: Standard file system block I/O for reading uploaded files, writing evidence archives, and executing disk-based "
                "database transactions. No specialized proprietary hardware interfaces are required.\n"
                "- Software Interfaces: Interacts with the host operating system via Python's standard `os`, `pathlib`, `shutil`, `socket`, and `sqlite3` "
                "modules. Interacts with the local Tesseract OCR engine (if installed) via subprocess execution.\n"
                "- Communications Interfaces: Local HTTP/1.1 communication binding to localhost (127.0.0.1) or LAN IPv4 addresses over standard TCP "
                "ports (5000, 5001, 8000). RESTful JSON endpoints conform to standard HTTP status codes (200 OK, 400 Bad Request, 403 Forbidden, "
                "404 Not Found, 500 Server Error)."
            )
        },
        {
            "num": "5.10",
            "heading": "System Constraints and Design Assumptions",
            "body": (
                "The architecture operates under the following constraints and design assumptions:\n\n"
                "Constraints:\n"
                "- File Upload Ceiling: Individual document and image uploads are capped at 50 Megabytes (MAX_CONTENT_LENGTH = 50 * 1024 * 1024).\n"
                "- Database Engine: SQLite is used as the single-file relational persistence store; high-concurrency multi-master clustering is not supported.\n"
                "- Worker Concurrency: Asynchronous background analysis jobs are managed via Python's threading library and bounded by MAX_ANALYSIS_WORKERS = 3.\n\n"
                "Assumptions:\n"
                "- The host workstation maintains an accurate system clock for generating valid UTC timestamps in evidence manifests and audit logs.\n"
                "- The local host file system provides adequate read/write permissions for the `storage/` directory.\n"
                "- The reference content catalog contains authentic, uncorrupted master copies against which targets are evaluated."
            )
        }
    ]
}

CH06_CONTENT = {
    "chapter_number": "6",
    "title": "System Analysis and Design",
    "sections": [
        {
            "num": "6.1",
            "heading": "System Architectural Overview",
            "body": (
                "VARSA Shield AI is architected according to the classical three-tier Model-View-Controller (MVC) paradigm, reinforced by a "
                "modular Flask blueprint strategy. The architectural design decouples the user presentation layer from business logic engines "
                "and persistence mechanisms, ensuring high maintainability, testability, and structural cohesion.\n\n"
                "The presentation layer utilizes Jinja2 templates, modern CSS custom properties (variables), and vanilla JavaScript to provide "
                "instantaneous, responsive user feedback. The application layer encapsulates 15 Flask blueprints that route HTTP requests to specialized "
                "service modules. The business logic layer incorporates independent similarity engines (TextSimilarityEngine, ImageSimilarityEngine), "
                "a deterministic 7-stage pipeline orchestrator (AnalysisPipeline), cryptographic evidence utilities (EvidenceService), and automated "
                "dossier compilers (ReportGeneratorService). The persistence layer abstracts database queries via SQLAlchemy ORM atop SQLite."
            )
        },
        {
            "num": "6.2",
            "heading": "High-Level Architecture Diagram",
            "body": (
                "The structural organization of VARSA Shield AI is illustrated in Figure 6.1, depicting the flow of data from external clients "
                "through the routing blueprints, similarity engines, and persistence subsystems."
            ),
            "figure": {
                "caption": "Figure 6.1: High-Level System Architecture of VARSA Shield AI",
                "diagram": (
                    "+---------------------------------------------------------------------------------------------------+\n"
                    "|                                   CLIENT PRESENTATION TIER                                        |\n"
                    "|  +-----------------------+  +------------------------+  +----------------------+  +------------+  |\n"
                    "|  | Landing Page / Public |  | Auth (Login/Register)  |  | Forensic Dashboard   |  | Responsive |  |\n"
                    "|  | Showcase Console      |  | & Rate-Limited Access  |  | (Metrics, 7-Day Hist)|  | Mobile UI  |  |\n"
                    "|  +-----------------------+  +------------------------+  +----------------------+  +------------+  |\n"
                    "+--------------------------------------------------+------------------------------------------------+\n"
                    "                                                   | HTTP(S) / AJAX Requests                        \n"
                    "                                                   v                                                \n"
                    "+---------------------------------------------------------------------------------------------------+\n"
                    "|                                 FLASK APPLICATION BLUEPRINT ROUTING                               |\n"
                    "|  /auth         /dashboard    /detection    /analysis     /results      /evidence     /reports     |\n"
                    "|  /history      /review       /references   /notifications/profile      /admin        /api/v1      |\n"
                    "+--------------------------------------------------+------------------------------------------------+\n"
                    "                                                   | Internal Dispatch                              \n"
                    "                                                   v                                                \n"
                    "+---------------------------------------------------------------------------------------------------+\n"
                    "|                              FORENSIC & SIMILARITY COMPUTATION LAYER                              |\n"
                    "|  +--------------------------------+  +-------------------------------+  +----------------------+  |\n"
                    "|  |      TextSimilarityEngine      |  |     ImageSimilarityEngine     |  |   OCRService (Opt)   |  |\n"
                    "|  |  * Sublinear TF-IDF Cosine     |  |  * 2D-DCT pHash (64-bit)      |  |  * Tesseract Engine  |  |\n"
                    "|  |  * Word k-Shingles (k=4)       |  |  * dHash Gradient Hashing     |  |  * Preprocessing     |  |\n"
                    "|  |  * Jaccard Containment Index   |  |  * aHash Mean Intensity       |  |  * Text Extraction   |  |\n"
                    "|  |  * SequenceMatcher Alignment   |  |  * HSV Histogram Correlation  |  |  * Text Ingest Hook  |  |\n"
                    "|  |  * Paragraph Excerpt Matcher   |  |  * OpenCV ORB Keypoint Match  |  |                      |  |\n"
                    "|  +--------------------------------+  +-------------------------------+  +----------------------+  |\n"
                    "+--------------------------------------------------+------------------------------------------------+\n"
                    "                                                   | Dispatch & Sealing                             \n"
                    "                                                   v                                                \n"
                    "+---------------------------------------------------------------------------------------------------+\n"
                    "|                               CRYPTOGRAPHIC EVIDENCE & VAULT SYSTEM                               |\n"
                    "|  +-----------------------------+  +----------------------------+  +----------------------------+  |\n"
                    "|  | SHA-256 Bit-Level Digest    |  | RFC 8785 Canonical JSON    |  | Ed25519 Asymmetric Digital |  |\n"
                    "|  | Verification & Tamper Check |  | Manifest Serialization     |  | Signature Infrastructure   |  |\n"
                    "|  +-----------------------------+  +----------------------------+  +----------------------------+  |\n"
                    "+--------------------------------------------------+------------------------------------------------+\n"
                    "                                                   | Transactional Persistence                      \n"
                    "                                                   v                                                \n"
                    "+---------------------------------------------------------------------------------------------------+\n"
                    "|                                  STORAGE & PERSISTENCE SUBSYSTEM                                  |\n"
                    "|  +-------------------------------------+  +----------------------------------------------------+  |\n"
                    "|  | SQLite Relational DB Engine         |  | Local File Vault Directory Structure               |  |\n"
                    "|  | * 10 Relational Tables (ACID)       |  | * storage/uploads/    * storage/evidence/          |  |\n"
                    "|  | * Foreign Keys & Cascading Deletes  |  | * storage/references/ * storage/reports/           |  |\n"
                    "|  | * SQLite Online Backup API          |  | * storage/backups/    * storage/keys/              |  |\n"
                    "|  +-------------------------------------+  +----------------------------------------------------+  |\n"
                    "+---------------------------------------------------------------------------------------------------+"
                )
            }
        },
        {
            "num": "6.3",
            "heading": "Low-Level Modular Architecture",
            "body": (
                "The internal modular organization of VARSA Shield AI is divided into four cleanly bounded packages:\n\n"
                "1. `backend/models/`: Houses the 10 SQLAlchemy ORM domain entities (User, Detection, DetectionMatch, AnalysisJob, "
                "ReferenceContent, EvidenceRecord, EvidenceAccessLog, Report, Notification, AuditLog, ManualReview). All entities enforce strict "
                "type constraints, indexed lookup columns, and foreign key cascades.\n\n"
                "2. `backend/services/`: Encapsulates reusable business logic and computational algorithms:\n"
                "- `analysis_pipeline.py`: Implements the 7-stage analysis pipeline, thread management, and stage transition logic.\n"
                "- `text_detection.py`: Implements TF-IDF vectorization, shingling, Jaccard containment, and composite score calculation.\n"
                "- `image_detection.py`: Implements 2D-DCT pHash, dHash, aHash, HSV histogram correlation, and ORB keypoint matching.\n"
                "- `evidence_service.py`: Governs evidence vault isolation, RFC 8785 manifest construction, Ed25519 signing, and SHA-256 verification.\n"
                "- `report_service.py`: Compiles audit-grade PDF dossiers using ReportLab flowables, vector graphics, and verification QR codes.\n"
                "- `backup_service.py`: Interfaces with the SQLite C-backup API to create hot snapshots and restore operational state.\n"
                "- `ocr_service.py`: Wraps Tesseract OCR with PIL image enhancement filters for graceful text extraction from raster graphics.\n"
                "- `parser_service.py`: Dispatches document parsing across PyMuPDF (PDF), python-docx (DOCX), and plain text streams.\n\n"
                "3. `backend/utils/`: Contains security primitives (`security.py`), file manipulation routines (`file_handler.py`), and default "
                "database seeding (`seed_data.py`).\n\n"
                "4. `backend/blueprints/`: Implements 15 Flask blueprint controllers that parse user requests, enforce authentication, and return "
                "rendered HTML or JSON responses."
            )
        },
        {
            "num": "6.4",
            "heading": "Data Flow Diagrams (DFD)",
            "body": (
                "Data Flow Diagrams model the movement of data through the system, identifying external entities, computational processes, "
                "and persistence data stores across successive levels of abstraction.\n\n"
                "DFD Level 0 (Context Diagram):\n"
                "The Level 0 context diagram represents the entire VARSA Shield AI system as a single process boundary interacting with two "
                "external entities: the Investigator and the System Administrator."
            ),
            "figure": {
                "caption": "Figure 6.2: Data Flow Diagram Level 0 (Context Diagram)",
                "diagram": (
                    "          +-----------------------+                         +-----------------------+\n"
                    "          |     INVESTIGATOR      |                         |  SYSTEM ADMINISTRATOR |\n"
                    "          +-----------------------+                         +-----------------------+\n"
                    "            |                   ^                             |                   ^\n"
                    "            | Credentials       | Auth Token / Session        | Admin Credentials | Admin Session\n"
                    "            | Target Documents  | Similarity Scores           | Reference Assets  | System Metrics\n"
                    "            | Target Images     | Side-by-Side Diffs          | User Status Tgl   | Global Logs\n"
                    "            | Review Decisions  | PDF Forensic Dossier        | Backup Trigger    | Backup Archives\n"
                    "            v                   | Evidence Files              v                   |\n"
                    "          +-------------------------------------------------------------------------+\n"
                    "          |                                                                         |\n"
                    "          |                                  0.0                                    |\n"
                    "          |                             VARSA SHIELD AI                             |\n"
                    "          |               INTELLIGENT COPYRIGHT PROTECTION & EVIDENCE               |\n"
                    "          |                             ANALYSIS SYSTEM                             |\n"
                    "          |                                                                         |\n"
                    "          +-------------------------------------------------------------------------+"
                )
            }
        },
        {
            "num": "6.4.1",
            "heading": "Data Flow Diagram Level 1",
            "body": (
                "DFD Level 1 decomposes the context diagram into five primary operational processes, illustrating data exchanges between "
                "authentication, document ingestion, similarity processing, evidence management, and reporting."
            ),
            "figure": {
                "caption": "Figure 6.3: Data Flow Diagram Level 1 (Primary Processes)",
                "diagram": (
                    "+--------------+\n"
                    "| Investigator |\n"
                    "+--------------+\n"
                    "   |  | Login Credentials\n"
                    "   |  v\n"
                    "   | [ 1.0 Authentication & Access Control ] <---> ( D1: Users Table )\n"
                    "   |    |\n"
                    "   |    v Session Token / User ID\n"
                    "   | File Uploads (Text/Image)\n"
                    "   +---> [ 2.0 Document & Image Ingestion ] ---> ( D2: Detections Table ) ---> ( File Storage )\n"
                    "            |\n"
                    "            | Normalized Content / SHA-256 Digest\n"
                    "            v\n"
                    "         [ 3.0 Asynchronous Similarity Engine ] <---> ( D3: Reference Repository )\n"
                    "            |                                   <---> ( D4: Analysis Jobs Table )\n"
                    "            | Similarity Scores & Segment Matches\n"
                    "            v\n"
                    "         [ 4.0 Evidence Vault & Sealing ] ---> ( D5: Evidence Records Table )\n"
                    "            |                             ---> ( D6: Evidence Access Logs )\n"
                    "            | Sealed Evidence Manifest    ---> ( File Storage: Evidence Vault )\n"
                    "            v\n"
                    "         [ 5.0 Forensic Report Generation ] ---> ( D7: Reports Table )\n"
                    "            |                               ---> ( File Storage: Reports PDF )\n"
                    "            v\n"
                    "         Certified PDF Dossier Download"
                )
            }
        },
        {
            "num": "6.4.2",
            "heading": "Data Flow Diagram Level 2 (Similarity Engine Decomposition)",
            "body": (
                "DFD Level 2 provides a detailed functional decomposition of Process 3.0 (Asynchronous Similarity Engine), illustrating the "
                "7-stage internal data transformations."
            ),
            "figure": {
                "caption": "Figure 6.4: Data Flow Diagram Level 2 (Decomposition of Process 3.0 - Similarity Engine)",
                "diagram": (
                    "Raw Target Asset (From Process 2.0)\n"
                    "       |\n"
                    "       v\n"
                    "[ 3.1 File Magic Validation & SHA-256 Hashing ] ---> Flag Invalid Files / Size > 50MB\n"
                    "       |\n"
                    "       v Valid Asset Stream\n"
                    "[ 3.2 Content Extraction (PyMuPDF / Docx / OCR) ] ---> Text Stream / Pixel Buffer\n"
                    "       |\n"
                    "       v Clean Normalized Stream\n"
                    "[ 3.3 Content Fingerprinting ] ---> Computes k-Shingles ($k=4$) or pHash/dHash\n"
                    "       |\n"
                    "       v Fingerprint Vectors\n"
                    "[ 3.4 Reference Corpus Comparison ] <---> ( D3: Reference Content Table )\n"
                    "       |  * TF-IDF Cosine & Jaccard (Text)\n"
                    "       |  * Hamming Distance & Color Hist (Images)\n"
                    "       v Raw Similarity Matrices\n"
                    "[ 3.5 Potential Match Identification & Diff ] ---> Side-by-Side Excerpt Alignment\n"
                    "       |\n"
                    "       v Ranked Match Objects\n"
                    "[ 3.6 Risk Determination & Summary Categorization ] ---> Persist DetectionMatch Records\n"
                    "       |\n"
                    "       v Final Composite Scores\n"
                    "[ 3.7 Evidence Sealing & Notification Dispatch ] ---> Trigger Process 4.0 & 5.0"
                )
            }
        },
        {
            "num": "6.5",
            "heading": "Use Case Modeling",
            "body": (
                "Use Case analysis models the functional interactions between external actors and system capabilities. Figure 6.5 presents the "
                "comprehensive Use Case Diagram for VARSA Shield AI."
            ),
            "figure": {
                "caption": "Figure 6.5: Comprehensive Use Case Diagram",
                "diagram": (
                    "          +-------------------------------------------------------------------+\n"
                    "          |                         VARSA SHIELD AI                           |\n"
                    "          |                                                                   |\n"
                    "          |   (( UC-01: Register & Login ))                                   |\n"
                    "          |          ^                                                        |\n"
                    "          |          | <<include>>                                            |\n"
                    "          |   (( UC-02: Manage User Profile & Password ))                     |\n"
                    "          |                                                                   |\n"
                    "          |   (( UC-03: Upload Target Text Document ))                        |\n"
                    "          |          |                                                        |\n"
                    "          |          v <<include>>                                            |\n"
                    "          |   (( UC-04: Execute 7-Stage Analysis Pipeline ))                  |\n"
                    "          |          |                                                        |\n"
                    "          |          v <<include>>                                            |\n"
                    "          |   (( UC-05: View Forensic Results & Diff ))                       |\n"
                    "          |          |                                                        |\n"
                    "          |          +---> (( UC-06: Perform Manual Review & Adjudication ))  |\n"
                    "          |          |                                                        |\n"
                    "          |          +---> (( UC-07: Download Evidence & Verify SHA-256 ))    |\n"
                    "          |          |                                                        |\n"
                    "          |          +---> (( UC-08: Export Certified PDF Report ))           |\n"
                    "          |                                                                   |\n"
                    "          |   (( UC-09: Upload Target Visual Image ))                         |\n"
                    "          |                                                                   |\n"
                    "          |   (( UC-10: Search & Filter Scan History ))                       |\n"
                    "          |                                                                   |\n"
                    "          |   (( UC-11: Manage Reference Content Library )) <==============+  |\n"
                    "          |                                                                |  |\n"
                    "          |   (( UC-12: Supervise Users & Toggle Active Status )) <========+  |\n"
                    "          |                                                                |  |\n"
                    "          |   (( UC-13: Create & Restore SQLite Hot Backups )) <===========+  |\n"
                    "          |                                                                   |\n"
                    "          +-------------------------------------------------------------------+\n"
                    "                 ^                                                      ^\n"
                    "                 |                                                      |\n"
                    "          +--------------+                                      +----------------+\n"
                    "          | Investigator |                                      | Administrator  |\n"
                    "          +--------------+                                      +----------------+"
                )
            }
        },
        {
            "num": "6.6",
            "heading": "Activity Diagrams",
            "body": (
                "Activity diagrams illustrate the operational flow of control across computational steps, decision nodes, and system actions. "
                "Figure 6.6 illustrates the comprehensive Activity Flow for Document and Image Detection."
            ),
            "figure": {
                "caption": "Figure 6.6: System Activity Diagram for Document Ingest and Analysis Pipeline",
                "diagram": (
                    "   (*) Start\n"
                    "        |\n"
                    "        v\n"
                    "   [ Authenticate User Session ]\n"
                    "        |\n"
                    "        v\n"
                    "   [ Select Input Modality: Text or Image ]\n"
                    "        |\n"
                    "        +-----------------------------------+\n"
                    "        | Text                              | Image\n"
                    "        v                                   v\n"
                    "   [ Upload File (.txt/.pdf/.docx) ]   [ Upload Raster Image (.png/.jpg/.bmp) ]\n"
                    "   [ or Paste Plain Text ]             [ Preview Thumbnail & Dimensions ]\n"
                    "        |                                   |\n"
                    "        +-----------------+-----------------+\n"
                    "                          |\n"
                    "                          v\n"
                    "             < File Size <= 50 MB? >\n"
                    "                 /             \\\n"
                    "           [No] /               \\ [Yes]\n"
                    "               v                 v\n"
                    "   [ Abort & Flash Error ]   < Valid Magic Byte Signature? >\n"
                    "                                 /                     \\\n"
                    "                           [No] /                       \\ [Yes]\n"
                    "                               v                         v\n"
                    "                     [ Reject Upload ]       [ Save File with Safe Filename ]\n"
                    "                                             [ Compute Baseline SHA-256 ]\n"
                    "                                             [ Create Detection Record ]\n"
                    "                                             [ Initialize AnalysisJob (Pending) ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Spawn Background Worker Thread ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 1: File Validation ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 2: Content Extraction ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 3: Feature Fingerprinting ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 4: Reference Comparison ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 5: Identify Matches ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 6: Summary Categorization ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Stage 7: Evidence Vault & PDF Report ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                             [ Mark Completed & Notify User ]\n"
                    "                                                         |\n"
                    "                                                         v\n"
                    "                                                        (*)"
                )
            }
        },
        {
            "num": "6.7",
            "heading": "Sequence Diagrams",
            "body": (
                "Sequence diagrams model object interactions arranged in time sequence, showing the messages exchanged between system lifelines. "
                "Figure 6.7 depicts the sequence of events during asynchronous similarity analysis execution."
            ),
            "figure": {
                "caption": "Figure 6.7: Sequence Diagram for Asynchronous Similarity Analysis Execution",
                "diagram": (
                    "Investigator        Browser          Flask Blueprint      AnalysisPipeline      SimilarityEngine       Database / Vault\n"
                    "     |                 |                    |                    |                     |                     |\n"
                    "     |-- Click Scan -->|                    |                    |                     |                     |\n"
                    "     |                 |-- POST /start ---->|                    |                     |                     |\n"
                    "     |                 |                    |-- run_async() ---->|                     |                     |\n"
                    "     |                 |                    |                    |-- (Spawn Thread)    |                     |\n"
                    "     |                 |<-- 202 Accepted ---|                    |                     |                     |\n"
                    "     |                 |                    |                    |-- Stage 1: Validate |                     |-- Read File\n"
                    "     |                 |-- Poll /status --->|                    |-- Stage 2: Extract  |                     |-- Text/Pixels\n"
                    "     |                 |<-- Stage 2 (28%) --|                    |-- Stage 3: Fingerpr.|                     |-- k-Shingle/pHash\n"
                    "     |                 |                    |                    |                     |-- compare() ------->|\n"
                    "     |                 |                    |                    |<-- Match Scores ----|                     |-- Query Refs\n"
                    "     |                 |-- Poll /status --->|                    |-- Stage 5: Rank ----|                     |-- DetectionMatch\n"
                    "     |                 |<-- Stage 5 (71%) --|                    |-- Stage 6: Summary  |                     |-- Risk Category\n"
                    "     |                 |                    |                    |-- Stage 7: Vault -->|                     |-- Seal File & Sign\n"
                    "     |                 |                    |                    |                     |                     |-- Gen PDF Report\n"
                    "     |                 |-- Poll /status --->|                    |-- Completed --------|                     |-- Job Completed\n"
                    "     |                 |<-- 100% Complete --|                    |                     |                     |\n"
                    "     |                 |-- Redirect /results ->                  |                     |                     |\n"
                    "     |<-- View Diff ---|                    |                    |                     |                     |"
                )
            }
        },
        {
            "num": "6.8",
            "heading": "Class Diagram",
            "body": (
                "The UML Class Diagram models the static structural design of VARSA Shield AI, defining the primary domain entities, "
                "their attributes, operations, and relational multiplicities."
            ),
            "figure": {
                "caption": "Figure 6.8: UML Class Diagram of Domain Entities",
                "diagram": (
                    "+---------------------------+             1..* +-----------------------------+\n"
                    "|           User            |------------------|          Detection          |\n"
                    "+---------------------------+                  +-----------------------------+\n"
                    "| - id: Integer (PK)        |                  | - id: Integer (PK)          |\n"
                    "| - full_name: String(100)  |                  | - detection_id: String(36)  |\n"
                    "| - email: String(120)      |                  | - user_id: Integer (FK)     |\n"
                    "| - password_hash: String   |                  | - detection_type: String(10)|\n"
                    "| - role: String(20)        |                  | - file_name: String(255)    |\n"
                    "| - is_active: Boolean      |                  | - file_hash: String(64)     |\n"
                    "| - login_count: Integer    |                  | - similarity_score: Float   |\n"
                    "+---------------------------+                  | - status: String(20)        |\n"
                    "| + set_password(pwd)       |                  +-----------------------------+\n"
                    "| + check_password(pwd)     |                         | 1               | 1\n"
                    "| + is_admin(): Boolean     |                         |                 |\n"
                    "+---------------------------+                         |                 |\n"
                    "             | 1                                      | 1..*            | 1..*\n"
                    "             |                                        v                 v\n"
                    "             | 1..*                        +------------------+  +-------------------+\n"
                    "             v                             |  DetectionMatch  |  |    AnalysisJob    |\n"
                    "+---------------------------+              +------------------+  +-------------------+\n"
                    "|      EvidenceRecord       |              | - id: PK         |  | - id: PK          |\n"
                    "+---------------------------+              | - detection_id FK|  | - analysis_id     |\n"
                    "| - id: Integer (PK)        |              | - similarity_sc. |  | - current_stage   |\n"
                    "| - evidence_id: String(36) |              | - match_type     |  | - progress: Float |\n"
                    "| - original_file_hash: Str |              | - review_status  |  | - status: String  |\n"
                    "| - integrity_verified: Bool|              +------------------+  +-------------------+\n"
                    "| - metadata_json: Text     |                         | 1\n"
                    "+---------------------------+                         | 0..1\n"
                    "             | 1                                      v\n"
                    "             | 1..*                        +------------------+\n"
                    "             v                             |   ManualReview   |\n"
                    "+---------------------------+              +------------------+\n"
                    "|     EvidenceAccessLog     |              | - id: PK         |\n"
                    "+---------------------------+              | - match_id: FK   |\n"
                    "| - id: Integer (PK)        |              | - decision: Str  |\n"
                    "| - evidence_id: FK         |              | - notes: Text    |\n"
                    "| - action: String(50)      |              | - reviewed_at    |\n"
                    "| - ip_address: String(45)  |              +------------------+\n"
                    "+---------------------------+"
                )
            }
        },
        {
            "num": "6.9",
            "heading": "Component and Deployment Diagrams",
            "body": (
                "The Component Diagram models the high-level structural units of software code, while the Deployment Diagram depicts the "
                "physical mapping of software components onto execution hardware."
            ),
            "figure": {
                "caption": "Figure 6.9: Physical Deployment Diagram of VARSA Shield AI",
                "diagram": (
                    "+-----------------------------------------------------------------------------------------+\n"
                    "|                                CLIENT WORKSTATION / BROWSER                             |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "|  | Modern Web Browser (Google Chrome / Mozilla Firefox / Microsoft Edge / Safari)    |  |\n"
                    "|  | * HTML5 Document Object Model (DOM)    * CSS3 Custom Properties Styling           |  |\n"
                    "|  | * Vanilla JavaScript Engine (Fetch API, Live Telemetry Polling, Form Handling)    |  |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "+--------------------------------------------+--------------------------------------------+\n"
                    "                                             | TCP / Local Loopback (127.0.0.1:5000)\n"
                    "                                             v\n"
                    "+-----------------------------------------------------------------------------------------+\n"
                    "|                           HOST OPERATING SYSTEM RUNTIME NODE                            |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "|  | Python 3.10+ WSGI Process Container                                               |  |\n"
                    "|  |   +-----------------------+  +------------------------+  +----------------------+  |  |\n"
                    "|  |   | Flask 3.0 Core Router |  | 15 Modular Blueprints  |  | SQLAlchemy 2.0 ORM   |  |  |\n"
                    "|  |   +-----------------------+  +------------------------+  +----------------------+  |  |\n"
                    "|  |   +-----------------------+  +------------------------+  +----------------------+  |  |\n"
                    "|  |   | Scikit-Learn (TF-IDF) |  | OpenCV & Pillow (Vision|  | ReportLab PDF Engine |  |  |\n"
                    "|  |   +-----------------------+  +------------------------+  +----------------------+  |  |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "|                                            | Local File System I/O                      |\n"
                    "|                                            v                                            |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "|  | Local Persistent Storage Hierarchy (`storage/`)                                   |  |\n"
                    "|  |   * storage/varsa_shield.db (SQLite ACID Relational Database File)                |  |\n"
                    "|  |   * storage/uploads/        * storage/references/    * storage/evidence/          |  |\n"
                    "|  |   * storage/reports/        * storage/backups/       * storage/keys/              |  |\n"
                    "|  +-----------------------------------------------------------------------------------+  |\n"
                    "+-----------------------------------------------------------------------------------------+"
                )
            }
        }
    ]
}

CH07_CONTENT = {
    "chapter_number": "7",
    "title": "Database Design",
    "sections": [
        {
            "num": "7.1",
            "heading": "Database Architectural Overview & SQLite Rationale",
            "body": (
                "The persistence tier of VARSA Shield AI is powered by SQLite 3, interfaced through SQLAlchemy ORM and Flask-SQLAlchemy. "
                "SQLite was selected deliberately based on sound software engineering principles for local, academic, and forensic software:\n\n"
                "1. Zero-Configuration Serverless Architecture: SQLite requires no separate server daemon process, user account configuration, "
                "or socket authentication. The database engine executes directly within the Python application's memory space, reading and writing "
                "to a single cross-platform disk file (`storage/varsa_shield.db`). This eliminates installation friction for evaluators.\n\n"
                "2. Full ACID Transaction Compliance: SQLite provides strict Atomicity, Consistency, Isolation, and Durability guarantees. "
                "Transactions utilize Write-Ahead Logging (WAL) or rollback journals, ensuring that multi-table inserts (e.g., creating a Detection, "
                "spawning an AnalysisJob, and recording an AuditLog) either succeed completely or roll back cleanly upon system failure.\n\n"
                "3. Native Hot Backup Capability: SQLite provides the C-level Online Backup API (`src_conn.backup(dst_conn)`), allowing the "
                "administrative module to capture transaction-safe live database snapshots without locking out active investigator queries.\n\n"
                "4. Portability and Forensics: The entire relational state is contained within a single file, allowing investigators to easily "
                "archive, backup, or cryptographically sign complete case databases."
            )
        },
        {
            "num": "7.2",
            "heading": "Entity-Relationship (ER) Diagram",
            "body": (
                "The Entity-Relationship model models the relational schema of VARSA Shield AI, comprising 10 normalized tables. Figure 7.1 "
                "delineates the entities, attributes, primary keys, foreign keys, and cardinalities."
            ),
            "figure": {
                "caption": "Figure 7.1: Entity-Relationship Diagram (ERD) of VARSA Shield AI",
                "diagram": (
                    " +--------------------+              +------------------------+              +------------------------+\n"
                    " |       users        | 1          * |       detections       | 1          * |   detection_matches    |\n"
                    " +--------------------+--------------+------------------------+--------------+------------------------+\n"
                    " | PK  id             |              | PK  id                 |              | PK  id                 |\n"
                    " |     full_name      |              |     detection_id (UUID)|              | FK  detection_id (CAS) |\n"
                    " |     email (Unique) |              | FK  user_id (CASCADE)  |              | FK  analysis_id        |\n"
                    " |     password_hash  |              |     detection_type     |              | FK  reference_id       |\n"
                    " |     role           |              |     file_name          |              |     similarity_score   |\n"
                    " |     is_active      |              |     file_hash (SHA256) |              |     match_type         |\n"
                    " |     created_at     |              |     status             |              |     review_status      |\n"
                    " +--------------------+              |     similarity_score   |              +------------------------+\n"
                    "   | 1             | 1               +------------------------+                           | 1\n"
                    "   |               |                   | 1                  | 1                           | 0..1\n"
                    "   |               |                   |                    |                             v\n"
                    "   |               |                   | 1..*               | 1..*            +------------------------+\n"
                    "   | *             | *                 v                    v                 |     manual_reviews     |\n"
                    "   |               |         +-------------------+  +------------------+      +------------------------+\n"
                    "   |               |         |   analysis_jobs   |  |     reports      |      | PK  id                 |\n"
                    "   |               |         +-------------------+  +------------------+      | FK  match_id (CASCADE) |\n"
                    "   |               |         | PK  id            |  | PK  id           |      | FK  reviewer_id        |\n"
                    "   |               |         |     analysis_id   |  |     report_id    |      |     decision           |\n"
                    "   |               |         | FK  detection_id  |  | FK  detection_id |      |     notes              |\n"
                    "   |               |         | FK  user_id       |  | FK  user_id      |      |     reviewed_at        |\n"
                    "   |               |         |     current_stage |  |     file_name    |      +------------------------+\n"
                    "   |               |         |     progress      |  |     report_type  |\n"
                    "   |               |         +-------------------+  +------------------+\n"
                    "   v               v\n"
                    " +--------------------+ 1          * +------------------------+\n"
                    " |  evidence_records  |--------------|  evidence_access_logs  |\n"
                    " +--------------------+              +------------------------+\n"
                    " | PK  id             |              | PK  id                 |\n"
                    " |     evidence_id    |              | FK  evidence_id (CAS)  |\n"
                    " | FK  detection_id   |              | FK  user_id            |\n"
                    " | FK  user_id        |              |     action             |\n"
                    " |     orig_file_hash |              |     ip_address         |\n"
                    " |     integrity_verif|              |     created_at         |\n"
                    " |     metadata_json  |              +------------------------+\n"
                    " +--------------------+"
                )
            }
        },
        {
            "num": "7.3",
            "heading": "Database Data Dictionary",
            "body": (
                "The data dictionary provides the exact schema definition, field constraints, data types, and default values for all "
                "database tables implemented in the platform.\n\n"
                "Table 7.1: `users` Table Schema:\n"
                "Stores investigator and administrator credentials, role classifications, and login metrics."
            ),
            "table": {
                "caption": "Table 7.1: Data Dictionary — `users` Table",
                "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
                "rows": [
                    ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique record identifier."],
                    ["full_name", "VARCHAR(100)", "None", "NOT NULL", "None", "Full personal or professional name of the user."],
                    ["email", "VARCHAR(120)", "UNIQUE, INDEXED", "NOT NULL", "None", "Unique email address utilized for login authentication."],
                    ["password_hash", "VARCHAR(255)", "None", "NOT NULL", "None", "PBKDF2:SHA256 password hash with 16-byte random salt."],
                    ["role", "VARCHAR(20)", "CHECK(role IN ('user','admin'))", "NOT NULL", "'user'", "Role-based access level ('user' or 'admin')."],
                    ["is_active", "BOOLEAN", "None", "NOT NULL", "True", "Flag indicating whether account is active or deactivated."],
                    ["created_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp of user account registration."],
                    ["updated_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp of latest account profile update."],
                    ["last_login", "DATETIME", "None", "NULL", "None", "UTC timestamp of the most recent successful login session."],
                    ["login_count", "INTEGER", "None", "NOT NULL", "0", "Cumulative total count of successful user authentications."]
                ]
            }
        },
        {
            "num": "7.3.1",
            "heading": "Detections and Matches Tables Schemas",
            "body": (
                "Table 7.2: `detections` Table Schema:\n"
                "Maintains target asset ingestion records, calculated hashes, and overall similarity scores."
            ),
            "table": {
                "caption": "Table 7.2: Data Dictionary — `detections` Table",
                "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
                "rows": [
                    ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique record identifier."],
                    ["detection_id", "VARCHAR(36)", "UNIQUE, INDEXED", "NOT NULL", "UUID4", "Universally Unique Identifier for external tracking."],
                    ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NOT NULL", "None", "Owner user ID; cascade delete on user removal."],
                    ["detection_type", "VARCHAR(10)", "CHECK(type IN ('text','image'))", "NOT NULL", "None", "Modality classification ('text' or 'image')."],
                    ["file_name", "VARCHAR(255)", "None", "NOT NULL", "None", "Sanitized original uploaded filename."],
                    ["file_path", "VARCHAR(500)", "None", "NOT NULL", "None", "Absolute local disk storage path of the uploaded file."],
                    ["file_hash", "VARCHAR(64)", "INDEXED", "NOT NULL", "None", "Calculated SHA-256 bit-level hexadecimal digest."],
                    ["file_size", "INTEGER", "None", "NOT NULL", "0", "Exact size of the ingested file in bytes."],
                    ["mime_type", "VARCHAR(100)", "None", "NULL", "None", "Detected Multipurpose Internet Mail Extension type."],
                    ["extracted_text", "TEXT", "None", "NULL", "None", "Extracted textual content stream (text or OCR output)."],
                    ["word_count", "INTEGER", "None", "NOT NULL", "0", "Total count of normalized textual words."],
                    ["char_count", "INTEGER", "None", "NOT NULL", "0", "Total count of characters extracted."],
                    ["status", "VARCHAR(20)", "CHECK(status IN (...))", "NOT NULL", "'uploaded'", "Lifecycle: uploaded/analyzing/completed/failed/cancelled."],
                    ["similarity_score", "FLOAT", "None", "NOT NULL", "0.0", "Highest detected similarity percentage (0.0 to 100.0)."],
                    ["match_count", "INTEGER", "None", "NOT NULL", "0", "Total count of reference matches exceeding threshold."],
                    ["created_at", "DATETIME", "INDEXED", "NOT NULL", "utcnow()", "UTC timestamp of initial file ingestion."],
                    ["updated_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp of latest status or score update."]
                ]
            }
        },
        {
            "num": "7.3.2",
            "heading": "Analysis Jobs, Evidence, and Audit Tables Schemas",
            "body": (
                "Table 7.3: `analysis_jobs` Table Schema:\n"
                "Tracks the asynchronous progress, telemetry, and settings of the 7-stage pipeline."
            ),
            "table": {
                "caption": "Table 7.3: Data Dictionary — `analysis_jobs` Table",
                "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
                "rows": [
                    ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique record identifier."],
                    ["analysis_id", "VARCHAR(36)", "UNIQUE, INDEXED", "NOT NULL", "UUID4", "UUID identifier queried by live telemetry polling."],
                    ["detection_id", "INTEGER", "FOREIGN KEY -> detections(id)", "NOT NULL", "None", "Associated target detection; cascade delete."],
                    ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NOT NULL", "None", "Owner user ID; cascade delete."],
                    ["analysis_type", "VARCHAR(10)", "None", "NOT NULL", "None", "Analysis modality ('text' or 'image')."],
                    ["status", "VARCHAR(20)", "None", "NOT NULL", "'pending'", "Queue status: pending/processing/completed/failed."],
                    ["current_stage", "INTEGER", "None", "NOT NULL", "1", "Current active stage number (1 through 7)."],
                    ["stage_name", "VARCHAR(100)", "None", "NOT NULL", "'Validating'", "Human-readable label of current processing stage."],
                    ["progress", "FLOAT", "None", "NOT NULL", "0.0", "Normalized completion progress (0.0 to 100.0%)."],
                    ["similarity_threshold", "FLOAT", "None", "NOT NULL", "0.30", "Sensitivity threshold filter (default 0.30 = 30%)."],
                    ["settings_json", "TEXT", "None", "NULL", "None", "JSON-encoded parameters and operational flags."],
                    ["results_json", "TEXT", "None", "NULL", "None", "JSON-serialized final analysis metrics and top matches."],
                    ["error_message", "TEXT", "None", "NULL", "None", "Detailed exception traceback if status is 'failed'."],
                    ["started_at", "DATETIME", "None", "NULL", "None", "UTC timestamp when processing thread commenced."],
                    ["completed_at", "DATETIME", "None", "NULL", "None", "UTC timestamp when pipeline concluded."]
                ]
            }
        },
        {
            "num": "7.4",
            "heading": "Database Security and Integrity Protection",
            "body": (
                "The database layer incorporates multiple architectural defenses against data corruption and security breaches:\n\n"
                "1. SQL Injection Immunity via Parameterized ORM: All database interactions utilize SQLAlchemy ORM. Queries are compiled into "
                "parameterized SQL statements, ensuring user input is treated strictly as data literals, entirely preventing SQL injection.\n\n"
                "2. Foreign Key Constraint Enforcement: SQLite enforces relational integrity via `PRAGMA foreign_keys = ON;`. Deleting a parent "
                "Detection record automatically cascades to delete associated `detection_matches`, `analysis_jobs`, and `reports`, preventing "
                "orphaned database records.\n\n"
                "3. Hot Database Backups via SQLite Online Backup API: Administrative backups execute via Python's native SQLite C-bridge without "
                "pausing web server execution. The backup engine creates a temporary connection, invokes `src_conn.backup(dst_conn, pages=100)`, "
                "and writes a companion JSON metadata manifest containing the backup's SHA-256 hash."
            )
        }
    ]
}

CH08_CONTENT = {
    "chapter_number": "8",
    "title": "User Interface Design",
    "sections": [
        {
            "num": "8.1",
            "heading": "UI Design Philosophy and Visual Language",
            "body": (
                "VARSA Shield AI is designed around a modern cybersecurity command console aesthetic. The design philosophy emphasizes "
                "clarity, high information density, forensic rigor, and accessible contrast ratios. The visual theme uses deep slate and "
                "charcoal backgrounds (`#0B0F19`, `#111827`) accented with electric cyan (`#06B6D4`), forensic emerald (`#10B981`), and "
                "cautionary amber (`#F59E0B`).\n\n"
                "To maintain extreme lightweight performance, the frontend eschews bloated JavaScript frameworks (such as React or Angular) "
                "in favor of standard HTML5, modern CSS3 custom properties (variables), and vanilla JavaScript. This guarantees sub-second page "
                "renders, instant DOM updates, and complete execution independence."
            )
        },
        {
            "num": "8.2",
            "heading": "Public Landing Page Interface",
            "body": (
                "The public landing page (`landing.html`) introduces the system's capabilities to prospective users and evaluators. Key UI sections include:\n"
                "- Navigation Header: Brand logo with illuminated shield icon, quick links (Features, Architecture, Workflow, Verification), "
                "and authentication action buttons (Login, Get Started).\n"
                "- Hero Banner: Bold headline ('Protect What You Create — Intelligent Multi-Modal Copyright Intelligence'), subtitle detailing the "
                "7-stage forensic pipeline, and interactive CTA buttons linking directly to scan workspaces.\n"
                "- Live Forensic Metrics Counter: Displays live statistics queried directly from the SQLite database: count of indexed reference "
                "assets and total completed forensic scans.\n"
                "- Dual-Modality Capability Grid: Highlighting text similarity algorithms (TF-IDF, Jaccard, SequenceMatcher) and image hashing "
                "features (pHash, dHash, ORB).\n"
                "- 7-Stage Architectural Preview: Visual horizontal sequence showing the progression from Ingest to Cryptographic Evidence Sealing."
            )
        },
        {
            "num": "8.3",
            "heading": "Authentication Interfaces",
            "body": (
                "The authentication views provide streamlined, secure access control:\n\n"
                "- Login Interface (`auth/login.html`): Centered cryptographic card containing email and password inputs, 'Remember Me' session "
                "toggle, CSRF protection tokens, pre-seeded demo credential chips ('Admin Account', 'Demo Investigator') for one-click test "
                "population, and error banner containers for failed authentication alerts.\n\n"
                "- Registration Interface (`auth/register.html`): Form fields for full name, email address, password, password confirmation, "
                "and terms agreement checkbox. Real-time client-side JavaScript validates password complexity (minimum 8 characters) before form dispatch."
            )
        },
        {
            "num": "8.4",
            "heading": "Forensic Command Dashboard",
            "body": (
                "The main dashboard (`dashboard/home.html`) serves as the central operational hub for authenticated investigators. Its layout comprises:\n"
                "- Executive Metric Cards: Five high-contrast KPI cards displaying Total Scans Conducted, Text Scans, Image Scans, Potential Matches "
                "Detected (match_count > 0), and Pending Queue Items.\n"
                "- 7-Day Activity Chart: Visual bar chart illustrating daily scan volume segmented by text versus image modalities over the preceding "
                "seven calendar days.\n"
                "- Quick Action Buttons: One-click navigation cards to 'Launch Text Scan', 'Launch Image Scan', 'Inspect Evidence Vault', and 'View Reports'.\n"
                "- Recent Ingestion Feed: Interactive tabular view showing the latest 8 detection runs with status badges (Completed, Analyzing, Failed), "
                "similarity scores, and direct action links.\n"
                "- OCR Service Status Badge: Dynamic system health indicator displaying whether the Tesseract OCR engine is active or unavailable."
            )
        },
        {
            "num": "8.5",
            "heading": "Detection Workspaces (Text and Image)",
            "body": (
                "The detection module provides dedicated workspaces tailored to each media modality:\n\n"
                "- Text Detection Workspace (`dashboard/text_detection.html`): Dual-mode input allowing investigators to either paste raw text "
                "into an expanding textarea (with live word and character counters) or drag-and-drop document files (.txt, .pdf, .docx). An "
                "interactive sensitivity threshold slider (10% to 90%, default 30%) allows investigators to calibrate the match sensitivity.\n\n"
                "- Image Detection Workspace (`dashboard/image_detection.html`): Visual file dropzone supporting drag-and-drop raster image uploads "
                "(.png, .jpg, .bmp, .webp). The client-side JavaScript instantly renders a local image thumbnail, extracts image dimensions and "
                "file size, and displays an image preview prior to server dispatch."
            )
        },
        {
            "num": "8.6",
            "heading": "Live Analysis Progress Interface",
            "body": (
                "When a scan is dispatched, the investigator is directed to the live analysis workspace (`dashboard/analysis_run.html`). This interface "
                "features a dynamic 7-stage progress visualizer:\n"
                "- Stage Progress Bar: Animated linear meter displaying 0% to 100% completion.\n"
                "- 7-Stage Stepper: Seven interactive pill nodes representing each stage (Validating, Extracting, Fingerprinting, Comparing, "
                "Identifying, Categorizing, Sealing). The active stage pulses with a cyan glow; completed stages display green checkmarks.\n"
                "- Asynchronous Telemetry Polling: Vanilla JavaScript initiates a periodic HTTP GET poll to `/analysis/api/status/<analysis_id>` "
                "every 800 milliseconds. Upon receiving `completed: true`, the interface smoothly redirects the browser to the forensic results view."
            )
        },
        {
            "num": "8.7",
            "heading": "Forensic Results & Side-by-Side Diff Interface",
            "body": (
                "The forensic results view (`dashboard/results.html`) represents the primary analytical output of the platform:\n"
                "- Risk Determination Banner: Prominent top-level alert card categorized by score: High Risk (>=70%, Red), Potential Match (35-69%, "
                "Yellow), Low Match (1-34%, Blue), or No Significant Match (0%, Green).\n"
                "- Target Asset Specification: File metadata card showing original filename, SHA-256 bit digest, exact file size, word/character "
                "metrics, and scan timestamp.\n"
                "- Reference Match Attribution Card: Displays matched reference asset ID, title, creator/author information, license type, "
                "source URL, and composite similarity score.\n"
                "- Side-by-Side Excerpt Comparison Diff: Two synchronized text panels displaying the Target Document excerpt on the left and the "
                "Reference Document excerpt on the right, highlighting overlapping n-gram phrases in amber and yellow.\n"
                "- Visual Keypoint Diff (Images): Displays side-by-side thumbnail comparisons showing perceptual hash distances and ORB feature matches.\n"
                "- Action Controls: Buttons to 'Download Certified PDF Report', 'Inspect Sealed Evidence', or 'Submit for Manual Review'."
            )
        },
        {
            "num": "8.8",
            "heading": "Cryptographic Evidence Vault Interface",
            "body": (
                "The Evidence Vault (`dashboard/evidence_vault.html` and `dashboard/evidence_detail.html`) provides a secure repository for preserved files:\n"
                "- Vault File Explorer: Tabular view of all preserved evidence records showing Evidence UUID, Target File Name, Recorded SHA-256 "
                "Digest, Sealing Timestamp, and Integrity Status (Verified / Preserved).\n"
                "- Evidence Detail View: Displays the full cryptographic manifest, including Ed25519 digital signature strings and canonical JSON parameters.\n"
                "- One-Click Integrity Verification Button: Sends a POST request to `/evidence/<id>/verify`. The server re-reads the physical file "
                "from disk, calculates its SHA-256 hash, compares it to the database record, and displays a dynamic pass/fail alert.\n"
                "- Chain of Custody Audit Log: Comprehensive tabular log listing every access event (viewed, downloaded, verified) with client IP "
                "address, user identity, and UTC timestamp."
            )
        },
        {
            "num": "8.9",
            "heading": "System Administration & Backup Interface",
            "body": (
                "The administrative console (`dashboard/admin/dashboard.html`) is restricted to administrator accounts:\n"
                "- User Registry Management: Table of all registered accounts with one-click toggles to activate or deactivate user accounts.\n"
                "- Global Queue Supervision: Real-time visibility into all pending, processing, and completed analysis jobs across all users.\n"
                "- SQLite Hot Backup Manager: Displays list of historical database backups with file sizes and timestamps. An interactive 'Create Hot "
                "Backup' button triggers the SQLite Online Backup API, generating an immediate snapshot with companion SHA-256 metadata.\n"
                "- Global Security Audit Log: Complete stream of authentication events, user updates, and evidence operations across the institution."
            )
        },
        {
            "num": "8.10",
            "heading": "Responsive Mobile Layout and Accessibility",
            "body": (
                "VARSA Shield AI is fully responsive across desktop, tablet, and mobile devices:\n"
                "- Flexible CSS Grid & Flexbox: Multi-column metric cards and side-by-side diff panels collapse smoothly into single-column vertical "
                "stacks on viewports narrower than 768px.\n"
                "- Collapsible Navigation Bar: Mobile viewports feature a slide-out hamburger navigation drawer with touch-friendly tap targets "
                "(minimum 48x48 pixels).\n"
                "- Responsive Data Tables: Data tables incorporate horizontal scrolling wrappers and card-based fallback layouts, ensuring full "
                "readability on compact mobile screens without horizontal page overflow."
            )
        }
    ]
}


# Append additional tables for Database Design and UI Wireframes
CH07_ADDITIONAL_TABLES = [
    {
        "caption": "Table 7.4: Data Dictionary — `detection_matches` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique match record identifier."],
            ["detection_id", "INTEGER", "FOREIGN KEY -> detections(id)", "NOT NULL", "None", "Associated target detection; cascade delete."],
            ["analysis_id", "INTEGER", "FOREIGN KEY -> analysis_jobs(id)", "NULL", "None", "Associated analysis run job; set NULL on delete."],
            ["reference_id", "INTEGER", "FOREIGN KEY -> reference_content(id)", "NULL", "None", "Matched reference catalog record; set NULL."],
            ["similarity_score", "FLOAT", "None", "NOT NULL", "0.0", "Computed similarity percentage for this reference (0-100%)."],
            ["match_type", "VARCHAR(30)", "None", "NOT NULL", "'partial'", "Match classification: exact/near_duplicate/partial/semantic."],
            ["matched_content", "TEXT", "None", "NULL", "None", "Representative matched excerpt from reference asset."],
            ["original_content", "TEXT", "None", "NULL", "None", "Representative overlapping excerpt from target file."],
            ["comparison_data", "TEXT", "None", "NULL", "None", "JSON-encoded granular sub-metrics (TF-IDF, Jaccard, ORB count)."],
            ["review_status", "VARCHAR(20)", "CHECK(status IN (...))", "NOT NULL", "'pending'", "Adjudication status: pending/confirmed/dismissed."],
            ["created_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp when match correspondence was identified."]
        ]
    },
    {
        "caption": "Table 7.5: Data Dictionary — `reference_content` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique reference record identifier."],
            ["reference_id", "VARCHAR(36)", "UNIQUE, INDEXED", "NOT NULL", "UUID4", "Universally Unique Identifier for reference asset."],
            ["content_type", "VARCHAR(10)", "CHECK(type IN ('text','image'))", "NOT NULL", "None", "Media classification ('text' or 'image')."],
            ["file_name", "VARCHAR(255)", "None", "NOT NULL", "None", "Original reference filename."],
            ["file_path", "VARCHAR(500)", "None", "NOT NULL", "None", "Local disk storage path of reference master file."],
            ["file_hash", "VARCHAR(64)", "INDEXED", "NOT NULL", "None", "SHA-256 cryptographic digest of reference asset."],
            ["content_text", "TEXT", "None", "NULL", "None", "Indexed plain text content stream."],
            ["image_hash_phash", "VARCHAR(64)", "INDEXED", "NULL", "None", "Computed 64-bit 2D-DCT Perceptual Hash string."],
            ["image_hash_dhash", "VARCHAR(64)", "INDEXED", "NULL", "None", "Computed 64-bit Gradient Difference Hash string."],
            ["source_url", "VARCHAR(500)", "None", "NULL", "None", "Original public URL or publication citation."],
            ["creator_info", "VARCHAR(255)", "None", "NULL", "None", "Verified author, creator, or corporate rights holder."],
            ["license_info", "VARCHAR(100)", "None", "NULL", "None", "Applicable copyright license (e.g., CC-BY-4.0, Proprietary)."],
            ["indexing_status", "VARCHAR(20)", "None", "NOT NULL", "'indexed'", "Status: pending/indexed/failed."]
        ]
    },
    {
        "caption": "Table 7.6: Data Dictionary — `evidence_records` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique evidence record identifier."],
            ["evidence_id", "VARCHAR(36)", "UNIQUE, INDEXED", "NOT NULL", "UUID4", "Universally Unique Identifier for evidence dossier."],
            ["detection_id", "INTEGER", "FOREIGN KEY -> detections(id)", "NOT NULL", "None", "Associated detection record; cascade delete."],
            ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NOT NULL", "None", "Owner investigator user ID; cascade delete."],
            ["original_file_name", "VARCHAR(255)", "None", "NOT NULL", "None", "Preserved target filename."],
            ["original_file_path", "VARCHAR(500)", "None", "NOT NULL", "None", "Physical path within isolated evidence vault."],
            ["original_file_hash", "VARCHAR(64)", "NOT NULL", "None", "None", "Recorded SHA-256 digest at moment of sealing."],
            ["matched_reference_id", "INTEGER", "FOREIGN KEY -> reference_content(id)", "NULL", "None", "Matched reference ID if infringement found."],
            ["similarity_score", "FLOAT", "None", "NOT NULL", "0.0", "Final composite similarity percentage."],
            ["evidence_status", "VARCHAR(20)", "CHECK(status IN (...))", "NOT NULL", "'preserved'", "Status: preserved/verified/archived/deleted."],
            ["integrity_verified", "BOOLEAN", "None", "NOT NULL", "True", "Boolean flag indicating whether latest check passed."],
            ["last_verified_at", "DATETIME", "None", "NULL", "None", "UTC timestamp of the most recent integrity check."],
            ["metadata_json", "TEXT", "None", "NOT NULL", "None", "RFC 8785 canonical manifest with Ed25519 signature."]
        ]
    },
    {
        "caption": "Table 7.7: Data Dictionary — `evidence_access_logs` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique audit log identifier."],
            ["evidence_id", "INTEGER", "FOREIGN KEY -> evidence_records(id)", "NOT NULL", "None", "Target evidence record; cascade delete."],
            ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NULL", "None", "Actor user ID; set NULL if account deleted."],
            ["action", "VARCHAR(50)", "None", "NOT NULL", "None", "Action performed: viewed/downloaded/verified/deleted."],
            ["ip_address", "VARCHAR(45)", "None", "NULL", "None", "IPv4 or IPv6 network address of the accessing client."],
            ["details", "TEXT", "None", "NULL", "None", "Descriptive context or verification result string."],
            ["created_at", "DATETIME", "None", "NOT NULL", "utcnow()", "Immutable UTC timestamp of access event."]
        ]
    },
    {
        "caption": "Table 7.8: Data Dictionary — `reports` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique report record identifier."],
            ["report_id", "VARCHAR(36)", "UNIQUE, INDEXED", "NOT NULL", "UUID4", "Formal report UUID formatted as REP-{hex}."],
            ["detection_id", "INTEGER", "FOREIGN KEY -> detections(id)", "NOT NULL", "None", "Subject detection run; cascade delete."],
            ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NOT NULL", "None", "Owner user ID; cascade delete."],
            ["file_name", "VARCHAR(255)", "None", "NOT NULL", "None", "Generated PDF report filename."],
            ["file_path", "VARCHAR(500)", "None", "NOT NULL", "None", "Disk storage path in storage/reports/."],
            ["report_type", "VARCHAR(20)", "None", "NOT NULL", "'forensic'", "Classification: forensic/summary/certificate."],
            ["status", "VARCHAR(20)", "None", "NOT NULL", "'generated'", "Lifecycle: generated/downloaded."],
            ["file_size", "INTEGER", "None", "NOT NULL", "0", "Size of compiled PDF dossier in bytes."],
            ["generated_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp of PDF generation."]
        ]
    },
    {
        "caption": "Table 7.9: Data Dictionary — `notifications` Table",
        "headers": ["Column Name", "Data Type", "Constraints", "Nullability", "Default Value", "Description"],
        "rows": [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Auto", "Surrogate unique notification identifier."],
            ["user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NOT NULL", "None", "Recipient user ID; cascade delete."],
            ["notification_type", "VARCHAR(50)", "None", "NOT NULL", "None", "Type: analysis_completed/match_detected/security."],
            ["title", "VARCHAR(150)", "None", "NOT NULL", "None", "Concise alert headline."],
            ["message", "TEXT", "None", "NOT NULL", "None", "Full descriptive notification content."],
            ["link", "VARCHAR(255)", "None", "NULL", "None", "Relative web URL linking directly to relevant resource."],
            ["is_read", "BOOLEAN", "None", "NOT NULL", "False", "Read/unread status flag."],
            ["created_at", "DATETIME", "None", "NOT NULL", "utcnow()", "UTC timestamp of alert creation."]
        ]
    },
    {
        "caption": "Table 7.10: Data Dictionary — `audit_logs` & `manual_reviews` Tables",
        "headers": ["Table", "Column Name", "Data Type", "Constraints", "Nullability", "Description"],
        "rows": [
            ["audit_logs", "id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Surrogate identifier."],
            ["audit_logs", "user_id", "INTEGER", "FOREIGN KEY -> users(id)", "NULL", "Actor user ID."],
            ["audit_logs", "action", "VARCHAR(100)", "None", "NOT NULL", "Action: USER_LOGIN, PASSWORD_CHANGED, etc."],
            ["audit_logs", "resource_type", "VARCHAR(50)", "None", "NULL", "Target entity type (detection/evidence/user)."],
            ["audit_logs", "resource_id", "VARCHAR(100)", "None", "NULL", "Target entity identifier."],
            ["audit_logs", "ip_address", "VARCHAR(45)", "None", "NULL", "Client IP address."],
            ["audit_logs", "created_at", "DATETIME", "None", "NOT NULL", "UTC timestamp."],
            ["manual_reviews", "id", "INTEGER", "PRIMARY KEY AUTOINCREMENT", "NOT NULL", "Surrogate identifier."],
            ["manual_reviews", "match_id", "INTEGER", "FOREIGN KEY -> detection_matches(id)", "NOT NULL", "Reviewed match; cascade delete."],
            ["manual_reviews", "reviewer_id", "INTEGER", "FOREIGN KEY -> users(id)", "NULL", "Investigator user ID."],
            ["manual_reviews", "decision", "VARCHAR(20)", "CHECK(decision IN ('confirmed','dismissed'))", "NOT NULL", "Adjudication decision."],
            ["manual_reviews", "notes", "TEXT", "None", "NOT NULL", "Mandatory justification notes."],
            ["manual_reviews", "reviewed_at", "DATETIME", "None", "NOT NULL", "UTC timestamp of review."]
        ]
    }
]

# Append tables to Chapter 7 sections
for t_data in CH07_ADDITIONAL_TABLES:
    CH07_CONTENT["sections"].append({
        "num": "7.3.3",
        "heading": f"Extended Schema Specification — {t_data['caption'].split('—')[1].strip()}",
        "body": f"The architectural specification and field definitions for {t_data['caption'].split('—')[1].strip()} are detailed below.",
        "table": t_data
    })

# Add UI Wireframes to Chapter 8
CH08_WIREFRAMES = [
    {
        "caption": "Figure 8.1: Text Detection Workspace Interface Wireframe",
        "diagram": (
            "+-----------------------------------------------------------------------------------------+\n"
            "| VARSA SHIELD AI  |  Dashboard   Text Scan   Image Scan   Vault   Reports   [Admin] (User)   |\n"
            "+-----------------------------------------------------------------------------------------+\n"
            "|  FORENSIC TEXT DETECTION WORKSPACE                                                      |\n"
            "|  Configure and launch deep similarity analysis across literary & code repositories      |\n"
            "|                                                                                         |\n"
            "|  +---------------------------------------------------+  +----------------------------+  |\n"
            "|  | MODALITY 1: PASTE PLAIN TEXT / SOURCE CODE        |  | MODALITY 2: FILE UPLOAD    |  |\n"
            "|  |                                                   |  |                            |  |\n"
            "|  | [ Textarea: Enter or paste text here...        ]  |  |   +--------------------+   |  |\n"
            "|  | [                                              ]  |  |   |    [DRAG & DROP]   |   |  |\n"
            "|  | [                                              ]  |  |   | .TXT, .PDF, .DOCX  |   |  |\n"
            "|  | [                                              ]  |  |   |  (Max Size: 50MB)  |   |  |\n"
            "|  |                                                   |  |   +--------------------+   |  |\n"
            "|  | Words: 0  |  Characters: 0                        |  | Selected: none             |  |\n"
            "|  +---------------------------------------------------+  +----------------------------+  |\n"
            "|                                                                                         |\n"
            "|  DETECTION SENSITIVITY CALIBRATION:                                                     |\n"
            "|  Similarity Threshold: [==========O====================] 30% (Standard Academic)       |\n"
            "|                                                                                         |\n"
            "|  [  LAUNCH FORENSIC SIMILARITY ANALYSIS  ]                  [ Cancel & Return ]        |\n"
            "+-----------------------------------------------------------------------------------------+"
        )
    },
    {
        "caption": "Figure 8.2: Forensic Results & Side-by-Side Diff Interface Wireframe",
        "diagram": (
            "+-----------------------------------------------------------------------------------------+\n"
            "| VARSA SHIELD AI  |  Dashboard   Text Scan   Image Scan   Vault   Reports   [Admin] (User)   |\n"
            "+-----------------------------------------------------------------------------------------+\n"
            "|  FORENSIC ANALYSIS REPORT: DET-8841-A9F2                                                |\n"
            "|  +-----------------------------------------------------------------------------------+  |\n"
            "|  | [!] RISK DETERMINATION: HIGH SIMILARITY DETECTED (88.4%)                         |  |\n"
            "|  | Substantial lexical overlap detected against Reference Item: REF-TXT-001          |  |\n"
            "|  +-----------------------------------------------------------------------------------+  |\n"
            "|                                                                                         |\n"
            "|  TARGET ASSET SPECIFICATION                 MATCHED REFERENCE ATTRIBUTION               |\n"
            "|  Filename: Student_Dissertation.pdf         Asset: AI Governance Framework              |\n"
            "|  SHA-256: 7f83b165...e412                   Creator: Dr. A. K. Sharma (2024)            |\n"
            "|  Words: 4,820 | Size: 1.2 MB                License: Creative Commons CC-BY-4.0         |\n"
            "|                                                                                         |\n"
            "|  SIDE-BY-SIDE FORENSIC EXCERPT COMPARISON:                                              |\n"
            "|  +---------------------------------------+  +----------------------------------------+  |\n"
            "|  | TARGET EXCERPT (STUDENT SUBMISSION)   |  | REFERENCE EXCERPT (AUTHORIZED SOURCE)  |  |\n"
            "|  +---------------------------------------+  +----------------------------------------+  |\n"
            "|  | [== The governance of autonomous AI ==]  | [== The governance of autonomous AI ==]  |\n"
            "|  | [== systems requires multi-layered  ==]  | [== systems requires multi-layered  ==]  |\n"
            "|  | [== verification of algorithmic     ==]  | [== verification of algorithmic     ==]  |\n"
            "|  | [== transparency, auditability,     ==]  | [== transparency, auditability,     ==]  |\n"
            "|  | [== and cryptographic non-repud.   ==]  | [== and cryptographic non-repud.   ==]  |\n"
            "|  +---------------------------------------+  +----------------------------------------+  |\n"
            "|                                                                                         |\n"
            "|  ACTIONS:  [ Download Certified PDF Dossier ]  [ Inspect Evidence Vault ]  [ Review ]   |\n"
            "+-----------------------------------------------------------------------------------------+"
        )
    },
    {
        "caption": "Figure 8.3: Evidence Vault & Verification Interface Wireframe",
        "diagram": (
            "+-----------------------------------------------------------------------------------------+\n"
            "| VARSA SHIELD AI  |  Dashboard   Text Scan   Image Scan   Vault   Reports   [Admin] (User)   |\n"
            "+-----------------------------------------------------------------------------------------+\n"
            "|  CRYPTOGRAPHIC DIGITAL EVIDENCE VAULT                                                   |\n"
            "|  Tamper-evident file preservation, SHA-256 integrity verification, and Ed25519 manifests|\n"
            "|                                                                                         |\n"
            "|  EVIDENCE DOSSIER: EVD-391B-4481                                                        |\n"
            "|  Target File: Student_Dissertation.pdf                                                  |\n"
            "|  Vault Status: [ PRESERVED & SEALED ]   |  Integrity Status: [ VERIFIED: PRISTINE ]     |\n"
            "|  Recorded SHA-256: 7f83b1652879ef410a8274d81239bf09e4128821948172635489102938475621     |\n"
            "|  Sealing Timestamp: 2026-11-10 14:22:18 UTC                                             |\n"
            "|  Ed25519 Signature: 4a9f...882c (RFC 8785 Canonical JSON Manifest)                      |\n"
            "|                                                                                         |\n"
            "|  [  VERIFY BIT-LEVEL FILE INTEGRITY NOW  ]            [  Download Preserved File  ]     |\n"
            "|                                                                                         |\n"
            "|  IMMUTABLE CHAIN OF CUSTODY AUDIT TRAIL:                                                |\n"
            "|  Timestamp (UTC)      Actor ID     IP Address        Action      Verification Result    |\n"
            "|  2026-11-10 14:22:18  Investigator 127.0.0.1         CREATED     Bitstream Sealed       |\n"
            "|  2026-11-10 14:25:04  Investigator 127.0.0.1         VIEWED      Manifest Inspected     |\n"
            "|  2026-11-10 15:02:11  Investigator 127.0.0.1         VERIFIED    SHA-256 Match: PASS    |\n"
            "+-----------------------------------------------------------------------------------------+"
        )
    }
]

for wf in CH08_WIREFRAMES:
    CH08_CONTENT["sections"].append({
        "num": "8.8.1",
        "heading": f"Interface Wireframe Architecture — {wf['caption'].split('—')[0].replace('Figure ', '').strip()}",
        "body": "The structural layout, component hierarchy, and functional controls are illustrated in the wireframe below.",
        "figure": wf
    })
