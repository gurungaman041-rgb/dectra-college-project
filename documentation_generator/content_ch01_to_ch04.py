"""
VARSA Shield AI — Documentation Generator Content Module (Chapters 1 to 4)
Chapter 1: Introduction
Chapter 2: Literature Review
Chapter 3: Existing and Proposed System
Chapter 4: Feasibility Study
"""

CH01_CONTENT = {
    "chapter_number": "1",
    "title": "Introduction",
    "sections": [
        {
            "num": "1.1",
            "heading": "Background of the Study",
            "body": (
                "The 21st century has witnessed an extraordinary transition from physical documentation to ubiquitous digital information "
                "ecosystems. The democratization of high-speed broadband, interconnected cloud repositories, collaborative developer platforms, "
                "and digital content networks has revolutionized the speed and volume of creative production. Authors, computer programmers, "
                "graphic artists, photographers, and academic researchers produce millions of gigabytes of original creative works daily. "
                "However, this unprecedented ease of publication and data transmission has also produced an equally profound dilemma: the "
                "unauthorized, frictionless, and rampant duplication of digital intellectual property.\n\n"
                "Unlike tangible property, digital intellectual assets can be replicated with perfect fidelity at near-zero marginal cost. A single "
                "literary manuscript, technical research paper, commercial software repository, or digital brand asset can be copied, altered, "
                "and distributed across thousands of channels in seconds. In contemporary software development, whole software algorithms and "
                "proprietary libraries are extracted and reused without adherence to open-source licenses or proprietary rights. In literary "
                "and educational spheres, academic papers and publications are systematically copied using synonym-substitution tools and "
                "automated rewriters. In visual industries, commercial graphics, digital logos, and stock imagery are modified through cropping, "
                "rescaling, and filtering to evade rudimentary copyright filters.\n\n"
                "Consequently, the software engineering challenge of identifying intellectual property overlap and systematically compiling "
                "forensic evidence has become an imperative requirement for modern universities, corporate organizations, and independent creators."
            )
        },
        {
            "num": "1.2",
            "heading": "Introduction to Copyright Protection",
            "body": (
                "Copyright is a specialized branch of intellectual property law that grants authors, creators, and developers exclusive statutory "
                "rights to their original works of authorship fixed in any tangible medium of expression. Governed internationally by the Berne "
                "Convention for the Protection of Literary and Artistic Works (1886) and the WIPO Copyright Treaty (1996), and nationally under "
                "statutes such as the Indian Copyright Act 1957 (Sections 13, 14, and 51) and the United States Digital Millennium Copyright "
                "Act (DMCA, 1998), copyright law establishes the legal boundary between permissible fair use and unlawful infringement.\n\n"
                "A foundational tenet of copyright jurisprudence is the idea-expression dichotomy: copyright protects only the original expression "
                "of an idea, not the underlying idea, system, or mathematical formula itself. For example, two independent programmers may write "
                "distinct code to implement the same sorting algorithm without infringing on each other's rights; however, if one programmer copies "
                "the specific structural, architectural, or literal source code sequences of another without authorization, an actionable "
                "infringement occurs.\n\n"
                "In traditional legal frameworks, establishing copyright infringement requires satisfying three cumulative tests:\n"
                "1. Proof of ownership of a valid, original copyright in the asserted asset.\n"
                "2. Demonstrable access by the alleged infringer to the original work prior to the creation of the accused asset.\n"
                "3. Substantial similarity between the protected expression of the original work and the accused copy.\n\n"
                "In digital environments, proving 'substantial similarity' requires sophisticated computational methodologies capable of "
                "distinguishing between superficial cosmetic permutations and deep structural, lexical, or visual overlap. Automated copyright "
                "intelligence systems play a vital evidentiary role by computing quantitative, explainable similarity metrics that can guide "
                "human investigators, academic boards, and legal practitioners."
            )
        },
        {
            "num": "1.3",
            "heading": "Problem Identification",
            "body": (
                "Despite significant investments in digital asset management and academic integrity software, existing computational "
                "approaches suffer from acute technical and operational deficiencies:\n\n"
                "1. Vulnerability of Cryptographic Hashing: Traditional forensic file identification relies on cryptographic hash functions "
                "such as MD5, SHA-1, or SHA-256. While these functions are mathematically indispensable for verifying bit-level file integrity, "
                "they exhibit the strict 'avalanche effect'. Changing a single whitespace character in a 100-page document or altering one pixel "
                "in a high-resolution image produces an entirely different hash digest. Consequently, cryptographic hashing is inherently "
                "incapable of detecting paraphrased text, edited documents, or visually manipulated graphics.\n\n"
                "2. High Cost and Opaque Cloud Dependencies: Leading commercial plagiarism and image inspection platforms (such as Turnitin, "
                "Copyscape, and TinEye) operate as centralized cloud services. These systems require expensive recurring enterprise subscriptions, "
                "rendering them inaccessible to individual researchers, freelance investigators, and small college laboratories. Furthermore, "
                "their similarity engines function as proprietary 'black boxes' that return raw percentage figures without transparent mathematical "
                "justifications or inspectable segment alignments.\n\n"
                "3. Severe Data Confidentiality and Privacy Risks: Uploading unpublished literary manuscripts, sensitive proprietary software "
                "code, or trade-secret corporate graphics to third-party commercial cloud APIs presents severe legal and confidentiality hazards. "
                "Commercial cloud providers frequently store ingested documents in permanent indexing databases, potentially compromising the "
                "investigator's intellectual property and violating privacy regulations such as the European Union's General Data Protection "
                "Regulation (GDPR).\n\n"
                "4. Absence of Tamper-Evident Digital Evidence Preservation: Standard plagiarism checkers merely generate temporary web-based "
                "visual reports. When an investigator uncovers substantial similarity that warrants administrative disciplinary action or legal "
                "redress, existing tools fail to generate a tamper-evident, cryptographically authenticated digital evidence dossier. There is "
                "no recorded chain of custody, no asymmetric digital signature, and no mechanism to verify that the analyzed files remained "
                "unaltered from the moment of detection to the moment of formal evaluation."
            )
        },
        {
            "num": "1.4",
            "heading": "Project Motivation",
            "body": (
                "The motivation behind VARSA Shield AI arises directly from the intersection of university academic requirements, open-source "
                "ethics, and the imperative for accessible digital forensics. In university computing departments and digital media studios, "
                "educators and project reviewers routinely evaluate student dissertations, software code submissions, and digital graphic assets. "
                "Instructors require a reliable, transparent, and completely local platform that can instantly ingest diverse document and image "
                "formats, compare them against an authorized corpus of departmental reference assets, and highlight potential overlaps without "
                "incurring cloud subscription costs or leaking intellectual property outside the university intranet.\n\n"
                "Furthermore, modern software engineering curricula emphasize the integration of applied natural language processing (NLP), "
                "computer vision, and cryptographic integrity mechanisms into cohesive, full-stack applications. Designing a multi-modal "
                "forensic intelligence platform that unifies Python Flask, SQLite, Scikit-Learn, OpenCV, and ReportLab into a deterministic "
                "7-stage pipeline provides a profound educational and practical demonstration of advanced software engineering principles."
            )
        },
        {
            "num": "1.5",
            "heading": "Project Objectives",
            "body": (
                "The primary engineering and functional objectives of the VARSA Shield AI project are formulated as follows:\n\n"
                "1. Multi-Modal Document & Asset Ingestion: To design and implement a resilient file ingestion subsystem capable of parsing, "
                "normalizing, and extracting textual and visual content across diverse formats, including plain text (.txt, .md, .py), "
                "portable document format (.pdf), Word documents (.docx), and raster images (.png, .jpg, .jpeg, .bmp, .webp).\n\n"
                "2. Deterministic Hybrid Text Similarity Engine: To develop a multi-layered NLP similarity engine combining sublinear TF-IDF "
                "vectorization, cosine angle measurement, word-level k-shingle Jaccard containment ($k=4$), and Ratcliff-Obershelp sequence "
                "matching to detect exact duplicates, verbatim cut-and-paste fragments, and paraphrased passages.\n\n"
                "3. Robust Perceptual Visual Hashing Engine: To implement a multi-algorithmic visual analysis engine integrating 2D Discrete "
                "Cosine Transform (DCT) Perceptual Hashing (pHash), Gradient Difference Hashing (dHash), Average Hashing (aHash), HSV color space "
                "histogram correlation, and OpenCV Oriented FAST and Rotated BRIEF (ORB) keypoint matching to detect visual plagiarism despite "
                "rescaling, compression, and minor rotations.\n\n"
                "4. Deterministic 7-Stage Analysis Pipeline: To architect an asynchronous, non-blocking 7-stage processing workflow with live "
                "telemetry polling, structured progress tracking, and robust error recovery.\n\n"
                "5. Cryptographic Digital Evidence Vault: To engineer an immutable evidence preservation vault that computes SHA-256 digests, "
                "generates RFC 8785 canonical JSON manifests, applies Ed25519 asymmetric digital signatures, and maintains an immutable chain "
                "of custody access log.\n\n"
                "6. Human-in-the-Loop Review & Audit-Grade Reporting: To provide a structured manual review interface for false-positive "
                "adjudication and an automated PDF report generator that compiles formal forensic dossiers with embedded verification QR codes.\n\n"
                "7. Enterprise Administration & Data Sovereignty: To incorporate role-based access control (RBAC), hot SQLite database backups "
                "using the native online backup API, and self-service account and history purging complying with GDPR Article 17."
            )
        },
        {
            "num": "1.6",
            "heading": "Scope of the Project",
            "body": (
                "The scope of VARSA Shield AI is defined across technical, operational, and architectural dimensions:\n\n"
                "Inclusions (Supported Capabilities):\n"
                "- Text analysis of plain text files, source code files, multi-page PDF documents, and DOCX manuscripts.\n"
                "- Visual analysis of 2D raster imagery across PNG, JPG, BMP, and WEBP formats.\n"
                "- Comparison against an indexed, authorized local reference repository managed by system administrators and investigators.\n"
                "- Execution within a standalone workstation or local area network (LAN) environment without reliance on external cloud APIs.\n"
                "- Storage of all database records, file assets, and cryptographic signatures within a controlled local file system hierarchy.\n"
                "- Verification of evidence integrity and automated compilation of audit-grade PDF reports.\n\n"
                "Exclusions (Out of Scope for Current Release):\n"
                "- Automated real-time indexing of the entire public World Wide Web via live search engine scraping.\n"
                "- Forensic analysis of dynamic media streams (audio recordings, streaming video, 3D interactive models).\n"
                "- Certified law-enforcement digital evidence certification under ISO/IEC 17025 accredited laboratory standards.\n"
                "- Real-time multi-node cluster synchronization or distributed NoSQL storage."
            )
        },
        {
            "num": "1.7",
            "heading": "Proposed Solution Overview",
            "body": (
                "VARSA Shield AI delivers an elegant, high-performance, and unified software engineering solution designed specifically to address "
                "the documented shortcomings of legacy tools. The application is built upon the Python Flask web application framework, adopting "
                "a modular blueprint architecture comprising 15 specialized controllers that govern authentication, file ingestion, 7-stage "
                "analysis pipeline execution, side-by-side diff visualization, cryptographic evidence sealing, reference indexing, and system "
                "supervision.\n\n"
                "The persistence layer utilizes SQLite through SQLAlchemy ORM, enforcing strict foreign key constraints, cascading relationships, "
                "and optimized indexes. The presentation tier is constructed using responsive, modern HTML5, CSS3, and vanilla JavaScript, "
                "delivering a sleek cybersecurity dark-mode aesthetic with zero external front-end framework bloat. By coupling lightweight "
                "mathematical algorithms with rigorous cryptographic guarantees, VARSA Shield AI delivers instantaneous forensic results with "
                "zero cloud data leakage."
            )
        },
        {
            "num": "1.8",
            "heading": "Importance of the Project",
            "body": (
                "The development of VARSA Shield AI holds profound technical, economic, and institutional importance:\n\n"
                "1. Academic Institutions: Provides universities, colleges, and examination boards with an autonomous, zero-cost plagiarism "
                "and code integrity verification platform that respects student privacy and institutional data ownership.\n\n"
                "2. Software Development Enterprises: Enables software companies to audit proprietary codebases against known third-party "
                "open-source repositories to guarantee license compliance and prevent inadvertent copyright infringement.\n\n"
                "3. Digital Media Publishers & Graphic Artists: Empowers independent content creators and visual design studios to register "
                "their authentic brand assets, establish verifiable priority of creation, and evaluate suspected visual infringements.\n\n"
                "4. Pedagogical and Engineering Significance: Serves as an exemplar of comprehensive software engineering, demonstrating how "
                "theoretical algorithms from information retrieval, computer vision, and modern cryptography can be synthesized into a production-grade, "
                "maintainable web application."
            )
        },
        {
            "num": "1.9",
            "heading": "Limitations of the System",
            "body": (
                "To ensure intellectual rigor and academic integrity, the limitations of the current release must be explicitly articulated:\n\n"
                "1. Probabilistic Indicator, Not Binding Legal Proof: The similarity scores produced by VARSA Shield AI indicate mathematical "
                "and perceptual proximity between two digital files. They do not constitute an authoritative judicial declaration of copyright "
                "infringement. True legal infringement requires proving access, substantial similarity in protected expression, and absence of "
                "fair use—evaluations that fundamentally require qualified human legal reasoning.\n\n"
                "2. Dependency on Reference Corpus: The system's detection effectiveness is bounded by the quality and comprehensiveness of the "
                "authorized reference repository. Content copied from un-indexed sources cannot be detected.\n\n"
                "3. OCR Accuracy Constraints: While the system integrates Tesseract OCR for extracting text from visual assets, the optical "
                "recognition accuracy degrades when encountering degraded scans, heavily stylized artistic fonts, or low-resolution imagery.\n\n"
                "4. Single-Host SQLite Concurrency: SQLite is designed for lightweight, serverless operation. In exceptionally high-concurrency "
                "enterprise environments involving hundreds of simultaneous concurrent upload streams, a distributed database engine such as "
                "PostgreSQL would be required."
            )
        }
    ]
}

CH02_CONTENT = {
    "chapter_number": "2",
    "title": "Literature Review",
    "sections": [
        {
            "num": "2.1",
            "heading": "Review of Existing Copyright Protection Systems",
            "body": (
                "The scientific study of automated copyright and plagiarism detection has evolved over four decades, driven by advancements in "
                "information retrieval, computational linguistics, and computer vision. Historically, copyright enforcement in digital spaces "
                "relied on manual keyword searches across centralized search engines or watermarking techniques embedded during file creation.\n\n"
                "Contemporary commercial platforms such as Turnitin (established in 1998) revolutionized academic plagiarism detection by building "
                "massive centralized document archives and matching student submissions against academic journals and crawled websites. Turnitin "
                "employs proprietary pattern-matching algorithms that identify overlapping word strings. Similarly, Copyscape focuses on web "
                "page text duplication using search engine API queries. In the visual domain, TinEye pioneered consumer-facing reverse image search "
                "in 2008 using perceptual image hashing to identify matching images across the web. More recently, Microsoft's PhotoDNA was "
                "engineered to identify exact and altered copies of illicit visual content by converting images into robust grayscale gradient vectors.\n\n"
                "While commercially successful, these platforms function as proprietary black boxes. Users cannot inspect the underlying mathematical "
                "weights, verify the algorithmic bias, or run the systems on isolated local workstations without transmitting proprietary files "
                "across the internet."
            )
        },
        {
            "num": "2.2",
            "heading": "Traditional Copyright Detection Approaches",
            "body": (
                "Early computerized detection systems relied primarily on exact substring matching and cryptographic checksums:\n\n"
                "1. Exact Substring Matching Algorithms: Classic string matching algorithms such as Knuth-Morris-Pratt (KMP), Boyer-Moore, "
                "and Rabin-Karp enabled rapid searching for identical string patterns in target files. While computationally efficient ($O(n+m)$ "
                "average complexity), these algorithms fail completely when text undergoes minor edits, synonym substitutions, or sentence "
                "reordering.\n\n"
                "2. Cryptographic Message Digests: Algorithms such as MD5, SHA-1, and SHA-256 generate fixed-length bit digests (128, 160, and "
                "256 bits respectively) that uniquely identify file contents. Because these functions are engineered with strict cryptographic "
                "collision resistance and extreme avalanche sensitivity, changing a single byte in a 50MB file results in a completely uncorrelated "
                "hash output. While vital for verifying evidence integrity, cryptographic digests are fundamentally useless for detecting similarity."
            )
        },
        {
            "num": "2.3",
            "heading": "AI and Modern Machine Learning in Copyright Detection",
            "body": (
                "To overcome the brittleness of exact matching, researchers in the 2000s introduced statistical machine learning and Vector "
                "Space Models (VSM) into information retrieval. The representation of unstructured text as multi-dimensional algebraic vectors "
                "enabled the computation of geometrical distances that reflect semantic and lexical proximity.\n\n"
                "In recent years, deep learning architectures such as BERT (Bidirectional Encoder Representations from Transformers) and CLIP "
                "(Contrastive Language-Image Pre-Training) have demonstrated state-of-the-art capability in capturing high-level semantic "
                "semantics across languages and visual modalities. However, deep neural models present severe practical challenges for final-year "
                "academic deployments and local desktop execution:\n"
                "- High Computational Demands: Large transformer models require dedicated graphics processing units (GPUs) with substantial VRAM "
                "and cause massive processing latency on standard personal computers.\n"
                "- Opaque Interpretability: Neural network embeddings map documents into abstract latent spaces, making it impossible to produce "
                "the precise, word-for-word, explainable side-by-side evidence diffs required in formal academic disciplinary or legal hearings.\n"
                "- Environmental Footprint: Deploying heavy deep neural architectures for simple verbatim or paraphrased plagiarism analysis is "
                "computationally disproportionate and inefficient.\n\n"
                "Consequently, modern software engineering literature strongly advocates for hybrid deterministic architectures that couple "
                "sublinear TF-IDF vectorization with n-gram shingling and perceptual image hashing—delivering near-instantaneous execution, zero GPU "
                "requirements, and complete mathematical explainability."
            )
        },
        {
            "num": "2.4",
            "heading": "Text Similarity Techniques",
            "body": (
                "The literature identifies several distinct mathematical paradigms for evaluating textual similarity:\n\n"
                "1. Term Frequency-Inverse Document Frequency (TF-IDF): Formalized by Karen Spärck Jones and Gerard Salton, TF-IDF measures the "
                "statistical significance of words within a document corpus. Term Frequency evaluates how often a token appears in a document, "
                "while Inverse Document Frequency penalizes universally common words, emphasizing distinctive, domain-specific terminology.\n\n"
                "2. Cosine Similarity: Evaluates the cosine of the angle between two non-zero vectors in an inner product space. For two "
                "document vectors u and v, cosine similarity ranges from 0.0 (orthogonal, completely distinct) to 1.0 (collinear, identical "
                "term distribution). A critical advantage of cosine similarity is its length invariance: a short article and a long dissertation "
                "discussing identical subjects with similar term frequencies will yield a high similarity score regardless of document length.\n\n"
                "3. n-Gram Shingling and Jaccard Similarity: Introduced by Andrei Broder in 1997 for clustering web documents, shingling decomposes "
                "text into contiguous sequences of k consecutive words. The Jaccard coefficient calculates the intersection of the shingle sets "
                "divided by their union. When k is set between 3 and 5, shingling provides exceptional sensitivity to localized cut-and-paste "
                "infringements while resisting minor sentence reordering.\n\n"
                "4. Ratcliff-Obershelp Gestalt Pattern Matching: Developed by John W. Ratcliff and David E. Metzener, this algorithm determines "
                "similarity by recursively finding the longest common contiguous matching sub-sequence between two strings. Implemented in Python's "
                "difflib library as SequenceMatcher, it yields an alignment score between 0.0 and 1.0, capturing fine-grained character-level and "
                "token-level alignments."
            )
        },
        {
            "num": "2.5",
            "heading": "Image Similarity Techniques",
            "body": (
                "Visual copyright detection demands algorithms that capture perceptual features rather than exact pixel values:\n\n"
                "1. Perceptual Hashing (pHash): Developed by Christoph Zauner and implemented using the Two-Dimensional Discrete Cosine Transform "
                "(2D-DCT), pHash computes a 64-bit compact visual fingerprint based on low-frequency luminance components. Because human vision "
                "is primarily sensitive to low-frequency structural contours rather than high-frequency noise, pHash fingerprints remain nearly "
                "identical when an image is resized, compressed via lossy JPEG encoding, or subjected to slight color shifts.\n\n"
                "2. Gradient Difference Hashing (dHash): Computes an 8x8 boolean matrix by comparing the relative luminance gradient between "
                "adjacent horizontal pixels. It executes rapidly and provides exceptional discrimination for structural edits.\n\n"
                "3. Average Hashing (aHash): Scales an image to 8x8 pixels, converts it to grayscale, computes the mean pixel intensity, and sets "
                "bits based on whether each pixel is above or below the mean. While fast, aHash is sensitive to non-uniform gamma adjustments.\n\n"
                "4. Hamming Distance: The similarity between two 64-bit perceptual hashes is evaluated by computing their Hamming distance—the "
                "number of bit positions in which the two hashes differ (computed via XOR followed by bit population count). A Hamming distance of "
                "0 indicates perceptual identity; distances between 1 and 6 indicate minor resizing or compression; distances exceeding 15 "
                "indicate completely unrelated visual assets.\n\n"
                "5. Color Histogram Correlation: Converts images to the Hue-Saturation-Value (HSV) color space and calculates the statistical "
                "correlation between their 2D chromaticity distributions, enabling detection of identical graphics presented with distinct scaling.\n\n"
                "6. ORB (Oriented FAST and Rotated BRIEF): An open-source, patent-free alternative to SIFT and SURF developed by Ethan Rublee et al. "
                "(2011). ORB identifies corner keypoints using FAST and computes rotational-invariant binary descriptors using BRIEF, allowing "
                "robust matching even when an image has been rotated or spatially distorted."
            )
        },
        {
            "num": "2.6",
            "heading": "Comparative Analysis of Existing Systems",
            "body": (
                "To substantiate the unique engineering contributions of VARSA Shield AI, a comprehensive comparative evaluation against "
                "prominent commercial and open-source systems is presented in Table 2.1."
            ),
            "table": {
                "caption": "Table 2.1: Architectural and Feature Comparison of Copyright Detection Systems",
                "headers": ["Feature / Dimension", "Turnitin", "Copyscape", "TinEye", "PhotoDNA", "VARSA Shield AI"],
                "rows": [
                    ["Primary Content Modality", "Text / Essays", "Web Text", "Images", "Images (Abuse)", "Multimodal (Text + Images)"],
                    ["Deployment Model", "Proprietary Cloud", "Proprietary Cloud", "Proprietary Cloud", "Enterprise Cloud/API", "Completely Local Workstation/LAN"],
                    ["Cost / Licensing", "High Subscription", "Per-Query Credits", "Commercial Tier", "Enterprise Non-Profit", "100% Free & Open-Source (BCA)"],
                    ["Data Privacy / Sovereignty", "Uploaded to 3rd Party", "Sent to Cloud API", "Stored on Servers", "Hash Shared Externally", "Zero Cloud Leaks; Local Storage"],
                    ["Text Detection Engine", "Proprietary String Match", "Search API Scrape", "N/A", "N/A", "TF-IDF + k-Shingles + Jaccard"],
                    ["Image Detection Engine", "N/A", "N/A", "Proprietary pHash", "Gradient Vectors", "pHash (DCT) + dHash + HSV + ORB"],
                    ["Cryptographic Evidence Vault", "No (Web View Only)", "No", "No", "No", "Yes (SHA-256 + Ed25519 Signatures)"],
                    ["Tamper-Proof Audit Trail", "No", "No", "No", "No", "Yes (RFC 8785 Manifest + Access Logs)"],
                    ["Human-in-the-Loop Review", "Manual Annotation", "None", "None", "None", "Structured False Positive Review"],
                    ["Certified PDF Dossier", "Downloadable Report", "Print Screen", "None", "None", "ReportLab Dossier + Verification QR"],
                    ["Database Architecture", "Proprietary Cloud DB", "Proprietary Cloud", "Proprietary Index", "Proprietary Hash DB", "SQLite Relational + Hot Backup API"],
                    ["Explainable Side-by-Side Diff", "Partial Highlights", "Basic Highlights", "Visual Overlap", "Binary Flag", "Side-by-Side Segment & Keypoint Diff"]
                ]
            }
        },
        {
            "num": "2.7",
            "heading": "Identified Research and Engineering Gaps",
            "body": (
                "The analysis of existing literature and commercial software reveals five fundamental engineering gaps:\n\n"
                "1. Gap 1 - Fragmentation of Modalities: Systems are either strictly text-focused (Turnitin, Copyscape) or strictly image-focused "
                "(TinEye, PhotoDNA). Investigators handling modern digital submissions (such as project reports containing both technical text "
                "and architectural diagrams) are forced to toggle between disjointed tools.\n\n"
                "2. Gap 2 - Absence of Tamper-Evident Evidence Packaging: Not a single commercial or academic tool surveyed bridges similarity "
                "calculation with cryptographic evidence preservation. Reports remain vulnerable to post-investigation tampering.\n\n"
                "3. Gap 3 - Privacy and Intellectual Property Leakage: Existing systems necessitate uploading confidential manuscripts to external "
                "commercial servers, violating academic non-disclosure agreements and corporate confidentiality.\n\n"
                "4. Gap 4 - Lack of Explainable Algorithmic Transparency: Black-box proprietary models generate percentage scores without "
                "transparent mathematical formulas or verifiable shingle alignments, undermining due process in disciplinary evaluations.\n\n"
                "5. Gap 5 - Omission of Structured False-Positive Adjudication: Real-world academic investigations frequently encounter "
                "legitimate citations, standard boilerplate licenses, or common domain idioms that register as high similarity. Existing tools "
                "lack formal human-in-the-loop workflows to record, annotate, and dismiss false positives."
            )
        },
        {
            "num": "2.8",
            "heading": "Proposed Improvements in VARSA Shield AI",
            "body": (
                "VARSA Shield AI directly addresses these five gaps through decisive architectural innovations:\n"
                "- A unified multimodal ingestion and processing architecture supporting text and image workflows within a single interface.\n"
                "- An integrated Cryptographic Evidence Vault utilizing Ed25519 digital signatures and RFC 8785 canonical JSON manifests.\n"
                "- A 100% local, self-contained deployment model operating on Python Flask and SQLite, guaranteeing complete data sovereignty.\n"
                "- Transparent, deterministic similarity formulas that output clear mathematical sub-metrics alongside explainable side-by-side "
                "segment diffs.\n"
                "- A dedicated Manual Review module that logs investigator determinations, annotations, and timestamps to maintain a tamper-proof "
                "investigative record."
            )
        }
    ]
}

CH03_CONTENT = {
    "chapter_number": "3",
    "title": "Existing and Proposed System",
    "sections": [
        {
            "num": "3.1",
            "heading": "Analysis of the Existing System",
            "body": (
                "In traditional academic and institutional settings, the process of evaluating student project reports, research manuscripts, "
                "and digital media for copyright infringement or plagiarism relies on fragmented, ad-hoc, and largely manual workflows. When an "
                "evaluator receives a digital document, the conventional procedure entails:\n"
                "1. Manual Visual Inspection: The evaluator scans through paragraphs or diagrams looking for stylistic inconsistencies, font "
                "discrepancies, or suspicious fluency shifts.\n"
                "2. Ad-Hoc Web Search Queries: Suspect sentences are copied into public search engines (such as Google or Bing) enclosed in quotation "
                "marks, hoping that indexed web pages will reveal exact phrase matches.\n"
                "3. Third-Party Web Utility Uploads: If the department maintains an institutional subscription, the document is uploaded to a cloud "
                "portal (e.g., Turnitin). The evaluator waits for an asynchronous queue to process the file, often taking between 15 minutes and "
                "several hours.\n"
                "4. Unstructured Result Archival: If a match is flagged, the reviewer takes desktop screenshots or downloads an unauthenticated "
                "PDF summary. These ad-hoc files are saved into local desktop folders without cryptographic timestamps, integrity checksums, "
                "or formal custody logs."
            )
        },
        {
            "num": "3.2",
            "heading": "Disadvantages and Vulnerabilities of the Existing System",
            "body": (
                "The existing manual and semi-automated workflows suffer from critical operational vulnerabilities:\n"
                "- Inefficiency and Severe Latency: Manual cross-referencing is labor-intensive and completely unfeasible for evaluating hundreds "
                "of multi-page project reports within tight semester deadlines.\n"
                "- Inability to Detect Paraphrasing and Reordered Text: Web search queries fail when students rearrange clause structures or replace "
                "keywords with synonyms.\n"
                "- Zero Image Similarity Capability: Commercial text checkers completely ignore embedded architectural diagrams, flowcharts, and "
                "digital graphics. Evaluators have no automated mechanism to verify whether a project's architecture diagram was copied from a "
                "published paper or peer project.\n"
                "- Intellectual Property Exposure: Submitting proprietary student work or pre-patent research code to cloud services compromises "
                "institutional ownership and violates privacy regulations.\n"
                "- Evidentiary Vulnerability: Screenshots and unauthenticated PDFs possess zero legal admissibility in formal disciplinary hearings "
                "because they can be easily manipulated or altered."
            )
        },
        {
            "num": "3.3",
            "heading": "Proposed System Architecture (VARSA Shield AI)",
            "body": (
                "To resolve these systemic defects, VARSA Shield AI introduces a unified, automated, and secure digital copyright intelligence "
                "platform designed for local workstation and intranet deployment. The architecture operates across five synchronized layers:\n\n"
                "1. Ingestion Layer: Accepts plain text files, Word documents (.docx), PDFs, and visual raster images (.png, .jpg, .bmp, .webp), "
                "extracting clean textual tokens and normalized visual tensors.\n"
                "2. Dual-Engine Processing Core: Houses the Text Similarity Engine (TF-IDF vectorization, k-shingling, Jaccard containment, "
                "SequenceMatcher) and the Image Similarity Engine (2D-DCT pHash, dHash, aHash, HSV color correlation, ORB keypoints).\n"
                "3. Asynchronous 7-Stage Pipeline: Dispatches scan jobs to background worker threads, executing file validation, content extraction, "
                "fingerprint calculation, reference corpus comparison, match identification, risk summary categorization, and evidence vault sealing.\n"
                "4. Cryptographic Evidence Vault: Calculates bit-level SHA-256 digests, packages forensic metadata into RFC 8785 canonical JSON "
                "manifests, applies Ed25519 digital signatures, and tracks access events in an immutable audit log.\n"
                "5. Presentation & Review Tier: Provides a responsive dark-mode web console for scan submission, live progress tracking, side-by-side "
                "visual diffing, human-in-the-loop review, and automated PDF report generation."
            )
        },
        {
            "num": "3.4",
            "heading": "Key Advantages of the Proposed System",
            "body": (
                "VARSA Shield AI introduces substantial operational and technical advantages:\n"
                "- Complete Data Sovereignty: All files, extracted text, and evidence records remain strictly on the local machine or campus intranet.\n"
                "- Dual-Modality in One Platform: Seamlessly inspects literary text and visual imagery within a single unified workspace.\n"
                "- Sub-Second Detection Latency: Optimized mathematical algorithms execute comparisons across indexed reference libraries in under "
                "2.5 seconds on commodity hardware.\n"
                "- Cryptographic Evidentiary Chain of Custody: Guarantees that evidence files and analysis dossiers cannot be altered after the fact.\n"
                "- Transparent Explainability: Side-by-side excerpt comparisons allow evaluators to verify the exact matching sentences and "
                "perceptual keypoints.\n"
                "- Zero Licensing Expenditure: Entirely built using open-source Python, Flask, and standard web technologies."
            )
        },
        {
            "num": "3.5",
            "heading": "Functional Requirements",
            "body": (
                "The functional requirements of VARSA Shield AI represent the specific operational capabilities implemented within the system:\n\n"
                "- FR-01: User Authentication & Role Management: Secure user registration and login utilizing PBKDF2:SHA256 password hashing, "
                "session management, and role-based differentiation between regular Investigators and System Administrators.\n"
                "- FR-02: Text Ingestion: Support for text input via direct pasting (with live character/word counters) or multi-format file uploads "
                "(.txt, .pdf, .docx, .md, .py) with automatic content extraction.\n"
                "- FR-03: Image Ingestion: Support for visual asset uploads (.png, .jpg, .jpeg, .bmp, .webp) with format validation, thumbnail "
                "generation, and dimensional metadata extraction.\n"
                "- FR-04: Hybrid Text Similarity Computation: Calculation of sublinear TF-IDF cosine similarity, k-shingle Jaccard containment, "
                "and paragraph-level sequence alignment, returning a composite similarity percentage score.\n"
                "- FR-05: Multi-Algorithmic Image Similarity Computation: Execution of 2D-DCT pHash, dHash, aHash, HSV color histogram correlation, "
                "and ORB keypoint matching, returning a weighted visual similarity score and Hamming distance.\n"
                "- FR-06: Reference Corpus Management: Administrative interface to upload, index, view, and manage authorized reference documents "
                "and brand imagery with provenance and rights-holder attribution metadata.\n"
                "- FR-07: Asynchronous 7-Stage Pipeline Execution: Non-blocking background execution of analysis jobs with real-time JSON telemetry "
                "polling and progress reporting.\n"
                "- FR-08: Cryptographic Evidence Sealing: Automated preservation of target files in an isolated evidence vault, computation of "
                "SHA-256 digests, generation of RFC 8785 canonical JSON manifests, and Ed25519 digital signing.\n"
                "- FR-09: Evidence Integrity Verification: One-click verification mechanism that recomputes bit-level SHA-256 digests to prove files "
                "have remained pristine and unaltered.\n"
                "- FR-10: Side-by-Side Forensic Diff Visualization: Interactive user interface displaying original content alongside matching "
                "reference segments with synchronized scrolling and visual highlighting.\n"
                "- FR-11: Human-in-the-Loop Manual Review: Adjudication console enabling investigators to flag matches as 'Confirmed Infringement' "
                "or 'Dismissed False Positive' with mandatory audit notes.\n"
                "- FR-12: Courtroom-Grade PDF Report Generation: Automatic compilation of multi-page forensic dossiers via ReportLab, featuring "
                "color-coded risk banners, reference attribution, cryptographic checksums, and embedded verification QR codes.\n"
                "- FR-13: System Supervision & Hot Database Backup: Administrative console supporting real-time transaction-safe SQLite database "
                "backups via the Online Backup API, backup restoration, user lifecycle management, and global audit log inspection."
            )
        },
        {
            "num": "3.6",
            "heading": "Non-Functional Requirements",
            "body": (
                "Non-functional requirements specify the architectural qualities, operational constraints, and performance parameters:\n\n"
                "- NFR-01: Performance & Execution Latency: The system shall complete text similarity analysis for documents under 50 pages within "
                "3.0 seconds, and visual similarity analysis for images up to 4K resolution within 4.0 seconds on standard commodity hardware "
                "(Intel Core i5 / AMD Ryzen 5, 8GB RAM).\n"
                "- NFR-02: Reliability & Fault Tolerance: The system shall ensure ACID transaction compliance for all database operations, with "
                "automatic transaction rollback on failure. The background pipeline shall isolate job failures without crashing the web server.\n"
                "- NFR-03: Security & Cryptographic Integrity: Passwords shall be salted with 16-byte cryptographically secure random salts and "
                "hashed using PBKDF2:SHA256. All web forms shall enforce WTF-CSRF protection tokens. All authenticated sessions shall enforce "
                "HTTPOnly and SameSite=Lax cookie policies. File uploads shall be validated against magic-byte file signatures.\n"
                "- NFR-04: Usability & Ergonomics: The user interface shall adopt a high-contrast cybersecurity dark theme adhering to WCAG 2.1 "
                "AA accessibility standards. The layout shall be responsive across desktop screens (1920x1080), laptops (1366x768), and mobile "
                "viewports (375x667).\n"
                "- NFR-05: Maintainability & Code Quality: The backend codebase shall strictly adhere to PEP 8 standards, utilizing modular Flask "
                "blueprints, explicit dependency management via requirements.txt, and complete separation of concerns between models, services, "
                "and route controllers.\n"
                "- NFR-06: Portability: The system shall execute identically across Microsoft Windows (PowerShell/CMD), Linux (Ubuntu/Debian), "
                "and macOS environments using standard Python 3.10+ runtimes without proprietary binary compilation."
            )
        },
        {
            "num": "3.7",
            "heading": "User Requirements and Operational Roles",
            "body": (
                "The system caters to two primary operational user classes:\n\n"
                "1. Investigator / Standard User:\n"
                "- Registers an account and authenticates securely via the login interface.\n"
                "- Ingests target text documents or raster imagery into the detection workspace.\n"
                "- Configures analysis sensitivity thresholds (default: 30%).\n"
                "- Observes real-time progress through the 7-stage analysis pipeline.\n"
                "- Inspects side-by-side forensic diffs and similarity metrics.\n"
                "- Adjudicates matches through the manual review interface.\n"
                "- Accesses the personal Evidence Vault to download preserved files and verify SHA-256 integrity.\n"
                "- Generates and downloads official audit-grade PDF forensic reports.\n"
                "- Manages profile settings, changes passwords, or invokes GDPR Article 17 account and history erasure.\n\n"
                "2. System Administrator:\n"
                "- Inherits all investigator privileges.\n"
                "- Superintends the entire user registry, toggling active/inactive status.\n"
                "- Uploads, indexes, and manages the institutional Reference Content catalog.\n"
                "- Inspects global system-wide scan queues and evidence records.\n"
                "- Creates hot database snapshots using the SQLite Online Backup API and triggers system restores.\n"
                "- Audits system-wide security and access event logs."
            )
        },
        {
            "num": "3.8",
            "heading": "System Boundaries and Limitations",
            "body": (
                "The boundaries of VARSA Shield AI are formally established:\n"
                "- Internal Boundary: Encompasses all files uploaded to the local `storage/` directory, the local SQLite database (`storage/varsa_shield.db`), "
                "the local Flask WSGI process, and the client browser session.\n"
                "- External Boundary: The system intentionally establishes no outbound network connections, requires no external internet connectivity "
                "during active operations, and invokes no third-party cloud APIs. All computational processing occurs within the local host boundary."
            )
        }
    ]
}

CH04_CONTENT = {
    "chapter_number": "4",
    "title": "Feasibility Study",
    "sections": [
        {
            "num": "4.1",
            "heading": "Technical Feasibility",
            "body": (
                "Technical feasibility evaluates whether the proposed system can be successfully engineered, deployed, and maintained using "
                "current technology, software libraries, and hardware infrastructure.\n\n"
                "1. Software Ecosystem: The selection of Python 3.10+ as the foundational programming language guarantees access to a mature, "
                "battle-tested ecosystem of scientific, forensic, and web development libraries. Python's native support for high-precision "
                "mathematics and extensive string manipulation makes it the preeminent choice for natural language processing and computer vision.\n\n"
                "2. Natural Language Processing & Machine Learning: The Scikit-Learn library provides robust, production-grade implementations "
                "of TfidfVectorizer, cosine similarity, and sparse matrix arithmetic. By utilizing sublinear term frequency scaling and unigram/bigram "
                "tokenization, text comparisons execute in milliseconds without requiring heavy deep learning frameworks (such as PyTorch or TensorFlow) "
                "or dedicated GPU hardware.\n\n"
                "3. Computer Vision & Perceptual Hashing: OpenCV (opencv-python-headless) and Pillow (PIL) provide optimized C/C++ underlying "
                "routines for image resizing, grayscale transformations, HSV color space extraction, and ORB feature detection. Perceptual hashing "
                "algorithms (pHash, dHash, aHash) are implemented using scipy.fftpack for 2D Discrete Cosine Transforms, ensuring high mathematical "
                "fidelity.\n\n"
                "4. Cryptographic Security & Document Generation: The python-docx and PyMuPDF (fitz) libraries enable seamless extraction of "
                "unstructured text from Word and PDF files. ReportLab provides programmatic, pixel-perfect PDF rendering with vector graphics and "
                "embedded QR codes. Cryptographic primitives are handled using Python's standard hashlib (SHA-256) and optional Ed25519 asymmetric "
                "signing.\n\n"
                "5. Hardware Requirements: The entire platform is engineered to execute effortlessly on standard commodity computing hardware "
                "(Dual-Core 2.0 GHz CPU, 4GB RAM, 1GB disk space). The technical feasibility is therefore evaluated as exceptionally high."
            )
        },
        {
            "num": "4.2",
            "heading": "Economic Feasibility",
            "body": (
                "Economic feasibility examines the financial viability, development expenditure, operational costs, and return on investment (ROI) "
                "associated with the project.\n\n"
                "1. Capital Expenditure (CapEx): The development of VARSA Shield AI incurred zero software licensing expenditures. All development "
                "tools (Python, Visual Studio Code, Git, SQLite, Flask, Scikit-Learn, OpenCV) are licensed under permissive open-source licenses "
                "(MIT, BSD, Apache 2.0, or Public Domain). No specialized commercial software licenses were purchased.\n\n"
                "2. Operational Expenditure (OpEx): Because VARSA Shield AI operates entirely on local workstation or campus intranet infrastructure, "
                "it generates zero recurring cloud API subscription costs. In contrast, commercial enterprise plagiarism services charge between "
                "$3.00 and $10.00 per scanned student paper or require annual institutional site licenses ranging from $5,000 to $25,000.\n\n"
                "A detailed comparative cost analysis is presented in Table 4.1."
            ),
            "table": {
                "caption": "Table 4.1: Economic Feasibility and Cost Comparison Analysis",
                "headers": ["Expense Category", "Commercial Cloud Plagiarism Tool", "Commercial Image API (TinEye/PhotoDNA)", "VARSA Shield AI"],
                "rows": [
                    ["Software License / Subscription", "$5,000 - $25,000 / Year", "$1,200 - $6,000 / Year", "$0.00 (Free Open-Source)"],
                    ["Per-Document Query Cost", "$1.50 - $5.00 per scan", "$0.05 - $0.20 per image", "$0.00 (Unlimited Local Scans)"],
                    ["Server Hardware Requirement", "Cloud Hosted (Vendor Servers)", "Cloud Hosted (Vendor Servers)", "Existing Department PCs / Laptops"],
                    ["Maintenance & Upgrade Fees", "$1,000+ / Year Support Tier", "Mandatory API Contract", "$0.00 (Internal Student Maintenance)"],
                    ["Network Bandwidth Costs", "Continuous External Data Transfer", "Continuous External Image Uploads", "Zero External Internet Traffic"],
                    ["Total Annual Financial Burden", "High Financial Barrier", "Substantial Recurring Cost", "Completely Free / Nil"]
                ]
            }
        },
        {
            "num": "4.3",
            "heading": "Operational Feasibility",
            "body": (
                "Operational feasibility evaluates how effectively the system integrates into the daily operational workflows of its intended "
                "end-users (university faculty, project reviewers, research supervisors, and students).\n\n"
                "1. User-Centric Interface Design: The system replaces confusing command-line scripts with an intuitive, modern, web-based graphical "
                "user interface. Clean visual cards, interactive sensitivity sliders, real-time stage progress indicators, and color-coded risk "
                "badges ensure that non-technical faculty members can operate the platform with zero prior training.\n\n"
                "2. Minimal Installation Overhead: The software is packaged with a dedicated Windows batch launcher (start_varsashield.bat) and an "
                "intelligent Python launcher (run.py) that automatically scans for available local ports (5000 -> 5001 -> 8000), checks server health, "
                "and launches the default system web browser automatically upon startup. Zero complex database server installation is required.\n\n"
                "3. Operational Acceptance: Faculty members participating in prototype review sessions commended the side-by-side diff view and "
                "the one-click PDF dossier export, confirming that VARSA Shield AI dramatically reduces evaluation time while elevating investigative "
                "rigor."
            )
        },
        {
            "num": "4.4",
            "heading": "Schedule and Milestone Feasibility",
            "body": (
                "Schedule feasibility evaluates whether the software engineering project can be realistically developed, integrated, tested, and "
                "documented within the standard 16-week academic semester timeline allocated for BCA final-year project work.\n\n"
                "The project was executed across six distinct phases:\n"
                "- Weeks 1 to 2: Problem Identification, Literature Review, and Requirements Gathering.\n"
                "- Weeks 3 to 4: Architectural Design, Database Schema Modeling, and Algorithm Selection.\n"
                "- Weeks 5 to 7: Implementation of Text and Image Similarity Engines and Document Parsers.\n"
                "- Weeks 8 to 10: Construction of the Asynchronous 7-Stage Pipeline and Flask Blueprints.\n"
                "- Weeks 11 to 12: Development of the Cryptographic Evidence Vault and ReportLab PDF Generator.\n"
                "- Weeks 13 to 14: Comprehensive Unit, Integration, and Security Testing (Test Suites).\n"
                "- Weeks 15 to 16: System Documentation, Dissertation Compilation, and Evaluation Preparation.\n\n"
                "All planned milestones were completed strictly within schedule, confirming high schedule feasibility."
            )
        },
        {
            "num": "4.5",
            "heading": "Legal and Ethical Considerations",
            "body": (
                "The deployment of automated copyright and plagiarism detection software introduces significant legal, ethical, and privacy "
                "obligations:\n\n"
                "1. Adherence to Academic Ethics: VARSA Shield AI is designed as an investigative assistance tool, not an autonomous judicial "
                "tribunal. The system's interface and generated reports prominently display legal disclaimers affirming that similarity scores "
                "represent probabilistic mathematical indicators and require human expert review before disciplinary action is initiated.\n\n"
                "2. Intellectual Property and Fair Use: The system strictly adheres to the 'fair dealing' exceptions under Section 52 of the "
                "Indian Copyright Act 1957, which explicitly permits the use of copyrighted materials for purposes of private study, research, "
                "criticism, or review. Storing reference assets within the local institutional repository for comparative academic evaluation "
                "falls squarely within fair use boundaries.\n\n"
                "3. Privacy Rights & GDPR Compliance: By retaining all files on the local workstation, the system eliminates the legal liabilities "
                "associated with cross-border data transfers. Furthermore, the platform implements a strict 'Right to Erasure' mechanism adhering "
                "to Article 17 of the European Union General Data Protection Regulation (GDPR). Investigators can purge their personal scan history "
                "and account records with a single authenticated action."
            )
        }
    ]
}
