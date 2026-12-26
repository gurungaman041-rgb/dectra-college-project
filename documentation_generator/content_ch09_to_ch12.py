"""
VARSA Shield AI — Documentation Generator Content Module (Chapters 9 to 12)
Chapter 9: System Implementation
Chapter 10: AI and Copyright Detection Methodology
Chapter 11: Digital Evidence Management
Chapter 12: Security and Privacy
"""

CH09_CONTENT = {
    "chapter_number": "9",
    "title": "System Implementation",
    "sections": [
        {
            "num": "9.1",
            "heading": "Development Environment and Implementation Stack",
            "body": (
                "The engineering implementation of VARSA Shield AI was executed using modern software engineering practices, clean code "
                "principles, and rigorous component decoupling. The development environment configuration comprised:\n\n"
                "- Primary Programming Language: Python 3.10+ (64-bit).\n"
                "- Integrated Development Environment (IDE): Visual Studio Code with Python, Pylance, and SQLite extensions.\n"
                "- Source Code Version Control: Git distributed version control system with feature-branch workflows.\n"
                "- Web Application Framework: Flask 3.0.0 utilizing the Application Factory design pattern.\n"
                "- Object-Relational Mapping (ORM): SQLAlchemy 2.0.0 via Flask-SQLAlchemy 3.1.0.\n"
                "- Scientific & NLP Libraries: Scikit-Learn 1.3.0, NumPy 1.24.0, SciPy 1.11.0.\n"
                "- Computer Vision & Digital Imaging: OpenCV (opencv-python-headless 4.8.0), Pillow 10.0.0, ImageHash 4.3.0.\n"
                "- Document Extraction & Processing: PyMuPDF 1.23.0 (fitz) for PDF streams, python-docx 1.0.0 for DOCX documents.\n"
                "- Report Generation & Cryptography: ReportLab 4.0.0, qrcode 7.4.0, and cryptography 41.0.0 (Ed25519).\n"
                "- Front-End Web Technologies: Semantic HTML5, modern CSS3 custom properties (variables), vanilla JavaScript (Fetch API, DOM manipulation)."
            )
        },
        {
            "num": "9.2",
            "heading": "Application Factory and Extension Initialization",
            "body": (
                "The application architecture implements the Flask Application Factory pattern within `app.py`. This architectural pattern "
                "facilitates multi-environment configuration (Development, Testing, Production), cleanly initializes shared extensions, "
                "registers modular blueprints, and configures application-wide error handlers and context processors.\n\n"
                "The core application factory implementation is detailed in Listing 9.1."
            ),
            "code": {
                "caption": "Listing 9.1: Application Factory Pattern Implementation (`app.py`)",
                "code": (
                    "def create_app(config_name=None):\n"
                    "    if config_name is None:\n"
                    "        config_name = os.environ.get('FLASK_ENV', 'development')\n"
                    "    base_dir = Path(__file__).resolve().parent\n"
                    "    app = Flask(__name__,\n"
                    "        template_folder=str(base_dir / 'frontend' / 'templates'),\n"
                    "        static_folder=str(base_dir / 'frontend' / 'static'))\n"
                    "    cfg = config_map.get(config_name, config_map['default'])\n"
                    "    app.config.from_object(cfg)\n"
                    "    for folder_key in ['UPLOAD_FOLDER', 'REFERENCE_FOLDER', 'EVIDENCE_FOLDER',\n"
                    "                       'REPORT_FOLDER', 'BACKUP_FOLDER']:\n"
                    "        Path(app.config[folder_key]).mkdir(parents=True, exist_ok=True)\n"
                    "    db.init_app(app)\n"
                    "    login_manager.init_app(app)\n"
                    "    csrf.init_app(app)\n"
                    "    limiter.init_app(app)\n"
                    "    csrf.exempt(api_bp)\n"
                    "    csrf.exempt(analysis_bp)\n"
                    "    app.register_blueprint(landing_bp)\n"
                    "    app.register_blueprint(auth_bp)\n"
                    "    app.register_blueprint(dashboard_bp)\n"
                    "    app.register_blueprint(detection_bp)\n"
                    "    app.register_blueprint(analysis_bp)\n"
                    "    app.register_blueprint(results_bp)\n"
                    "    app.register_blueprint(evidence_bp)\n"
                    "    app.register_blueprint(history_bp)\n"
                    "    app.register_blueprint(reports_bp)\n"
                    "    app.register_blueprint(review_bp)\n"
                    "    app.register_blueprint(references_bp)\n"
                    "    app.register_blueprint(notifications_bp)\n"
                    "    app.register_blueprint(profile_bp)\n"
                    "    app.register_blueprint(admin_bp)\n"
                    "    app.register_blueprint(api_bp)\n"
                    "    return app"
                )
            }
        },
        {
            "num": "9.3",
            "heading": "Database Persistence and SQLAlchemy Models Implementation",
            "body": (
                "Database connectivity and schema mapping are implemented using Flask-SQLAlchemy in `backend/models/`. Every domain model "
                "encapsulates data integrity constraints, relationships, and domain methods.\n\n"
                "Listing 9.2 illustrates the implementation of the `User` model, demonstrating PBKDF2 password hashing, verification, "
                "and role-based authorization properties."
            ),
            "code": {
                "caption": "Listing 9.2: User Domain Model and Password Hashing (`backend/models/user.py`)",
                "code": (
                    "class User(UserMixin, db.Model):\n"
                    "    __tablename__ = 'users'\n"
                    "    id = db.Column(db.Integer, primary_key=True)\n"
                    "    full_name = db.Column(db.String(100), nullable=False)\n"
                    "    email = db.Column(db.String(120), unique=True, nullable=False, index=True)\n"
                    "    password_hash = db.Column(db.String(255), nullable=False)\n"
                    "    role = db.Column(db.String(20), default='user', nullable=False)\n"
                    "    is_active = db.Column(db.Boolean, default=True, nullable=False)\n"
                    "    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)\n"
                    "    last_login = db.Column(db.DateTime, nullable=True)\n"
                    "    login_count = db.Column(db.Integer, default=0, nullable=False)\n"
                    "\n"
                    "    def set_password(self, password):\n"
                    "        self.password_hash = generate_password_hash(\n"
                    "            password, method='pbkdf2:sha256', salt_length=16)\n"
                    "\n"
                    "    def check_password(self, password):\n"
                    "        return check_password_hash(self.password_hash, password)\n"
                    "\n"
                    "    @property\n"
                    "    def is_admin(self):\n"
                    "        return self.role == 'admin'"
                )
            }
        },
        {
            "num": "9.4",
            "heading": "Text Ingestion and Document Parsing Implementation",
            "body": (
                "Document parsing is handled by the `DocumentParser` service class in `backend/services/parser_service.py`. The parser detects "
                "the file type, validates magic bytes, and extracts normalized UTF-8 text streams from plain text, Word documents, and PDFs.\n\n"
                "Listing 9.3 illustrates the unified extraction dispatcher and PyMuPDF PDF parsing routine."
            ),
            "code": {
                "caption": "Listing 9.3: Document Parser Implementation (`backend/services/parser_service.py`)",
                "code": (
                    "class DocumentParser:\n"
                    "    @classmethod\n"
                    "    def parse_pdf_file(cls, file_path_or_bytes):\n"
                    "        text_parts = []\n"
                    "        with fitz.open(stream=file_path_or_bytes, filetype='pdf') as doc:\n"
                    "            for page_idx in range(len(doc)):\n"
                    "                page = doc[page_idx]\n"
                    "                text = page.get_text('text')\n"
                    "                if text.strip():\n"
                    "                    text_parts.append(f'[Page {page_idx+1}]\\n' + text)\n"
                    "        full_text = '\\n\\n'.join(text_parts)\n"
                    "        return full_text, len(full_text.split()), len(full_text)\n"
                    "\n"
                    "    @classmethod\n"
                    "    def extract_content(cls, file_path_or_bytes, filename):\n"
                    "        ext = Path(filename).suffix.lower()\n"
                    "        if ext in ['.txt', '.md', '.py', '.json', '.csv']:\n"
                    "            return cls.parse_text_file(file_path_or_bytes)\n"
                    "        elif ext == '.pdf':\n"
                    "            return cls.parse_pdf_file(file_path_or_bytes)\n"
                    "        elif ext == '.docx':\n"
                    "            return cls.parse_docx_file(file_path_or_bytes)\n"
                    "        elif ext in ['.png', '.jpg', '.jpeg', '.bmp', '.webp']:\n"
                    "            return cls.validate_image_file(file_path_or_bytes)"
                )
            }
        },
        {
            "num": "9.5",
            "heading": "Text Similarity Engine Implementation",
            "body": (
                "The `TextSimilarityEngine` in `backend/services/text_detection.py` implements the hybrid multi-algorithm text comparison core. "
                "It combines Scikit-Learn TF-IDF vectorization with sublinear scaling, word-level k-shingle generation ($k=4$), Jaccard containment, "
                "and paragraph-level sequence alignment.\n\n"
                "Listing 9.4 illustrates the core comparison logic and composite score calculation."
            ),
            "code": {
                "caption": "Listing 9.4: Text Similarity Engine Implementation (`backend/services/text_detection.py`)",
                "code": (
                    "class TextSimilarityEngine:\n"
                    "    def compare_documents(self, target_text, reference_text, threshold=0.30):\n"
                    "        norm_target = self.normalize_text(target_text)\n"
                    "        norm_ref = self.normalize_text(reference_text)\n"
                    "        if norm_target == norm_ref:\n"
                    "            return {'composite_score': 100.0, 'match_type': 'exact', 'risk': 'high'}\n"
                    "        tfidf_sim = self.compute_tfidf_similarity(norm_target, norm_ref)\n"
                    "        t_shingles = self.get_k_shingles(norm_target, k=4)\n"
                    "        r_shingles = self.get_k_shingles(norm_ref, k=4)\n"
                    "        jaccard_sim = self.jaccard_similarity(t_shingles, r_shingles)\n"
                    "        token_overlap = self.compute_token_containment(norm_target, norm_ref)\n"
                    "        matched_segments = self.find_paragraph_matches(norm_target, norm_ref, threshold=0.35)\n"
                    "        if matched_segments:\n"
                    "            seg_avg = sum(s['score'] for s in matched_segments) / len(matched_segments)\n"
                    "            raw_score = 0.45 * tfidf_sim + 0.35 * token_overlap + 0.20 * seg_avg\n"
                    "            composite = max(raw_score, max(s['score'] for s in matched_segments) * 0.85)\n"
                    "        else:\n"
                    "            composite = 0.55 * tfidf_sim + 0.35 * token_overlap + 0.10 * jaccard_sim\n"
                    "        return {'composite_score': round(composite, 2), 'tfidf': round(tfidf_sim, 2),\n"
                    "                'token_overlap': round(token_overlap, 2), 'segments': matched_segments[:10]}"
                )
            }
        },
        {
            "num": "9.6",
            "heading": "Image Similarity Engine Implementation",
            "body": (
                "The `ImageSimilarityEngine` in `backend/services/image_detection.py` houses the multi-algorithmic visual forensic suite. "
                "It computes 64-bit 2D-DCT Perceptual Hashes (pHash), Gradient Difference Hashes (dHash), Average Hashes (aHash), and integrates "
                "OpenCV HSV color histogram correlation and ORB keypoint matching.\n\n"
                "Listing 9.5 demonstrates the 2D-DCT perceptual hash computation and visual comparison weighting."
            ),
            "code": {
                "caption": "Listing 9.5: Image Similarity Engine Implementation (`backend/services/image_detection.py`)",
                "code": (
                    "class ImageSimilarityEngine:\n"
                    "    @staticmethod\n"
                    "    def compute_phash(img):\n"
                    "        img_gray = img.convert('L').resize((32, 32), Image.Resampling.LANCZOS)\n"
                    "        pixels = np.array(img_gray, dtype=np.float32)\n"
                    "        dct = scipy.fftpack.dct(scipy.fftpack.dct(pixels, axis=0), axis=1)\n"
                    "        dct_low = dct[:8, :8]\n"
                    "        median_val = np.median(dct_low[1:, 1:])\n"
                    "        diff = dct_low > median_val\n"
                    "        return ''.join(f'{int(\"\".join(str(int(b)) for b in row), 2):02x}' for row in diff)\n"
                    "\n"
                    "    def compare_images(self, target_img, ref_phash, ref_dhash, ref_path=None):\n"
                    "        t_phash = self.compute_phash(target_img)\n"
                    "        dist = self.hamming_distance(t_phash, ref_phash)\n"
                    "        phash_sim = max(0.0, 100.0 - (dist * 1.5625))\n"
                    "        if dist <= 6:\n"
                    "            score = max(85.0, 100.0 - (dist * 2.5))\n"
                    "        else:\n"
                    "            color_sim = self.compute_color_histogram_similarity(target_img, ref_path)\n"
                    "            orb_sim = self.compute_orb_feature_matches(target_img, ref_path)\n"
                    "            score = 0.60 * phash_sim + 0.20 * color_sim + 0.20 * orb_sim\n"
                    "        return {'similarity_score': round(score, 2), 'hamming_distance': dist}"
                )
            }
        },
        {
            "num": "9.7",
            "heading": "Asynchronous 7-Stage Pipeline Orchestration",
            "body": (
                "The core execution engine is `AnalysisPipeline` (`backend/services/analysis_pipeline.py`). The pipeline executes seven "
                "deterministic stages inside a dedicated background worker thread, updating database progress at each transition:\n"
                "- Stage 1: File Validation (Magic byte signature inspection and SHA-256 calculation).\n"
                "- Stage 2: Content Extraction (PyMuPDF, docx, or Tesseract OCR stream extraction).\n"
                "- Stage 3: Feature Fingerprinting (k-shingles set or 64-bit pHash/dHash computation).\n"
                "- Stage 4: Reference Corpus Comparison (Iterates across indexed ReferenceContent items).\n"
                "- Stage 5: Potential Match Identification (Ranks matches, creates `DetectionMatch` records).\n"
                "- Stage 6: Risk Summary Categorization (Categorizes risk: High, Potential, or None).\n"
                "- Stage 7: Evidence Sealing & Dossier Generation (Preserves file in Evidence Vault, signs manifest, compiles PDF report)."
            )
        },
        {
            "num": "9.8",
            "heading": "Cryptographic Evidence Vault Implementation",
            "body": (
                "The `EvidenceService` in `backend/services/evidence_service.py` provides tamper-evident file preservation. Upon match "
                "identification, the system copies the target file to `storage/evidence/`, computes its bit-level SHA-256 digest, constructs "
                "an RFC 8785 canonical JSON manifest, and signs it using an asymmetric Ed25519 private key.\n\n"
                "Listing 9.6 shows the canonical manifest generation and digital signing logic."
            ),
            "code": {
                "caption": "Listing 9.6: Cryptographic Evidence Sealing and Signing (`backend/services/evidence_service.py`)",
                "code": (
                    "class EvidenceService:\n"
                    "    @classmethod\n"
                    "    def preserve_evidence(cls, detection, matched_ref_id, similarity_score, user_id):\n"
                    "        evidence_id = str(uuid.uuid4())\n"
                    "        evd_path, evd_hash = FileHandler.copy_to_evidence(detection.file_path, evidence_id)\n"
                    "        manifest = {\n"
                    "            'evidence_id': evidence_id,\n"
                    "            'detection_id': detection.detection_id,\n"
                    "            'timestamp_utc': datetime.utcnow().isoformat() + 'Z',\n"
                    "            'original_filename': detection.file_name,\n"
                    "            'file_sha256': evd_hash,\n"
                    "            'file_size_bytes': detection.file_size,\n"
                    "            'matched_reference_id': matched_ref_id,\n"
                    "            'similarity_score': similarity_score\n"
                    "        }\n"
                    "        signature_hex = cls.sign_manifest(manifest)\n"
                    "        manifest['signature_ed25519'] = signature_hex\n"
                    "        record = EvidenceRecord(\n"
                    "            evidence_id=evidence_id, detection_id=detection.id, user_id=user_id,\n"
                    "            original_file_name=detection.file_name, original_file_path=evd_path,\n"
                    "            original_file_hash=evd_hash, similarity_score=similarity_score,\n"
                    "            evidence_status='preserved', integrity_verified=True,\n"
                    "            metadata_json=json.dumps(manifest, sort_keys=True))\n"
                    "        db.session.add(record)\n"
                    "        db.session.commit()\n"
                    "        cls.log_access(record.id, user_id, 'created', 'Preserved in Vault')\n"
                    "        return record"
                )
            }
        },
        {
            "num": "9.9",
            "heading": "Courtroom-Grade PDF Report Generation Implementation",
            "body": (
                "The `ReportGeneratorService` in `backend/services/report_service.py` programmatically compiles formal, audit-grade forensic "
                "PDF reports using ReportLab. The generator builds multi-page documents comprising:\n"
                "1. Header Banner: VARSA Shield branding, generation timestamp, and report UUID.\n"
                "2. Dynamic QR Verification Code: Renders a vector QR code encoding `VARSA-SHIELD-AI://VERIFY/{detection_id}`.\n"
                "3. Risk Classification Banner: Color-coded visual alert reflecting the risk band.\n"
                "4. Target Asset Specification: Complete forensic file table with bit-level SHA-256 digests and word/character counts.\n"
                "5. Reference Matches & Diff Excerpts: Highlighting matched passages, rights-holder attribution, and license provenance.\n"
                "6. Legal Disclaimer: Clear notification affirming that the document provides probabilistic mathematical analysis and requires "
                "qualified human legal review."
            )
        }
    ]
}

CH10_CONTENT = {
    "chapter_number": "10",
    "title": "AI and Copyright Detection Methodology",
    "sections": [
        {
            "num": "10.1",
            "heading": "Theoretical Foundations of AI-Assisted Copyright Analysis",
            "body": (
                "The scientific application of artificial intelligence in copyright intelligence rests on establishing quantitative similarity "
                "metrics between unstructured digital assets. In jurisprudence, establishing copyright infringement requires demonstrating "
                "'substantial similarity' between protected expression and an accused copy. However, computational algorithms do not evaluate "
                "subjective legal doctrines; instead, they compute objective mathematical distances across vector spaces and perceptual feature sets.\n\n"
                "A foundational tenet emphasized throughout VARSA Shield AI is that automated similarity detection indicates mathematical "
                "overlap, not definitive legal proof of copyright infringement. True infringement analysis involves evaluating access, fair use "
                "exceptions, and the idea-expression dichotomy—determinations that fundamentally require human intellectual and judicial reasoning."
            )
        },
        {
            "num": "10.2",
            "heading": "Text Preprocessing and Tokenization Pipeline",
            "body": (
                "Raw digital text is inherently noisy, containing formatting whitespace, inconsistent punctuation, and casing variations. "
                "The text preprocessing pipeline standardizes unstructured input before vectorization:\n\n"
                "1. Unicode and Whitespace Normalization: Normalizes diverse Unicode encodings (converting UTF-8 BOM, smart quotes, and em-dashes "
                "to ASCII equivalents) and collapses consecutive whitespace into single spaces.\n\n"
                "2. Lexical Tokenization: Decomposes running text into individual token units using regular expressions: `\\b[a-zA-Z0-9_]{2,}\\b`.\n\n"
                "3. Stopword Filtering: Removes high-frequency grammatical functional words (e.g., 'the', 'is', 'at', 'which') that carry zero "
                "semantic specificity, preventing them from skewing cosine angle measurements."
            )
        },
        {
            "num": "10.3",
            "heading": "Sublinear TF-IDF Vectorization and Cosine Similarity",
            "body": (
                "Term Frequency-Inverse Document Frequency (TF-IDF) converts textual documents into high-dimensional numerical vectors. "
                "VARSA Shield AI adopts sublinear term frequency scaling (`sublinear_tf=True`) to temper the influence of terms that occur "
                "frequently in long documents:\n\n"
                "$$\\text{TF}(t, d) = 1 + \\ln(\\text{count}(t, d)) \\quad \\text{for } \\text{count}(t, d) > 0$$\n\n"
                "Inverse Document Frequency penalizes universally common vocabulary across the corpus $D$:\n\n"
                "$$\\text{IDF}(t, D) = \\ln\\left(\\frac{1 + |D|}{1 + |\\{d \\in D : t \\in d\\}|}\\right) + 1$$\n\n"
                "The TF-IDF weight vector for document $d$ is given by $w(t, d) = \\text{TF}(t, d) \\times \\text{IDF}(t, D)$. The similarity between "
                "the target document vector $\\mathbf{u}$ and reference vector $\\mathbf{v}$ is evaluated using Cosine Similarity:\n\n"
                "$$\\text{Cosine Similarity}(\\mathbf{u}, \\mathbf{v}) = \\frac{\\mathbf{u} \\cdot \\mathbf{v}}{\\|\\mathbf{u}\\| \\|\\mathbf{v}\\|} = "
                "\\frac{\\sum_{i=1}^{n} u_i v_i}{\\sqrt{\\sum_{i=1}^{n} u_i^2} \\sqrt{\\sum_{i=1}^{n} v_i^2}}$$\n\n"
                "The resulting scalar ranges between 0.0 (orthogonal, completely distinct) and 1.0 (identical term distributions). Because cosine "
                "similarity normalizes by Euclidean vector length, it is inherently invariant to overall document length."
            )
        },
        {
            "num": "10.4",
            "heading": "Lexical Shingling and Jaccard Containment",
            "body": (
                "While TF-IDF captures global vocabulary distribution, it disregards word order. To capture contiguous verbatim copying and "
                "phrase cut-and-pastes, VARSA Shield AI implements word-level k-shingling ($k=4$). A document is transformed into a set of all "
                "overlapping contiguous 4-word sequences:\n\n"
                "$$S(d) = \\{ (w_i, w_{i+1}, w_{i+2}, w_{i+3}) \\mid 1 \\le i \\le n-3 \\}$$\n\n"
                "The Jaccard similarity coefficient measures the degree of set intersection over set union:\n\n"
                "$$J(S_1, S_2) = \\frac{|S_1 \\cap S_2|}{|S_1 \\cup S_2|}$$\n\n"
                "Furthermore, the system computes the Token Containment index, which measures what proportion of the target document's distinct "
                "lexical tokens are contained within the reference document:\n\n"
                "$$\\text{Containment}(T, R) = \\frac{|Tokens(T) \\cap Tokens(R)|}{|Tokens(T)|}$$\n\n"
                "Containment is vital for detecting asymmetric plagiarism, where a small target text is copied entirely from an expansive reference work."
            )
        },
        {
            "num": "10.5",
            "heading": "Visual Perceptual Hashing (pHash, dHash, and aHash)",
            "body": (
                "Standard cryptographic hashes (SHA-256) cannot detect modified visual imagery. VARSA Shield AI utilizes Perceptual Hashing "
                "which generates compact digital fingerprints that remain resilient under perceptual modifications:\n\n"
                "1. 2D Discrete Cosine Transform Perceptual Hashing (pHash):\n"
                "- Step 1: Scale target image to a standard 32x32 grayscale matrix using Lanczos interpolation.\n"
                "- Step 2: Compute the 2D Discrete Cosine Transform (DCT) to convert spatial luminance values into frequency components:\n"
                "$$F(u, v) = \\frac{1}{4} C(u) C(v) \\sum_{x=0}^{31} \\sum_{y=0}^{31} f(x, y) \\cos\\left[\\frac{(2x+1)u\\pi}{64}\\right] "
                "\\cos\\left[\\frac{(2y+1)v\\pi}{64}\\right]$$\n"
                "- Step 3: Extract the top-left 8x8 low-frequency matrix (representing structural contours while excluding high-frequency noise).\n"
                "- Step 4: Calculate the median value of the 64 low-frequency coefficients (excluding the DC component $F(0,0)$).\n"
                "- Step 5: Generate a 64-bit boolean hash where each bit is set to 1 if $F(u, v) > \\text{median}$, and 0 otherwise.\n\n"
                "2. Gradient Difference Hashing (dHash):\n"
                "Resizes the image to 9x8 pixels (72 pixels total) and evaluates whether pixel $P(x, y) > P(x+1, y)$, producing a 64-bit hash "
                "that tracks horizontal luminance gradients.\n\n"
                "3. Hamming Distance Evaluation:\n"
                "The distance between two 64-bit hashes $h_1$ and $h_2$ is computed via bitwise XOR followed by a population count:\n"
                "$$D_H(h_1, h_2) = \\sum_{i=1}^{64} (h_{1,i} \\oplus h_{2,i})$$\n"
                "Hamming distances $D_H \\le 6$ indicate near-identical visual assets subject to resizing or lossy compression; distances "
                "$D_H > 15$ indicate completely distinct imagery."
            )
        },
        {
            "num": "10.6",
            "heading": "Color Histogram Correlation and ORB Feature Matching",
            "body": (
                "To augment perceptual hashing, the system incorporates two advanced computer vision algorithms via OpenCV:\n\n"
                "1. HSV Color Space Histogram Correlation:\n"
                "Images are converted from RGB to the Hue-Saturation-Value (HSV) color space. A 2D histogram across Hue (50 bins) and Saturation "
                "(60 bins) is computed. The statistical correlation between the normalized histograms is evaluated using Pearson's correlation "
                "coefficient (`HISTCMP_CORREL`). This captures color palette preservation even when spatial layouts are shifted.\n\n"
                "2. Oriented FAST and Rotated BRIEF (ORB) Feature Keypoints:\n"
                "ORB detects corner keypoints using FAST (Features from Accelerated Segment Test) and computes 256-bit binary descriptors using "
                "BRIEF (Binary Robust Independent Elementary Features). Descriptors are matched using a Brute-Force Matcher (`BFMatcher`) with "
                "Hamming distance and cross-checking enabled. The number of geometrically verified keypoint correspondences enables detection "
                "of cropped, rotated, or partially occluded graphics."
            )
        },
        {
            "num": "10.7",
            "heading": "Composite Calibration and Risk Score Categorization",
            "body": (
                "VARSA Shield AI combines independent mathematical sub-metrics into a unified composite similarity percentage score:\n\n"
                "Text Composite Formulation:\n"
                "- When paragraph-level matches exist:\n"
                "$$\\text{Score}_{\\text{text}} = \\max\\left( 0.45 \\cdot \\text{TFIDF} + 0.35 \\cdot \\text{Overlap} + 0.20 \\cdot \\text{SegAvg}, "
                "0.85 \\cdot \\max(\\text{SegScore}) \\right)$$\n"
                "- When no discrete paragraph matches exceed threshold:\n"
                "$$\\text{Score}_{\\text{text}} = 0.55 \\cdot \\text{TFIDF} + 0.35 \\cdot \\text{Overlap} + 0.10 \\cdot \\text{Jaccard}$$\n\n"
                "Image Composite Formulation:\n"
                "- For near-identical matches ($D_H \\le 6$):\n"
                "$$\\text{Score}_{\\text{image}} = \\max(85.0, 100.0 - (D_H \\times 2.5))$$\n"
                "- For moderate matches ($D_H > 6$):\n"
                "$$\\text{Score}_{\\text{image}} = 0.60 \\cdot \\text{pHash} + 0.20 \\cdot \\text{ColorCorr} + 0.20 \\cdot \\text{ORBMatch}$$\n\n"
                "Risk Classification Bands:\n"
                "- High Similarity (Score >= 70.0%): Substantial lexical or visual overlap detected. Immediate investigation warranted.\n"
                "- Potential Similarity (35.0% <= Score < 70.0%): Moderate overlap or common structural passages. Manual review recommended.\n"
                "- Low Similarity (1.0% <= Score < 35.0%): Incidental phrasing or generic terminology. Minimal copyright concern.\n"
                "- No Significant Match (Score < 1.0%): Clean submission with no detectable overlap against the reference corpus."
            )
        },
        {
            "num": "10.8",
            "heading": "Evaluation Metrics and Error Analysis",
            "body": (
                "The performance of the similarity engines was evaluated across synthetic and empirical datasets using standard statistical "
                "classification metrics: Precision, Recall, F1-Score, and False Positive / False Negative analysis:\n\n"
                "$$\\text{Precision} = \\frac{TP}{TP + FP}, \\quad \\text{Recall} = \\frac{TP}{TP + FN}, \\quad "
                "F_1 = 2 \\times \\frac{\\text{Precision} \\times \\text{Recall}}{\\text{Precision} + \\text{Recall}}$$\n\n"
                "Sources of False Positives:\n"
                "1. Standard Academic Boilerplate: Disclaimers, laboratory covers, and university declaration statements produce high TF-IDF "
                "overlap unless excluded.\n"
                "2. Generic Stock Vectors & Borders: Clean geometric borders or standard corporate color palettes register moderate HSV correlation.\n\n"
                "Sources of False Negatives:\n"
                "1. Heavy Semantic Paraphrasing: Completely rewriting sentences using advanced literary synonyms without preserving word n-grams.\n"
                "2. Extreme Image Cropping: Cropping out more than 75% of an image removes low-frequency DCT components, causing pHash failure."
            )
        }
    ]
}

CH11_CONTENT = {
    "chapter_number": "11",
    "title": "Digital Evidence Management",
    "sections": [
        {
            "num": "11.1",
            "heading": "Principles of Digital Forensics and Evidence Integrity",
            "body": (
                "In digital copyright investigations, identifying similarity is merely the preliminary investigative step. For findings to "
                "possess evidentiary credibility in academic disciplinary hearings or commercial dispute resolution, the system must adhere "
                "to core digital forensics principles: authenticity, integrity, non-repudiation, and auditability.\n\n"
                "Governed conceptually by international standards such as ISO/IEC 27037 (Guidelines for identification, collection, acquisition "
                "and preservation of digital evidence), digital evidence management requires that digital objects remain pristine, tamper-evident, "
                "and accompanied by an unbroken chain of custody from the moment of acquisition."
            )
        },
        {
            "num": "11.2",
            "heading": "Evidence Collection and Ingestion Isolation",
            "body": (
                "When an investigator flags a target file for evidence preservation, VARSA Shield AI immediately executes physical and logical "
                "isolation:\n"
                "1. Vault Copying: The file is duplicated from the working `storage/uploads/` directory into the isolated `storage/evidence/` "
                "vault. The preserved file is renamed with a strict non-colliding format: `EVD_{evidence_id}_{original_name}`.\n"
                "2. File System Permission Hardening: On Unix/Linux systems, the preserved file's permissions are set to read-only (`chmod 0444`), "
                "preventing accidental modification or in-place overwriting by application processes.\n"
                "3. Decoupling from Working State: The evidence file is physically severed from the original scan record; subsequent deletion "
                "or modification of the uploaded scan item does not alter the preserved vault artifact."
            )
        },
        {
            "num": "11.3",
            "heading": "Cryptographic Hash-Based Integrity Verification",
            "body": (
                "Integrity verification utilizes the Secure Hash Algorithm 256-bit (SHA-256), standardized under FIPS PUB 180-4. At the instant "
                "of evidence sealing, the system calculates the 64-character hexadecimal SHA-256 digest by streaming the file in chunked 64KB "
                "buffers (`hashlib.sha256()`).\n\n"
                "The calculated hash is permanently recorded within the `evidence_records` database table. The platform provides a one-click "
                "interactive verification endpoint (`POST /evidence/<id>/verify`). When triggered, the server reads the evidence file directly "
                "from disk, recalculates its SHA-256 digest in real time, and performs a strict bitwise comparison with the recorded hash. "
                "If even a single byte has been altered, the verification fails immediately, alerting the investigator to evidence tampering."
            )
        },
        {
            "num": "11.4",
            "heading": "Asymmetric Digital Signatures (Ed25519) and Canonical Manifests",
            "body": (
                "To guarantee non-repudiation and prevent database tampering, VARSA Shield AI incorporates Ed25519 asymmetric digital signatures "
                "(Edwards-curve Digital Signature Algorithm over Curve25519):\n\n"
                "1. RFC 8785 Canonical JSON Manifest: Prior to signing, all evidence metadata (Evidence UUID, Target SHA-256, UTC Timestamp, "
                "Matched Reference ID, Similarity Score) is serialized into canonical JSON adhering to RFC 8785. Keys are sorted lexicographically "
                "and whitespace is stripped, preventing false signature mismatches caused by trivial JSON formatting variations.\n\n"
                "2. Ed25519 Signing: The canonical byte stream is signed using the system's local Ed25519 private key. Ed25519 provides 128-bit "
                "security with extreme verification speed and complete immunity to side-channel timing attacks. If the `cryptography` library "
                "is absent, the system gracefully falls back to an HMAC-SHA256 signature scheme."
            )
        },
        {
            "num": "11.5",
            "heading": "Chain of Custody and Audit Trail Maintenance",
            "body": (
                "A vital component of digital evidence management is the Chain of Custody—a chronological paper or digital trail documenting "
                "the custody, control, transfer, analysis, and disposition of physical or electronic evidence.\n\n"
                "VARSA Shield AI enforces an immutable audit trail within the `evidence_access_logs` database table. Every interaction with an "
                "evidence file—including creation, viewing, downloading, verification, and attempted deletion—automatically logs an append-only "
                "audit record recording the Evidence ID, User ID, Action Type, Client IP Address, and UTC Timestamp. Evidence records cannot be "
                "hard-deleted by standard users; soft-deletion simply sets `evidence_status = 'deleted'` while permanently retaining the file "
                "and its custody history."
            )
        },
        {
            "num": "11.6",
            "heading": "Forensic & Legal Limitations of the Evidence Module",
            "body": (
                "In strict adherence to academic documentation guidelines, the legal and forensic limitations of the evidence subsystem must be "
                "formally articulated:\n\n"
                "- Absence of Hardware Write-Blockers: Forensic data acquisition was executed on standard workstation storage without specialized "
                "forensic hardware write-blockers (e.g., Tableau bridges).\n"
                "- Non-Certified Laboratory Environment: The software has not been certified under ISO/IEC 17025 accreditation for digital forensic "
                "testing laboratories.\n"
                "- Evidentiary Admissibility Notice: While the cryptographic SHA-256 hashes and Ed25519 signatures provide verifiable bit-level "
                "authenticity, the admissibility of digital evidence in a court of law remains subject to the relevant statutory provisions of the "
                "jurisdiction (e.g., Section 65B of the Indian Evidence Act 1872 or Federal Rule of Evidence 902 in the United States), which require "
                "sworn certificates executed by qualified forensic examiners."
            )
        }
    ]
}

CH12_CONTENT = {
    "chapter_number": "12",
    "title": "Security and Privacy",
    "sections": [
        {
            "num": "12.1",
            "heading": "Threat Modeling and Security Architecture",
            "body": (
                "The security architecture of VARSA Shield AI is designed around defense-in-depth principles. Because the application handles "
                "sensitive academic manuscripts, proprietary software code, and confidential brand assets, the threat model identifies four "
                "primary attack vectors:\n"
                "1. Unauthorized File Access & Privilege Escalation: Attackers attempting to view other investigators' scan results or evidence files.\n"
                "2. Malicious File Upload Attacks: Attackers attempting to upload executable shell scripts disguised as documents or images.\n"
                "3. Cross-Site Request Forgery (CSRF) & Session Hijacking: Attackers attempting to hijack authenticated user sessions.\n"
                "4. Denial of Service (DoS): Attackers attempting to exhaust server memory and disk space through massive file uploads."
            )
        },
        {
            "num": "12.2",
            "heading": "Authentication Security and Password Protection",
            "body": (
                "User authentication is reinforced through multiple layers of cryptographic defense:\n"
                "- Password Hashing: Implements the PBKDF2 (Password-Based Key Derivation Function 2) standard with HMAC-SHA256 and a 16-byte "
                "cryptographically secure random salt generated via `secrets.token_hex()`. Plaintext passwords are never stored, logged, or cached.\n"
                "- Complexity Enforcement: Registration enforces a minimum password length of 8 characters with mandatory confirmation matching.\n"
                "- Rate Limiting: Authentication endpoints are protected by Flask-Limiter, capping login attempts to 10 per minute per IP address "
                "to completely neutralize brute-force credential stuffing attacks."
            )
        },
        {
            "num": "12.3",
            "heading": "Session Management and CSRF Defense",
            "body": (
                "Session security is managed by Flask-Login and Werkzeug with hardened cookie attributes:\n"
                "- `SESSION_COOKIE_HTTPONLY = True`: Blocks JavaScript client-side access to session cookies, mitigating Cross-Site Scripting (XSS) "
                "cookie theft.\n"
                "- `SESSION_COOKIE_SAMESITE = 'Lax'`: Mitigates Cross-Site Request Forgery by ensuring session cookies are not transmitted during "
                "cross-origin sub-requests.\n"
                "- WTF-CSRF Protection: All state-changing HTML forms embed unique, cryptographically signed CSRF tokens generated via `Flask-WTF`. "
                "The server validates the token against the user's active session prior to processing POST requests."
            )
        },
        {
            "num": "12.4",
            "heading": "Input Validation and File Upload Hardening",
            "body": (
                "File upload handling implements rigorous multi-tier defense against remote code execution and directory traversal:\n\n"
                "1. Magic Byte Signature Validation: The application inspects the initial byte headers of uploaded files to confirm true MIME types, "
                "blocking malicious executables renamed with benign extensions (e.g., an `.exe` file renamed to `.pdf`):\n"
                "- PDF: Header must begin with `%PDF-` (`0x25 0x50 0x44 0x46 0x2D`).\n"
                "- PNG: Header must begin with `\\x89PNG\\r\\n\\x1a\\n` (`0x89 0x50 0x4E 0x47`).\n"
                "- JPEG: Header must begin with `\\xff\\xd8\\xff` (`0xFF 0xD8 0xFF`).\n"
                "- DOCX: Header must begin with `PK\\x03\\x04` (Zip container signature).\n\n"
                "2. Randomized Safe Filename Generation: Uploaded files are renamed using `werkzeug.utils.secure_filename()`, truncated to 30 base "
                "characters, and concatenated with a cryptographically secure random hexadecimal token: `{prefix}_{token}_{safe_base}{ext}`. "
                "This prevents directory traversal (`../../etc/passwd`) and filename collision overwrites.\n\n"
                "3. Strict Size Capping: Inbound HTTP request payloads are strictly restricted to 50MB (`MAX_CONTENT_LENGTH = 50 * 1024 * 1024`), "
                "preventing Out-Of-Memory (OOM) denial-of-service conditions."
            )
        },
        {
            "num": "12.5",
            "heading": "Role-Based Access Control and Object Ownership",
            "body": (
                "Access control separates regular Investigators from System Administrators:\n"
                "- Route-Level Protection: All dashboard and forensic routes enforce the `@login_required` decorator. Administrative routes "
                "enforce the custom `@admin_required` decorator, blocking unauthorized users with HTTP 403 Forbidden redirects.\n"
                "- Object-Level Ownership Scoping: All database queries for scans, evidence records, and reports utilize the `filter_user()` "
                "query helper. Administrators can inspect global data; regular investigators are strictly quarantined to records where `user_id == current_user.id`."
            )
        },
        {
            "num": "12.6",
            "heading": "Data Privacy and GDPR Article 17 Erasure",
            "body": (
                "Privacy by design is a core tenet of VARSA Shield AI:\n"
                "- Zero External Telemetry: The software operates 100% offline; zero telemetry, document snippets, or metadata are transmitted "
                "to external servers.\n"
                "- GDPR Article 17 (Right to Erasure): Authenticated users can invoke self-service account deletion via `POST /profile/delete-account`. "
                "Upon entering their password and typing the explicit confirmation phrase 'DELETE MY ACCOUNT', the system initiates a cascading delete "
                "that purges all user detections, analysis jobs, evidence records, and user credentials from the database and disk storage."
            )
        }
    ]
}


# Append workflow diagrams to Chapter 10 and Chapter 11
CH10_WORKFLOW = {
    "caption": "Figure 10.1: Deterministic 7-Stage Multi-Modal Analysis Pipeline Workflow",
    "diagram": (
        "+-----------------------------------------------------------------------------------------+\n"
        "|                    VARSA SHIELD AI — 7-STAGE ANALYSIS PIPELINE WORKFLOW                 |\n"
        "+-----------------------------------------------------------------------------------------+\n"
        "|                                                                                         |\n"
        "|  [STAGE 1: FILE VALIDATION]                                                             |\n"
        "|  * Magic byte header inspection (%PDF-, PNG, JPG, PK ZIP)                               |\n"
        "|  * 50MB file size ceiling check & chunked 64KB SHA-256 calculation                      |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 2: CONTENT EXTRACTION]                                                          |\n"
        "|  * Text Ingest: PyMuPDF page stream / python-docx paragraph & table extractor           |\n"
        "|  * Image Ingest: Pillow verification / Tesseract contrast-enhanced OCR (if available)    |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 3: CONTENT FINGERPRINTING]                                                      |\n"
        "|  * Text Modality: Extract word-level k-shingles ($k=4$) & vocabulary frequency table     |\n"
        "|  * Image Modality: Compute 64-bit 2D-DCT pHash, dHash gradient, and aHash mean vector   |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 4: REFERENCE COMPARISON]                                                        |\n"
        "|  * Query active ReferenceContent catalog from SQLite persistence                        |\n"
        "|  * Evaluate Sublinear TF-IDF Cosine & Jaccard Containment (Text)                        |\n"
        "|  * Evaluate Hamming Distance, HSV Histogram & ORB Keypoints (Images)                    |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 5: POTENTIAL MATCH IDENTIFICATION]                                              |\n"
        "|  * Filter candidates exceeding sensitivity threshold (default: 30%)                     |\n"
        "|  * Extract side-by-side matching excerpts via SequenceMatcher alignment                 |\n"
        "|  * Persist ranked DetectionMatch records with rights-holder attribution                 |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 6: SUMMARY CATEGORIZATION]                                                      |\n"
        "|  * Compute final composite similarity percentage score                                  |\n"
        "|  * Assign Risk Band: High (>=70%), Potential (35-69%), Low (1-34%), None (0%)           |\n"
        "|                     |                                                                   |\n"
        "|                     v                                                                   |\n"
        "|  [STAGE 7: EVIDENCE VAULT & REPORTING]                                                  |\n"
        "|  * Copy target asset to isolated Evidence Vault with non-overwriting identifier         |\n"
        "|  * Build RFC 8785 canonical JSON manifest & apply Ed25519 digital signature             |\n"
        "|  * Compile certified PDF forensic dossier with embedded verification QR code            |\n"
        "|  * Dispatch in-app notification & mark AnalysisJob 'completed'                          |\n"
        "+-----------------------------------------------------------------------------------------+"
    )
}

CH11_ARCHITECTURE = {
    "caption": "Figure 11.1: Cryptographic Evidence Sealing & Chain of Custody Architecture",
    "diagram": (
        "+-----------------------------------------------------------------------------------------+\n"
        "|                 CRYPTOGRAPHIC EVIDENCE VAULT & CHAIN OF CUSTODY ARCHITECTURE             |\n"
        "+-----------------------------------------------------------------------------------------+\n"
        "|                                                                                         |\n"
        "|  Target File Ingested            Physical Vault Isolation           Cryptographic Sealing|\n"
        "|  (storage/uploads/)              (storage/evidence/)                                    |\n"
        "|         |                                |                                  |           |\n"
        "|         | Copy File                      |                                  |           |\n"
        "|         +------------------------------->|                                  |           |\n"
        "|                                          |                                  |           |\n"
        "|                                          |-- Compute Bit-Level SHA-256 ---->|           |\n"
        "|                                          |   Chunked 64KB Stream Hashing    |           |\n"
        "|                                          |                                  v           |\n"
        "|                                          |                   +-------------------------+|\n"
        "|                                          |                   | RFC 8785 Canonical JSON ||\n"
        "|                                          |                   | Evidence Manifest       ||\n"
        "|                                          |                   | * Evidence UUID         ||\n"
        "|                                          |                   | * Detection ID          ||\n"
        "|                                          |                   | * Target SHA-256        ||\n"
        "|                                          |                   | * UTC Timestamp         ||\n"
        "|                                          |                   | * Reference ID          ||\n"
        "|                                          |                   +-------------------------+|\n"
        "|                                          |                                  |           |\n"
        "|                                          |                                  v           |\n"
        "|                                          |                   +-------------------------+|\n"
        "|                                          |                   | Ed25519 Asymmetric      ||\n"
        "|                                          |                   | Digital Signature       ||\n"
        "|                                          |                   +-------------------------+|\n"
        "|                                          |                                  |           |\n"
        "|                                          v                                  v           |\n"
        "|                         +---------------------------------+  +-------------------------+|\n"
        "|                         | Immutable Evidence Record (DB)  |  | Immutable Access Log    ||\n"
        "|                         | * evidence_status: 'preserved'  |  | * Action: CREATED       ||\n"
        "|                         | * integrity_verified: True      |  | * IP: 127.0.0.1         ||\n"
        "|                         | * last_verified_at: utcnow()    |  | * Actor: Investigator   ||\n"
        "|                         +---------------------------------+  +-------------------------+|\n"
        "|                                          |                                              |\n"
        "|                                          | On Verification Request                      |\n"
        "|                                          v                                              |\n"
        "|                         [ Re-read Disk File -> Compute SHA-256 == Recorded SHA-256? ]   |\n"
        "|                                /                                      \\                 |\n"
        "|                          [MATCH: PASS]                          [MISMATCH: TAMPERED]    |\n"
        "|                                v                                       v                |\n"
        "|                         Status: Pristine                        Status: Compromised     |\n"
        "+-----------------------------------------------------------------------------------------+"
    )
}

CH10_CONTENT["sections"].append({
    "num": "10.7.1",
    "heading": "Pipeline Workflow Architecture Diagram",
    "body": "The complete operational flow of the 7-stage multi-modal similarity analysis pipeline is illustrated below.",
    "figure": CH10_WORKFLOW
})

CH11_CONTENT["sections"].append({
    "num": "11.5.1",
    "heading": "Evidence Sealing Architecture Diagram",
    "body": "The physical isolation, canonical serialization, digital signing, and verification lifecycle of the evidence vault is illustrated below.",
    "figure": CH11_ARCHITECTURE
})
