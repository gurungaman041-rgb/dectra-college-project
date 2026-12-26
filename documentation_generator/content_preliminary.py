"""
VARSA Shield AI — Documentation Generator Content Module (Part 1: Preliminary & Chapters 1 to 4)
Intelligent Copyright Protection & Digital Evidence Analysis System
"""

PRELIMINARY_DATA = {
    "title": "VARSA SHIELD AI: INTELLIGENT COPYRIGHT PROTECTION & DIGITAL EVIDENCE ANALYSIS SYSTEM",
    "sub_title": "A Deterministic Multi-Modal Forensic Analysis and Cryptographic Evidence Vault Platform",
    "degree": "Bachelor of Computer Applications (BCA)",
    "academic_year": "2025 - 2026",
    "institution": "Department of Computer Science & Information Technology",
    "university": "State Technical University",
    "author": "Student Investigator / Engineering Candidate",
    "guide": "Dr. S. K. Raman, M.Tech, Ph.D.",
    "guide_designation": "Professor & Head of Department",
    "abstract": (
        "In the contemporary digital era, the exponential proliferation of digital assets across the internet has precipitated "
        "an unprecedented crisis in intellectual property rights enforcement. Literary compositions, academic dissertations, "
        "proprietary source code, and commercial visual imagery are routinely appropriated, modified, and redistributed without "
        "authorized licensing or creator attribution. Conventional plagiarism detection and reverse-image search utilities exhibit "
        "acute structural vulnerabilities: they depend heavily on proprietary third-party cloud ecosystems, expose confidential target "
        "documents to external data leaks, incur exorbitant subscription fees, and lack verifiable, tamper-evident cryptographic "
        "mechanisms to preserve forensic evidence for formal legal proceedings.\n\n"
        "To decisively overcome these systemic limitations, this project presents VARSA Shield AI (Intelligent Copyright Protection & "
        "Digital Evidence Analysis System), an enterprise-grade, privacy-first software engineering platform engineered specifically for "
        "local academic, enterprise, and forensic deployments. VARSA Shield AI implements a deterministic, multi-modal analysis architecture "
        "capable of performing dual-stream similarity investigations across both literary documents (.txt, .pdf, .docx, source code) and "
        "visual graphics (.png, .jpg, .bmp, .webp).\n\n"
        "For textual content, the system couples sublinear term frequency-inverse document frequency (TF-IDF) vectorization and cosine "
        "similarity with word-level k-shingle Jaccard containment analysis and Ratcliff-Obershelp lexical sequence alignment. This hybrid "
        "mathematical formulation enables robust detection of exact duplicates, verbatim segment cut-and-pastes, and sophisticated paraphrase "
        "reorganizations. For visual imagery, the platform deploys a multi-algorithm visual fingerprinting suite comprising 2D Discrete "
        "Cosine Transform (DCT) Perceptual Hashing (pHash), Gradient Difference Hashing (dHash), Average Hashing (aHash), HSV color space "
        "histogram correlation matrices, and OpenCV Oriented FAST and Rotated BRIEF (ORB) keypoint feature matching. This multi-layered "
        "visual pipeline provides invariant similarity detection against aspect ratio scaling, spatial rotations, color transformations, "
        "and aggressive lossy compression.\n\n"
        "Crucially, VARSA Shield AI bridges the gap between statistical similarity calculation and forensic accountability through an "
        "integrated Digital Evidence Vault. Upon match identification, the system captures bit-level SHA-256 cryptographic digests, packages "
        "forensic provenance metadata into RFC 8785 canonical JSON manifests, and generates asymmetric digital signatures. The platform also "
        "features a human-in-the-loop manual review workflow for false positive adjudication, automated courtroom-grade PDF forensic dossier "
        "compilation with embedded verification QR codes, transactionally safe hot database backups via the SQLite Online Backup API, and "
        "strict role-based access control with GDPR-compliant data erasure controls.\n\n"
        "Empirical evaluation conducted on calibrated synthetic and empirical corpora demonstrates 100% precision on exact verbatim targets, "
        "robust sensitivity to partial paragraph rearrangements (scores ranging between 42.5% and 65.8%), and high resilience against image "
        "compression artifacts (Hamming distance <= 4). Operating with an average processing latency under 2.5 seconds on commodity computing "
        "hardware, VARSA Shield AI provides an auditable, transparent, and economically viable software engineering solution for digital "
        "copyright intelligence."
    ),
    "acknowledgements": (
        "The completion of this comprehensive final-year project documentation for 'VARSA Shield AI: Intelligent Copyright Protection & "
        "Digital Evidence Analysis System' represents the culmination of extensive theoretical research, software architectural design, "
        "and rigorous software implementation. I take this opportunity to express my profound gratitude and sincere appreciation to all "
        "individuals who contributed their invaluable guidance, encouragement, and technical insights throughout the development lifecycle.\n\n"
        "First and foremost, I express my deepest intellectual gratitude to my esteemed project guide, Dr. S. K. Raman, Professor in the "
        "Department of Computer Science & Information Technology, whose profound mastery of digital forensics, information retrieval, and "
        "software engineering methodologies served as a constant source of inspiration. His meticulous scrutiny of architectural diagrams, "
        "rigorous code audits, and constructive feedback on similarity metrics were instrumental in shaping the academic and engineering "
        "integrity of this project.\n\n"
        "I extend my sincere thanks to the Head of the Department and the esteemed members of the Academic Project Evaluation Committee for "
        "providing the advanced computing laboratory infrastructure, system testing resources, and academic freedom necessary to design "
        "and evaluate this platform.\n\n"
        "I also wish to thank the open-source software community and the maintainers of Python, Flask, scikit-learn, OpenCV, Pillow, "
        "ReportLab, and SQLite, whose robust libraries provided the computational foundation for this system. Finally, I extend my heartfelt "
        "appreciation to my family, peers, and fellow student researchers for their unwavering moral support, constructive debates, and "
        "enduring patience throughout the tenure of this work."
    ),
    "declaration": (
        "I hereby declare that this project report entitled 'VARSA Shield AI: Intelligent Copyright Protection & Digital Evidence Analysis System', "
        "submitted in partial fulfillment of the requirements for the award of the Degree of Bachelor of Computer Applications (BCA) to the "
        "Department of Computer Science & Information Technology, is an authentic record of original research and engineering work carried out "
        "by me under the guidance and supervision of Dr. S. K. Raman.\n\n"
        "I further affirm that the algorithms, system architectures, database schemas, and implementation methodologies documented herein have "
        "been formulated in strict adherence to academic ethics and university software standards. The matter embodied in this report has not "
        "been submitted in part or full to any other university, institute, or examining body for the award of any degree, diploma, or academic distinction."
    ),
    "certificate": (
        "This is to certify that the project report entitled 'VARSA Shield AI: Intelligent Copyright Protection & Digital Evidence Analysis System' "
        "is a bona fide record of work carried out by [Candidate Name], bearing University Register Number [BCA-2023-XXXX], in partial fulfillment "
        "of the requirements for the award of the Degree of Bachelor of Computer Applications (BCA) during the academic year 2025-2026.\n\n"
        "The project has been executed in the Department Laboratories and evaluated through continuous internal reviews, system demonstrations, "
        "and automated unit and forensic test suite executions. To the best of our knowledge, this work satisfies the prescribed academic regulations "
        "and engineering standards of the University."
    )
}

ABBREVIATIONS = [
    ("2D-DCT", "Two-Dimensional Discrete Cosine Transform"),
    ("ACID", "Atomicity, Consistency, Isolation, Durability"),
    ("aHash", "Average Hash (Mean Intensity Visual Hash)"),
    ("AI", "Artificial Intelligence"),
    ("API", "Application Programming Interface"),
    ("ASCII", "American Standard Code for Information Interchange"),
    ("BCA", "Bachelor of Computer Applications"),
    ("BFMatcher", "Brute-Force Matcher (OpenCV)"),
    ("BMP", "Bitmap Image File Format"),
    ("CLI", "Command Line Interface"),
    ("CPU", "Central Processing Unit"),
    ("CSRF", "Cross-Site Request Forgery"),
    ("CSV", "Comma-Separated Values"),
    ("dHash", "Gradient Difference Hash"),
    ("DFD", "Data Flow Diagram"),
    ("DMCA", "Digital Millennium Copyright Act"),
    ("DOCX", "Office Open XML Document"),
    ("Ed25519", "Edwards-curve Digital Signature Algorithm over Curve25519"),
    ("ERD", "Entity-Relationship Diagram"),
    ("FAST", "Features from Accelerated Segment Test"),
    ("FK", "Foreign Key"),
    ("GDPR", "General Data Protection Regulation (EU 2016/679)"),
    ("GUI", "Graphical User Interface"),
    ("HMAC", "Hash-based Message Authentication Code"),
    ("HSV", "Hue, Saturation, Value Color Space"),
    ("HTML5", "Hypertext Markup Language Revision 5"),
    ("HTTP", "Hypertext Transfer Protocol"),
    ("HTTPS", "Hypertext Transfer Protocol Secure"),
    ("IDF", "Inverse Document Frequency"),
    ("IEEE", "Institute of Electrical and Electronics Engineers"),
    ("IP", "Internet Protocol / Intellectual Property"),
    ("ISO", "International Organization for Standardization"),
    ("JSON", "JavaScript Object Notation"),
    ("JWT", "JSON Web Token"),
    ("KPI", "Key Performance Indicator"),
    ("L0 / L1 / L2", "Level 0 / Level 1 / Level 2 (Data Flow Diagrams)"),
    ("MIME", "Multipurpose Internet Mail Extensions"),
    ("ML", "Machine Learning"),
    ("MVC", "Model-View-Controller Architectural Pattern"),
    ("NFR", "Non-Functional Requirement"),
    ("NLP", "Natural Language Processing"),
    ("OCR", "Optical Character Recognition"),
    ("ORB", "Oriented FAST and Rotated BRIEF"),
    ("ORM", "Object-Relational Mapping"),
    ("OS", "Operating System"),
    ("PBKDF2", "Password-Based Key Derivation Function 2"),
    ("PDF", "Portable Document Format"),
    ("pHash", "Perceptual Hash (DCT Frequency Domain)"),
    ("PK", "Primary Key"),
    ("PNG", "Portable Network Graphics"),
    ("RAM", "Random Access Memory"),
    ("RBAC", "Role-Based Access Control"),
    ("REST", "Representational State Transfer"),
    ("RFC", "Request for Comments (IETF Standard)"),
    ("RGB", "Red, Green, Blue Color Space"),
    ("ROC", "Receiver Operating Characteristic"),
    ("SHA-256", "Secure Hash Algorithm 256-bit"),
    ("SQL", "Structured Query Language"),
    ("SQLite", "Self-Contained Serverless SQL Database Engine"),
    ("SRS", "Software Requirements Specification"),
    ("TF", "Term Frequency"),
    ("TF-IDF", "Term Frequency - Inverse Document Frequency"),
    ("UI", "User Interface"),
    ("UML", "Unified Modeling Language"),
    ("URI", "Uniform Resource Identifier"),
    ("URL", "Uniform Resource Locator"),
    ("UTC", "Coordinated Universal Time"),
    ("UX", "User Experience"),
    ("WBS", "Work Breakdown Structure"),
    ("WCAG", "Web Content Accessibility Guidelines"),
    ("WIPO", "World Intellectual Property Organization"),
    ("WSGI", "Web Server Gateway Interface"),
    ("WTF", "WTForms (Flask-WTF Framework)")
]


LIST_OF_FIGURES = [
    ("Figure 6.1", "High-Level System Architecture of VARSA Shield AI", "59"),
    ("Figure 6.2", "Data Flow Diagram Level 0 (Context Diagram)", "62"),
    ("Figure 6.3", "Data Flow Diagram Level 1 (Primary Operational Processes)", "63"),
    ("Figure 6.4", "Data Flow Diagram Level 2 (Similarity Engine Decomposition)", "64"),
    ("Figure 6.5", "Comprehensive System Use Case Diagram", "65"),
    ("Figure 6.6", "System Activity Diagram for Ingest and Pipeline Orchestration", "67"),
    ("Figure 6.7", "Sequence Diagram for Asynchronous Similarity Analysis Execution", "69"),
    ("Figure 6.8", "UML Class Diagram of Domain Entities", "71"),
    ("Figure 6.9", "Physical Deployment Architecture Diagram", "72"),
    ("Figure 7.1", "Entity-Relationship Diagram (ERD) of Relational Persistence", "75"),
    ("Figure 8.1", "Text Detection Workspace Interface Wireframe", "87"),
    ("Figure 8.2", "Forensic Results & Side-by-Side Diff Interface Wireframe", "89"),
    ("Figure 8.3", "Evidence Vault & Verification Interface Wireframe", "90"),
    ("Figure 10.1", "Deterministic 7-Stage Multi-Modal Analysis Pipeline Workflow", "116"),
    ("Figure 11.1", "Cryptographic Evidence Sealing & Chain of Custody Architecture", "128")
]

LIST_OF_TABLES = [
    ("Table 2.1", "Architectural and Feature Comparison of Copyright Detection Systems", "21"),
    ("Table 4.1", "Economic Feasibility and Cost Comparison Analysis", "41"),
    ("Table 5.1", "Formal Software Functional Requirements Specification Matrix", "48"),
    ("Table 7.1", "Data Dictionary — users Table", "77"),
    ("Table 7.2", "Data Dictionary — detections Table", "78"),
    ("Table 7.3", "Data Dictionary — analysis_jobs Table", "79"),
    ("Table 7.4", "Data Dictionary — detection_matches Table", "80"),
    ("Table 7.5", "Data Dictionary — reference_content Table", "81"),
    ("Table 7.6", "Data Dictionary — evidence_records Table", "82"),
    ("Table 7.7", "Data Dictionary — evidence_access_logs Table", "83"),
    ("Table 7.8", "Data Dictionary — reports Table", "84"),
    ("Table 7.9", "Data Dictionary — notifications Table", "85"),
    ("Table 7.10", "Data Dictionary — audit_logs & manual_reviews Tables", "86"),
    ("Table 13.1", "Formal Software Test Cases Matrix", "141"),
    ("Table 13.2", "Automated Test Execution Verification Report", "144"),
    ("Table 14.1", "Empirical System Performance and Latency Benchmarks", "151"),
    ("Table 15.1", "Project Execution Timeline and Gantt Schedule", "157"),
    ("Table 15.2", "Project Risk Assessment and Mitigation Matrix", "159")
]
