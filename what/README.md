# VARSA Shield AI — Intelligent Copyright Protection & Digital Evidence System

**VARSA Shield AI** is an enterprise-grade digital copyright intelligence, content integrity, and legal forensics platform. Built with Python Flask, SQLite, and client-side JavaScript, it provides deterministic mathematical and perceptual similarity detection across literary documents and visual media.

---

## 🏛️ System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        VARSA SHIELD AI ARCHITECTURE                    │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│   Public Presentation & Investigator Frontend                          │
│   ├── Landing Page (Public Showcase & Capability Architecture)         │
│   ├── Authentication (Session-based, PBKDF2:SHA256, CSRF Protected)   │
│   └── Forensic Command Console (16-Module Desktop & Mobile Sidebar)    │
│                                │                                       │
│                                ▼                                       │
│   Modular Flask Blueprints Layer                                       │
│   ├── /auth             (Login, Registration, Rate Limiting)           │
│   ├── /dashboard        (Real-time Aggregation, 7-Day Activity Chart)  │
│   ├── /detection        (Modality Ingest: TXT, PDF, DOCX, PNG, JPG)    │
│   ├── /analysis         (Asynchronous 7-Stage Execution & Telemetry)   │
│   ├── /results          (Side-by-Side Segment & Keypoint Diff)         │
│   ├── /evidence         (Ed25519 Signatures, SHA-256 Vault Sealing)   │
│   ├── /history          (Searchable & Filterable Audit Trail)          │
│   ├── /reports          (ReportLab Certified PDF Dossier Generator)    │
│   ├── /review           (Human-in-the-Loop False Positive Management)  │
│   ├── /references       (Authorized Reference Catalog & Attribution)   │
│   ├── /notifications    (Event & Security In-App Alerts)               │
│   ├── /profile          (User Identity, Settings & Account Erasure)    │
│   ├── /admin            (Account Lifecycle, Supervision & Hot Backups) │
│   └── /api/v1           (Programmatic JSON Probes & Health Checks)     │
│                                │                                       │
│                                ▼                                       │
│   Multi-Modal AI & Detection Engines                                   │
│   ├── Text Engine:                                                     │
│   │   ├── Sublinear TF-IDF Vectorization & Cosine Similarity           │
│   │   ├── Lexical Shingling ($k=3, 4$) with Jaccard Containment        │
│   │   ├── Content Token Overlap & Stopword-Filtered Alignment          │
│   │   └── Fine-Grained Paragraph & Sentence Excerpt Extraction         │
│   │                                                                    │
│   ├── Image Engine:                                                    │
│   │   ├── 2D Discrete Cosine Transform Perceptual Hashing (pHash)      │
│   │   ├── Gradient Difference Hashing (dHash) & Average Hash (aHash)   │
│   │   ├── HSV Color Histogram Correlation Matrix                       │
│   │   └── ORB (Oriented FAST and Rotated BRIEF) Feature Keypoints      │
│   │                                                                    │
│   └── OCR Engine:                                                      │
│       └── Tesseract Contrast & Edge Preprocessed Text Extraction       │
│                                │                                       │
│                                ▼                                       │
│   Cryptographic Evidence & Integrity Subsystem                         │
│   ├── Asymmetric Ed25519 Authority Digital Signatures                  │
│   ├── Canonical RFC 8785 JSON Manifest Serialization                   │
│   ├── SHA-256 Bit-Level Digest Custody Verification                    │
│   └── Immutable Access, Download, and Modification Audit Trails        │
│                                │                                       │
│                                ▼                                       │
│   Persistence & Storage Layer                                          │
│   ├── SQLite Relational Schema with Foreign Keys & Indices             │
│   └── Transactional Hot Backup via SQLite Online Backup API            │
└────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ 7-Stage Core Analysis Pipeline

The system executes a deterministic 7-stage pipeline inside non-blocking background workers:

1. **Stage 1 – File Validation**: Magic byte signature inspection, 50MB file size ceiling, and SHA-256 baseline calculation.
2. **Stage 2 – Content Extraction**: Text extraction via PyMuPDF (PDF), python-docx (DOCX), or Tesseract OCR for visual assets.
3. **Stage 3 – Content Fingerprinting**: Computes $k$-shingle sets and 64-bit hexadecimal perceptual hashes (pHash/dHash).
4. **Stage 4 – Similarity Comparison**: Evaluates candidates against active records in the authorized reference database.
5. **Stage 5 – Potential Match Identification**: Ranks correspondences, extracts side-by-side excerpt diffs, and attaches verified rights holder attribution.
6. **Stage 6 – Analysis Summary**: Categorizes risk determination (*High Similarity*, *Potential Similarity*, or *No Significant Match*).
7. **Stage 7 – Evidence & Reporting**: Seals original file into the Evidence Vault with an Ed25519 signature and compiles an audit-grade PDF report with verification QR code.

---

## 🔑 Default Accounts (Pre-Seeded)

| Account Role | Email Address | Password |
|---|---|---|
| **System Administrator** | `admin@varsashield.ai` | `Admin@123456` |
| **Enterprise Investigator** | `demo@varsashield.ai` | `Demo@123456` |

---

## 🚀 Quick Start Guide

### 1. One-Click Windows Launcher
Double-click `start_varsashield.bat` or run:
```powershell
python run.py
```
Open your browser and navigate to:
* **Web Application**: [http://127.0.0.1:5000](http://127.0.0.1:5000)
* **Health Endpoint**: [http://127.0.0.1:5000/api/v1/health](http://127.0.0.1:5000/api/v1/health)

### 2. Run Automated Test Suites
To verify text similarity calibration, perceptual image hashing, 7-stage pipeline execution, evidence integrity, and user authentication:

```powershell
# 1. Execute Authentication & Security Tests (6 tests)
python -m unittest tests/test_varsa_auth.py

# 2. Execute Detection Engine, Pipeline & Evidence Tests (3 tests)
python -m unittest tests/test_varsa_engine.py
```
*All tests pass with 100% success.*

---

## 🔒 Security & Privacy Controls

* **Cryptographic Bit Integrity**: Any modification to a preserved evidence file immediately fails SHA-256 integrity checks.
* **Access Control**: Normal investigators can only inspect their own scan records and evidence dossiers; administrator privileges are strictly required for administrative functions.
* **Hot Database Backups**: Live snapshots created using SQLite's transactional online backup API to prevent corruption during active operations.
* **Data Erasure**: Self-service GDPR-compliant account and personal scan history purge functionality.
