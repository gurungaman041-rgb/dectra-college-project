"""
VARSA Shield AI — Seed Data & Reference Indexer
Populates baseline users, reference documents, and reference images.
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from flask import current_app
from backend.extensions import db
from backend.models.user import User
from backend.models.reference import ReferenceContent
from backend.services.image_detection import ImageSimilarityEngine
from backend.utils.security import calculate_sha256


def seed_database():
    """Seed initial administrator, demo user, and reference catalog."""
    # 1. Users
    admin = User.query.filter_by(email='admin@varsashield.ai').first()
    if not admin:
        admin = User(
            full_name='System Administrator',
            email='admin@varsashield.ai',
            role='admin',
            is_active=True
        )
        admin.set_password('Admin@123456')
        db.session.add(admin)

    demo = User.query.filter_by(email='demo@varsashield.ai').first()
    if not demo:
        demo = User(
            full_name='Enterprise Research User',
            email='demo@varsashield.ai',
            role='user',
            is_active=True
        )
        demo.set_password('Demo@123456')
        db.session.add(demo)

    db.session.commit()

    # 2. Reference Documents
    ref_folder = Path(current_app.config['REFERENCE_FOLDER'])
    ref_folder.mkdir(parents=True, exist_ok=True)

    text_samples = [
        {
            "id": "REF-TXT-001",
            "file_name": "ai_governance_framework.txt",
            "creator": "Global AI Ethics Consortium",
            "license": "Creative Commons CC-BY-4.0",
            "source_url": "https://standards.varsashield.ai/ai-governance-2026",
            "content": (
                "The Responsible Artificial Intelligence Architecture Framework mandates rigorous transparency, "
                "algorithmic explainability, verifiable data provenance, and intellectual property attribution. "
                "All automated systems deploying neural models must preserve immutable cryptographic audit trails "
                "and ensure that training data representations respect original authorial copyrights. "
                "Fair use doctrines require substantive contextual transformation and non-substitutive commercial purpose. "
                "Failure to document content provenance creates significant corporate compliance liabilities."
            )
        },
        {
            "id": "REF-TXT-002",
            "file_name": "enterprise_copyright_policy.txt",
            "creator": "VARSA Legal & Intellectual Property Council",
            "license": "All Rights Reserved - Proprietary Corporate Standard",
            "source_url": "https://legal.varsashield.ai/compliance/terms",
            "content": (
                "Digital content integrity and copyright infringement detection requires multi-layered mathematical analysis. "
                "Lexical alignment and sequence matching algorithms detect direct verbatim reproduction, while semantic vector "
                "embeddings and TF-IDF cosine similarity identify paraphrased and structured derivatives. "
                "Any reproduction exceeding twenty percent similarity across contiguous paragraphs constitutes potential unauthorized "
                "use requiring human review and verification before initiating legal notice and takedown proceedings."
            )
        },
        {
            "id": "REF-TXT-003",
            "file_name": "cybersecurity_forensic_evidence_handbook.txt",
            "creator": "Digital Evidence & Forensics Institute",
            "license": "Open Government Information License v3.0",
            "source_url": "https://forensics.org/standards/digital-custody",
            "content": (
                "Chain of custody in electronic discovery demands continuous integrity verification using asymmetric digital signatures "
                "and SHA-256 cryptographic digests. Evidence stored without tamper-evident verification is legally inadmissible in civil "
                "copyright litigation. Timestamps must be synchronized against universal coordinated time with immutable access logs."
            )
        }
    ]

    for item in text_samples:
        existing = ReferenceContent.query.filter_by(reference_id=item["id"]).first()
        if not existing:
            file_path = ref_folder / item["file_name"]
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(item["content"])

            file_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            ref_entry = ReferenceContent(
                reference_id=item["id"],
                content_type='text',
                file_name=item["file_name"],
                file_path=str(file_path),
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/plain',
                content_text=item["content"],
                source_url=item["source_url"],
                creator_info=item["creator"],
                license_info=item["license"],
                indexing_status='indexed',
                uploaded_by=admin.id
            )
            db.session.add(ref_entry)

    # 3. Reference Images
    # Create high-quality reference synthetic images using Pillow
    image_samples = [
        {
            "id": "REF-IMG-001",
            "file_name": "varsa_shield_official_seal.png",
            "creator": "VARSA Creative Studio",
            "license": "VARSA Trademark & Copyright Protected",
            "source_url": "https://assets.varsashield.ai/branding/seal",
            "bg_color": (10, 22, 40),
            "fg_color": (45, 212, 191),
            "text": "VARSA SHIELD AI"
        },
        {
            "id": "REF-IMG-002",
            "file_name": "digital_evidence_badge.png",
            "creator": "Cyber Forensics Bureau",
            "license": "Public Domain - Governmental Asset",
            "source_url": "https://forensics.org/badges/cyber",
            "bg_color": (26, 35, 50),
            "fg_color": (59, 130, 246),
            "text": "EVIDENCE SEALED"
        }
    ]

    for img_meta in image_samples:
        existing_img = ReferenceContent.query.filter_by(reference_id=img_meta["id"]).first()
        if not existing_img:
            img_path = ref_folder / img_meta["file_name"]
            img = Image.new('RGB', (400, 400), color=img_meta["bg_color"])
            draw = ImageDraw.Draw(img)
            # Draw decorative shapes
            draw.rectangle([30, 30, 370, 370], outline=img_meta["fg_color"], width=4)
            draw.ellipse([80, 80, 320, 320], outline=img_meta["fg_color"], width=3)
            draw.text((110, 190), img_meta["text"], fill=img_meta["fg_color"])
            img.save(str(img_path))

            fps = ImageSimilarityEngine.generate_fingerprints_from_path(str(img_path))
            file_hash = calculate_sha256(img_path)
            file_size = img_path.stat().st_size

            img_entry = ReferenceContent(
                reference_id=img_meta["id"],
                content_type='image',
                file_name=img_meta["file_name"],
                file_path=str(img_path),
                file_hash=file_hash,
                file_size=file_size,
                mime_type='image/png',
                image_hash_phash=fps["phash"],
                image_hash_dhash=fps["dhash"],
                source_url=img_meta["source_url"],
                creator_info=img_meta["creator"],
                license_info=img_meta["license"],
                indexing_status='indexed',
                uploaded_by=admin.id
            )
            db.session.add(img_entry)

    # 4. Reference Source Code
    code_samples = [
        {
            "id": "REF-CODE-001",
            "file_name": "qr_code_generator.py",
            "creator": "Open Source Python Ecosystem & AI Templates",
            "license": "MIT Open Source License",
            "source_url": "https://pypi.org/project/qrcode/",
            "content": (
                "import qrcode\n\n"
                "# Enter the data you want in your QR code\n"
                "data = input(\"Enter the text or URL to encode: \")\n\n"
                "# Create QR code\n"
                "qr = qrcode.QRCode(\n"
                "    version=1,\n"
                "    error_correction=qrcode.constants.ERROR_CORRECT_H,\n"
                "    box_size=10,\n"
                "    border=4\n"
                ")\n\n"
                "qr.add_data(data)\n"
                "qr.make(fit=True)\n\n"
                "# Generate QR code image\n"
                "img = qr.make_image(\n"
                "    fill_color=\"black\",\n"
                "    back_color=\"white\"\n"
                ")\n\n"
                "# Save QR code\n"
                "img.save(\"my_qrcode.png\")\n\n"
                "print(\"QR Code generated successfully!\")\n"
                "print(\"Saved as my_qrcode.png\")\n"
            )
        },
        {
            "id": "REF-CODE-002",
            "file_name": "web_scraper.py",
            "creator": "Python Web Scraping Standards",
            "license": "BSD-3-Clause",
            "source_url": "https://beautiful-soup-4.readthedocs.io/",
            "content": (
                "import requests\n"
                "from bs4 import BeautifulSoup\n\n"
                "# Send HTTP GET request to target URL\n"
                "url = 'https://example.com/articles'\n"
                "headers = {'User-Agent': 'Mozilla/5.0'}\n"
                "response = requests.get(url, headers=headers)\n\n"
                "if response.status_code == 200:\n"
                "    soup = BeautifulSoup(response.text, 'html.parser')\n"
                "    titles = [h2.get_text(strip=True) for h2 in soup.find_all('h2')]\n"
                "    print(f'Found {len(titles)} headings')\n"
                "    for idx, title in enumerate(titles, 1):\n"
                "        print(f'{idx}. {title}')\n"
            )
        },
        {
            "id": "REF-CODE-003",
            "file_name": "jwt_auth_service.py",
            "creator": "Cyber Forensics Security Standards",
            "license": "Apache 2.0",
            "source_url": "https://standards.varsashield.ai/auth/jwt",
            "description": "VARSA Security Standards Repository",
            "content": (
                "import jwt\n"
                "from datetime import datetime, timedelta\n\n"
                "SECRET_KEY = 'secure_enterprise_jwt_secret'\n"
                "ALGORITHM = 'HS256'\n\n"
                "def create_access_token(data: dict, expires_delta: int = 3600) -> str:\n"
                "    to_encode = data.copy()\n"
                "    expire = datetime.utcnow() + timedelta(seconds=expires_delta)\n"
                "    to_encode.update({'exp': expire, 'iat': datetime.utcnow()})\n"
                "    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)\n\n"
                "def verify_access_token(token: str) -> dict:\n"
                "    try:\n"
                "        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])\n"
                "        return payload\n"
                "    except jwt.PyJWTError:\n"
                "        return {}\n"
            )
        }
    ]

    for item in code_samples:
        existing_code = ReferenceContent.query.filter_by(reference_id=item["id"]).first()
        if not existing_code:
            file_path = ref_folder / item["file_name"]
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(item["content"])

            file_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            code_entry = ReferenceContent(
                reference_id=item["id"],
                content_type='code',
                file_name=item["file_name"],
                file_path=str(file_path),
                file_hash=file_hash,
                file_size=file_size,
                mime_type='text/x-python',
                content_text=item["content"],
                source_url=item["source_url"],
                creator_info=item["creator"],
                license_info=item["license"],
                description=item.get("description", ""),
                indexing_status='indexed',
                uploaded_by=admin.id
            )
            db.session.add(code_entry)

    db.session.commit()
    ensure_public_code_corpus(admin_id=admin.id)


def ensure_public_code_corpus(admin_id: int = None):
    """
    Idempotently seed indexed public code repository references (GitHub, Stack Overflow,
    official documentation) so local forensic comparison works reliably even offline.
    """
    if admin_id is None:
        admin = User.query.filter_by(role='admin').first() or User.query.first()
        admin_id = admin.id if admin else None

    ref_folder = Path(current_app.config['REFERENCE_FOLDER'])
    ref_folder.mkdir(parents=True, exist_ok=True)

    public_code_samples = [
        {
            "id": "REF-PUB-001",
            "file_name": "binary_search.py",
            "mime_type": "text/x-python",
            "creator": "TheAlgorithms/Python (GitHub)",
            "license": "MIT License",
            "source_url": "https://github.com/TheAlgorithms/Python/blob/master/searches/binary_search.py",
            "description": "GitHub Public Repository — TheAlgorithms/Python",
            "content": (
                "def binary_search(sorted_collection: list[int], item: int) -> int:\n"
                "    left = 0\n"
                "    right = len(sorted_collection) - 1\n"
                "    while left <= right:\n"
                "        midpoint = left + (right - left) // 2\n"
                "        current_item = sorted_collection[midpoint]\n"
                "        if current_item == item:\n"
                "            return midpoint\n"
                "        elif item < current_item:\n"
                "            right = midpoint - 1\n"
                "        else:\n"
                "            left = midpoint + 1\n"
                "    return -1\n"
            )
        },
        {
            "id": "REF-PUB-002",
            "file_name": "quick_sort.py",
            "mime_type": "text/x-python",
            "creator": "TheAlgorithms/Python (GitHub)",
            "license": "MIT License",
            "source_url": "https://github.com/TheAlgorithms/Python/blob/master/sorts/quick_sort.py",
            "description": "GitHub Public Repository — TheAlgorithms/Python",
            "content": (
                "def quick_sort(collection: list) -> list:\n"
                "    if len(collection) < 2:\n"
                "        return collection\n"
                "    pivot = collection.pop()\n"
                "    greater = []\n"
                "    lesser = []\n"
                "    for element in collection:\n"
                "        if element > pivot:\n"
                "            greater.append(element)\n"
                "        else:\n"
                "            lesser.append(element)\n"
                "    return quick_sort(lesser) + [pivot] + quick_sort(greater)\n"
            )
        },
        {
            "id": "REF-PUB-003",
            "file_name": "merge_sort.py",
            "mime_type": "text/x-python",
            "creator": "TheAlgorithms/Python (GitHub)",
            "license": "MIT License",
            "source_url": "https://github.com/TheAlgorithms/Python/blob/master/sorts/merge_sort.py",
            "description": "GitHub Public Repository — TheAlgorithms/Python",
            "content": (
                "def merge_sort(collection: list) -> list:\n"
                "    def merge(left: list, right: list) -> list:\n"
                "        result = []\n"
                "        while left and right:\n"
                "            if left[0] <= right[0]:\n"
                "                result.append(left.pop(0))\n"
                "            else:\n"
                "                result.append(right.pop(0))\n"
                "        return result + left + right\n\n"
                "    if len(collection) <= 1:\n"
                "        return collection\n"
                "    mid_index = len(collection) // 2\n"
                "    return merge(merge_sort(collection[:mid_index]), merge_sort(collection[mid_index:]))\n"
            )
        },
        {
            "id": "REF-PUB-004",
            "file_name": "debounce.js",
            "mime_type": "application/javascript",
            "creator": "Stack Overflow Community / MDN Pattern",
            "license": "CC BY-SA 4.0",
            "source_url": "https://stackoverflow.com/questions/24004791/what-is-the-debounce-function-in-javascript",
            "description": "Stack Overflow Accepted Answer — JavaScript Debounce",
            "content": (
                "function debounce(func, wait, immediate) {\n"
                "    let timeout;\n"
                "    return function executedFunction() {\n"
                "        const context = this;\n"
                "        const args = arguments;\n"
                "        const later = function() {\n"
                "            timeout = null;\n"
                "            if (!immediate) func.apply(context, args);\n"
                "        };\n"
                "        const callNow = immediate && !timeout;\n"
                "        clearTimeout(timeout);\n"
                "        timeout = setTimeout(later, wait);\n"
                "        if (callNow) func.apply(context, args);\n"
                "    };\n"
                "}\n"
            )
        },
        {
            "id": "REF-PUB-005",
            "file_name": "BinarySearch.java",
            "mime_type": "text/x-java-source",
            "creator": "TheAlgorithms/Java (GitHub)",
            "license": "MIT License",
            "source_url": "https://github.com/TheAlgorithms/Java/blob/master/src/main/java/com/thealgorithms/searches/BinarySearch.java",
            "description": "GitHub Public Repository — TheAlgorithms/Java",
            "content": (
                "public class BinarySearch {\n"
                "    public static int binarySearch(int[] arr, int target) {\n"
                "        int left = 0;\n"
                "        int right = arr.length - 1;\n"
                "        while (left <= right) {\n"
                "            int mid = left + (right - left) / 2;\n"
                "            if (arr[mid] == target) {\n"
                "                return mid;\n"
                "            }\n"
                "            if (arr[mid] < target) {\n"
                "                left = mid + 1;\n"
                "            } else {\n"
                "                right = mid - 1;\n"
                "            }\n"
                "        }\n"
                "        return -1;\n"
                "    }\n"
                "}\n"
            )
        },
        {
            "id": "REF-PUB-006",
            "file_name": "dijkstra_shortest_path.py",
            "mime_type": "text/x-python",
            "creator": "TheAlgorithms/Python (GitHub)",
            "license": "MIT License",
            "source_url": "https://github.com/TheAlgorithms/Python/blob/master/graphs/dijkstra.py",
            "description": "GitHub Public Repository — Graph Shortest Path",
            "content": (
                "import heapq\n\n"
                "def dijkstra(graph: dict, start: str) -> dict:\n"
                "    distances = {node: float('inf') for node in graph}\n"
                "    distances[start] = 0\n"
                "    priority_queue = [(0, start)]\n"
                "    while priority_queue:\n"
                "        current_distance, current_node = heapq.heappop(priority_queue)\n"
                "        if current_distance > distances[current_node]:\n"
                "            continue\n"
                "        for neighbor, weight in graph[current_node].items():\n"
                "            distance = current_distance + weight\n"
                "            if distance < distances[neighbor]:\n"
                "                distances[neighbor] = distance\n"
                "                heapq.heappush(priority_queue, (distance, neighbor))\n"
                "    return distances\n"
            )
        }
    ]

    added = False
    for item in public_code_samples:
        existing = ReferenceContent.query.filter_by(reference_id=item["id"]).first()
        if existing:
            continue
        file_path = ref_folder / item["file_name"]
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(item["content"])
        file_hash = calculate_sha256(file_path)
        file_size = file_path.stat().st_size

        entry = ReferenceContent(
            reference_id=item["id"],
            content_type='code',
            file_name=item["file_name"],
            file_path=str(file_path),
            file_hash=file_hash,
            file_size=file_size,
            mime_type=item["mime_type"],
            content_text=item["content"],
            source_url=item["source_url"],
            creator_info=item["creator"],
            license_info=item["license"],
            description=item["description"],
            indexing_status='indexed',
            uploaded_by=admin_id
        )
        db.session.add(entry)
        added = True

    if added:
        db.session.commit()
