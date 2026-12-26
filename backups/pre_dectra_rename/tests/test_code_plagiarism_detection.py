"""
VARSA Shield AI — Online & Local Source Code Plagiarism Detection Test Suite
Tests exact matches, variable/formatting/comment-invariant matches, multi-language
function extraction, false-positive evidence guards, mocked HTTPS online search,
SSRF/redirect protection, end-to-end Flask routes, results UI, and PDF generation.
"""
import json
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.detection import Detection
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.models.report import Report
from backend.services.code_detection import CodeSimilarityEngine
from backend.services.online_code_search import OnlineCodeSearchService
from backend.services.analysis_pipeline import AnalysisPipeline
from backend.services.report_service import ReportGeneratorService
from backend.utils.seed_data import ensure_public_code_corpus


class TestCodePlagiarismDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app('testing')
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

        cls.user = User(
            full_name='Code Forensics Auditor',
            email='code_auditor@varsashield.ai',
            role='user',
            is_active=True
        )
        cls.user.set_password('AuditCode@2026')
        db.session.add(cls.user)
        db.session.commit()

        ensure_public_code_corpus(admin_id=cls.user.id)

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.app_context.pop()

    def setUp(self):
        self.client = self.app.test_client()
        self.client.post('/auth/login', data={
            'email': 'code_auditor@varsashield.ai',
            'password': 'AuditCode@2026'
        }, follow_redirects=True)

    def test_01_exact_and_reformatted_comment_edited_python_match(self):
        """Detect exact and comment/spacing/variable-renamed Python plagiarism."""
        ref_code = (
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
        renamed_code = (
            "# Copied from GitHub and renamed variables + added extra spacing\n"
            "def find_value(arr, target):\n\n"
            "    low = 0\n"
            "    high = len(arr) - 1\n"
            "    while low <= high:\n"
            "        mid = low + (high - low) // 2  # midpoint calculation\n"
            "        val = arr[mid]\n"
            "        if val == target:\n"
            "            return mid\n"
            "        elif target < val:\n"
            "            high = mid - 1\n"
            "        else:\n"
            "            low = mid + 1\n"
            "    return -1\n"
        )

        res = CodeSimilarityEngine.compare_code(renamed_code, ref_code, "Python", "Python")
        self.assertGreaterEqual(res["similarity_score"], 75.0)
        self.assertLessEqual(res["originality_score"], 25.0)
        self.assertEqual(res["detection_status"], "Confirmed Match")
        self.assertGreater(len(res["matched_sections"]), 0)
        self.assertGreater(len(res["matched_functions"]), 0)

    def test_02_javascript_and_java_comment_and_url_string_preservation(self):
        """Ensure // inside strings (URLs) is not stripped and Java/JS methods extract cleanly."""
        js_code = (
            '// Fetch from GitHub URL\n'
            'const endpoint = "https://api.github.com/users/octocat";\n'
            'function debounce(fn, delay, immediate) {\n'
            '    let timer;\n'
            '    return function wrapper() {\n'
            '        const ctx = this;\n'
            '        const params = arguments;\n'
            '        clearTimeout(timer);\n'
            '        timer = setTimeout(function() { fn.apply(ctx, params); }, delay);\n'
            '    };\n'
            '}\n'
        )
        cleaned = CodeSimilarityEngine.strip_comments_and_docstrings(js_code, "JavaScript")
        self.assertIn("https://api.github.com/users/octocat", cleaned)
        self.assertNotIn("Fetch from GitHub URL", cleaned)

        java_ref = ReferenceContent.query.filter_by(reference_id="REF-PUB-005").first()
        self.assertIsNotNone(java_ref)
        java_renamed = (
            "public class SearchTool {\n"
            "    // Renamed variables and methods\n"
            "    public static int findIndex(int[] nums, int key) {\n"
            "        int low = 0;\n"
            "        int high = nums.length - 1;\n"
            "        while (low <= high) {\n"
            "            int mid = low + (high - low) / 2;\n"
            "            if (nums[mid] == key) {\n"
            "                return mid;\n"
            "            }\n"
            "            if (nums[mid] < key) {\n"
            "                low = mid + 1;\n"
            "            } else {\n"
            "                high = mid - 1;\n"
            "            }\n"
            "        }\n"
            "        return -1;\n"
            "    }\n"
            "}\n"
        )
        java_res = CodeSimilarityEngine.compare_code(java_renamed, java_ref.content_text, "Java", "Java")
        self.assertGreaterEqual(java_res["similarity_score"], 75.0)
        self.assertEqual(java_res["detection_status"], "Confirmed Match")
        self.assertIn("findIndex", [f["target_function"] for f in java_res["matched_functions"]])

    def test_03_insufficient_evidence_guard_prevents_false_confirmed_claims(self):
        """Tiny snippets or different short operators must not be falsely flagged as Confirmed Match."""
        tiny_a = "x = 1\ny = 2\nprint(x + y)"
        res_tiny = CodeSimilarityEngine.compare_code(tiny_a, tiny_a, "Python", "Python")
        self.assertNotEqual(res_tiny["detection_status"], "Confirmed Match")

        short_add = "def add_nums(a, b):\n    return a + b"
        short_mul = "def mul_nums(x, y):\n    return x * y"
        res_diff_op = CodeSimilarityEngine.compare_code(short_add, short_mul, "Python", "Python")
        self.assertNotEqual(res_diff_op["detection_status"], "Confirmed Match")

        unrelated = (
            "def compute_invoice_total(items, tax_rate):\n"
            "    subtotal = sum(item['price'] * item['qty'] for item in items)\n"
            "    discount = 0.1 * subtotal if subtotal > 100 else 0.0\n"
            "    return round((subtotal - discount) * (1 + tax_rate), 2)\n"
        )
        ref_dijkstra = ReferenceContent.query.filter_by(reference_id="REF-PUB-006").first()
        res_unrel = CodeSimilarityEngine.compare_code(unrelated, ref_dijkstra.content_text, "Python", "Python")
        self.assertEqual(res_unrel["detection_status"], "No Significant Match")
        self.assertLess(res_unrel["similarity_score"], 35.0)

    def test_04_online_search_ssrf_redirect_and_mocked_stackoverflow_match(self):
        """Verify HTTPS-only SSRF guards, query fallback, and mocked Stack Overflow attribution."""
        # Non-HTTPS rejected
        ok_http, msg_http, _ = OnlineCodeSearchService.validate_https_url("http://github.com/owner/repo")
        self.assertFalse(ok_http)
        self.assertIn("HTTPS", msg_http)

        # Loopback / private rejected
        ok_local, _, _ = OnlineCodeSearchService.validate_https_url("https://127.0.0.1/secret.py")
        self.assertFalse(ok_local)

        # Redirect to loopback blocked in _safe_https_get
        redirect_resp = MagicMock()
        redirect_resp.is_redirect = True
        redirect_resp.is_permanent_redirect = False
        redirect_resp.status_code = 302
        redirect_resp.headers = {"Location": "http://127.0.0.1:8080/internal"}

        with patch("backend.services.online_code_search.OnlineCodeSearchService.validate_https_url",
                   side_effect=[(True, "OK", "https://example.com/start"), (False, "Only HTTPS URLs are permitted", None)]):
            with patch("backend.services.online_code_search.requests.get", return_value=redirect_resp):
                with self.assertRaises(ValueError):
                    OnlineCodeSearchService._safe_https_get("https://example.com/start")

        # Mocked Stack Overflow search returning matching code block
        so_code = (
            "def dijkstra(graph, start):\n"
            "    distances = {node: float('inf') for node in graph}\n"
            "    distances[start] = 0\n"
            "    pq = [(0, start)]\n"
            "    while pq:\n"
            "        dist, node = heapq.heappop(pq)\n"
            "        if dist > distances[node]:\n"
            "            continue\n"
            "        for nxt, w in graph[node].items():\n"
            "            if dist + w < distances[nxt]:\n"
            "                distances[nxt] = dist + w\n"
            "                heapq.heappush(pq, (dist + w, nxt))\n"
            "    return distances\n"
        )
        search_resp = MagicMock(status_code=200)
        search_resp.json.return_value = {
            "items": [{
                "question_id": 999001,
                "title": "Dijkstra shortest path in Python",
                "link": "https://stackoverflow.com/questions/999001/dijkstra-python",
                "owner": {"display_name": "GraphDev"},
                "body": f"<pre><code>{so_code}</code></pre>"
            }]
        }
        ans_resp = MagicMock(status_code=200)
        ans_resp.json.return_value = {"items": []}

        with patch("backend.services.online_code_search.requests.get", side_effect=[search_resp, ans_resp]):
            online_res = OnlineCodeSearchService.search_online_sources(
                target_code=so_code,
                target_lang="Python",
                threshold=0.30,
                enable_online=True
            )

        self.assertGreaterEqual(len(online_res["matches"]), 1)
        top = online_res["matches"][0]
        self.assertEqual(top["source_platform"], "Stack Overflow")
        self.assertEqual(top["source_url"], "https://stackoverflow.com/questions/999001/dijkstra-python")
        self.assertEqual(top["comparison"]["detection_status"], "Confirmed Match")
        self.assertIn("does not scan the entire internet", online_res["limitation_notice"])

    def test_05_end_to_end_code_route_pipeline_results_and_pdf_with_none_metadata(self):
        """Submit copied code via /detection/code, run pipeline, verify results UI & PDF report."""
        # Add a reference with None optional metadata to verify PDF generator never crashes
        sparse_ref = ReferenceContent(
            reference_id='REF-SPARSE-CODE-01',
            content_type='code',
            file_name='custom_algo.py',
            file_path='storage/references/custom_algo.py',
            content_text=(
                "def calculate_moving_average(values, window_size):\n"
                "    result = []\n"
                "    for idx in range(len(values) - window_size + 1):\n"
                "        window = values[idx:idx + window_size]\n"
                "        result.append(sum(window) / window_size)\n"
                "    return result\n"
            ),
            creator_info=None,
            license_info=None,
            source_url=None,
            uploaded_by=self.user.id
        )
        db.session.add(sparse_ref)
        db.session.commit()

        # Submit renamed copy of sparse_ref + binary_search via POST /detection/code
        submitted_code = (
            "# Renamed implementation\n"
            "def compute_rolling_avg(series, win):\n"
            "    output = []\n"
            "    for i in range(len(series) - win + 1):\n"
            "        chunk = series[i:i + win]\n"
            "        output.append(sum(chunk) / win)\n"
            "    return output\n"
        )
        resp = self.client.post('/detection/code', data={
            'pasted_code': submitted_code,
            'online_search_submitted': '1'
            # enable_online_search intentionally omitted -> offline/local mode
        }, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)

        detection = Detection.query.filter_by(detection_type='code').order_by(Detection.id.desc()).first()
        self.assertIsNotNone(detection)
        job = AnalysisJob.query.filter_by(detection_id=detection.id).first()
        self.assertIsNotNone(job)

        pipeline = AnalysisPipeline(self.app)
        run_res = pipeline.run_analysis_sync(job.analysis_id)
        self.assertTrue(run_res["success"], f"Pipeline failed: {run_res.get('error')}")

        db.session.refresh(detection)
        db.session.refresh(job)
        self.assertGreaterEqual(detection.similarity_score, 75.0)
        self.assertGreaterEqual(detection.match_count, 1)

        job_results = json.loads(job.results_json)
        self.assertEqual(job_results["detection_status"], "Confirmed Match")
        self.assertLessEqual(job_results["originality_score"], 25.0)
        self.assertIsNotNone(job_results["search_scope"])

        # Verify results HTML renders required report fields
        res_page = self.client.get(f'/results/{detection.detection_id}')
        self.assertEqual(res_page.status_code, 200)
        html_text = res_page.data.decode('utf-8')
        self.assertIn("Confirmed Match", html_text)
        self.assertIn("Originality", html_text)
        self.assertIn("Similarity Score", html_text)
        self.assertIn("Matching Code Sections", html_text)
        self.assertIn("Source Website / Repository", html_text)

        # Verify PDF Report generated cleanly without NoneType xml_escape errors
        report = Report.query.filter_by(detection_id=detection.id).order_by(Report.generated_at.desc()).first()
        if report is None:
            report = ReportGeneratorService.generate_pdf_report(detection, self.user.id)
        self.assertIsNotNone(report)
        self.assertTrue(Path(report.file_path).exists())
        self.assertGreater(report.file_size, 1000)

    def test_06_code_file_upload_encodings_filenames_and_validation(self):
        """Verify code file uploads handle UTF-16, UTF-8 BOM, non-ASCII filenames, empty files, and binary spoofs."""
        import io
        from backend.utils.security import get_safe_filename, validate_file_signature

        # 1. Non-ASCII filename preserves extension
        safe = get_safe_filename("अमन.py", prefix="src")
        self.assertTrue(safe.endswith(".py"), f"Extension lost: {safe}")

        # 2. UTF-16 encoded .py file uploads and decodes cleanly without null bytes
        utf16_bytes = "def greet(name):\n    return f'Hi {name}'\n".encode("utf-16")
        self.assertTrue(validate_file_signature(utf16_bytes, "greet.py"))
        resp_utf16 = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(utf16_bytes), 'अमन.py'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=False)
        self.assertEqual(resp_utf16.status_code, 302)
        det_utf16 = Detection.query.filter_by(detection_type='code').order_by(Detection.id.desc()).first()
        self.assertTrue(det_utf16.file_name.endswith('.py'))
        self.assertIn("def greet(name):", det_utf16.extracted_text)
        self.assertNotIn("\x00", det_utf16.extracted_text)

        # 3. UTF-8 BOM + extended code extension (.json) uploads cleanly
        bom_json = b'\xef\xbb\xbf{"service": "varsa", "valid": true}\n'
        resp_json = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(bom_json), 'config.json'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=False)
        self.assertEqual(resp_json.status_code, 302)

        # 4. Empty file shows clear message instead of crashing
        resp_empty = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(b'   \n'), 'empty.py'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=True)
        self.assertEqual(resp_empty.status_code, 200)
        self.assertIn("Uploaded code file is empty", resp_empty.data.decode('utf-8'))

        # 5. Disguised binary file with NUL bytes is rejected cleanly
        spoof_bytes = b'MZ\x90\x00\x03\x00\x00\x00binary_payload'
        self.assertFalse(validate_file_signature(spoof_bytes, 'malware.py'))
        resp_spoof = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(spoof_bytes), 'malware.py'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=True)
        self.assertEqual(resp_spoof.status_code, 200)
        self.assertIn("binary or corrupted", resp_spoof.data.decode('utf-8'))

    def test_07_resubmitted_same_code_detection_privacy_and_indentation(self):
        """Resubmitting identical, renamed, or variable-edited code detects against user's prior submission."""
        import io
        # 1. Verify .txt files with Python code detect language as Python
        sample_py = (
            "class CacheSettings:\n"
            "    TTL_SECONDS = 3600\n"
            "    MAX_ENTRIES = 500\n"
            "    STORAGE_MODE = 'memory'\n"
            "    EVICTION_POLICY = 'lru'\n\n"
            "    ALLOWED_REGIONS = {'us-east', 'eu-west', 'ap-south'}\n"
            "    RETRY_BACKOFF = (1, 2, 4, 8)\n"
            "    ENABLE_COMPRESSION = True\n\n"
            "    @classmethod\n"
            "    def describe(cls):\n"
            "        return {\n"
            "            'ttl': cls.TTL_SECONDS,\n"
            "            'max_entries': cls.MAX_ENTRIES,\n"
            "            'mode': cls.STORAGE_MODE,\n"
            "            'policy': cls.EVICTION_POLICY,\n"
            "            'regions': sorted(cls.ALLOWED_REGIONS),\n"
            "            'backoff': cls.RETRY_BACKOFF,\n"
            "            'compress': cls.ENABLE_COMPRESSION,\n"
            "        }\n"
        )
        self.assertEqual(CodeSimilarityEngine.detect_language("snippet.txt", sample_py), "Python")

        # 2. First submission of unique code -> No Significant Match (0.0%)
        resp1 = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(sample_py.encode('utf-8')), 'cache_cfg.py'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=False)
        self.assertEqual(resp1.status_code, 302)
        det1 = Detection.query.filter_by(detection_type='code').order_by(Detection.id.desc()).first()
        job1 = AnalysisJob.query.filter_by(detection_id=det1.id).first()
        pipeline = AnalysisPipeline(self.app)
        res1 = pipeline.run_analysis_sync(job1.analysis_id)
        self.assertTrue(res1["success"])
        db.session.refresh(det1)
        self.assertEqual(det1.similarity_score, 0.0)

        # 3. Second submission with renamed filename (exact same code) -> 100.0% Confirmed Match
        resp2 = self.client.post('/detection/code', data={
            'code_file': (io.BytesIO(sample_py.encode('utf-8')), '1pgm.py'),
            'online_search_submitted': '1'
        }, content_type='multipart/form-data', follow_redirects=False)
        self.assertEqual(resp2.status_code, 302)
        det2 = Detection.query.filter_by(detection_type='code').order_by(Detection.id.desc()).first()
        job2 = AnalysisJob.query.filter_by(detection_id=det2.id).first()
        res2 = pipeline.run_analysis_sync(job2.analysis_id)
        self.assertTrue(res2["success"])
        db.session.refresh(det2)
        db.session.refresh(job2)
        self.assertEqual(det2.similarity_score, 100.0)
        self.assertGreaterEqual(det2.match_count, 1)
        j2_data = json.loads(job2.results_json)
        self.assertEqual(j2_data["detection_status"], "Confirmed Match")
        self.assertGreaterEqual(j2_data["search_scope"]["previous_submissions_checked"], 1)

        # Verify results HTML renders Previous Submission attribution
        page2 = self.client.get(f'/results/{det2.detection_id}')
        self.assertEqual(page2.status_code, 200)
        html2 = page2.data.decode('utf-8')
        self.assertIn("Previous Submission", html2)
        self.assertIn("Confirmed Match", html2)
        self.assertIn("Prior Submissions Checked", html2)

        # Verify PDF report generates cleanly for previous submission match
        rep2 = Report.query.filter_by(detection_id=det2.id).order_by(Report.generated_at.desc()).first()
        if rep2 is None:
            rep2 = ReportGeneratorService.generate_pdf_report(det2, self.user.id)
        self.assertIsNotNone(rep2)
        self.assertTrue(Path(rep2.file_path).exists())
        self.assertGreater(rep2.file_size, 1000)

        # 4. Pasted indented code preserves relative indentation and matches prior submission
        indented_variant = (
            "        # Modified comment and whitespace\n"
            "        class StorageConfig:\n"
            "            EXPIRE_SEC = 3600\n"
            "            LIMIT_ITEMS = 500\n"
            "            BACKEND_KIND = 'memory'\n"
            "            DROP_RULE = 'lru'\n\n"
            "            VALID_ZONES = {'us-east', 'eu-west', 'ap-south'}\n"
            "            DELAY_STEPS = (1, 2, 4, 8)\n"
            "            USE_GZIP = True\n\n"
            "            @classmethod\n"
            "            def summarize(cls):\n"
            "                return {\n"
            "                    'ttl': cls.EXPIRE_SEC,\n"
            "                    'max_entries': cls.LIMIT_ITEMS,\n"
            "                    'mode': cls.BACKEND_KIND,\n"
            "                    'policy': cls.DROP_RULE,\n"
            "                    'regions': sorted(cls.VALID_ZONES),\n"
            "                    'backoff': cls.DELAY_STEPS,\n"
            "                    'compress': cls.USE_GZIP,\n"
            "                }\n"
        )
        resp3 = self.client.post('/detection/code', data={
            'pasted_code': indented_variant,
            'online_search_submitted': '1'
        }, follow_redirects=False)
        self.assertEqual(resp3.status_code, 302)
        det3 = Detection.query.filter_by(detection_type='code').order_by(Detection.id.desc()).first()
        self.assertTrue(det3.extracted_text.startswith("# Modified comment"))
        job3 = AnalysisJob.query.filter_by(detection_id=det3.id).first()
        res3 = pipeline.run_analysis_sync(job3.analysis_id)
        self.assertTrue(res3["success"])
        db.session.refresh(det3)
        self.assertGreaterEqual(det3.similarity_score, 75.0)

        # 5. Cross-user privacy: a different user submitting the same code must NOT match user 1's submission
        other_user = User(
            full_name='Separate Auditor',
            email='separate_auditor@varsashield.ai',
            role='user',
            is_active=True
        )
        other_user.set_password('OtherPass@2026')
        db.session.add(other_user)
        db.session.commit()

        other_det_path = Path(self.app.config['UPLOAD_FOLDER']) / 'other_user_cache_cfg.py'
        other_det_path.write_text(sample_py, encoding='utf-8')
        det_other = Detection(
            user_id=other_user.id,
            detection_type='code',
            file_name='other_user_cache_cfg.py',
            file_path=str(other_det_path),
            file_hash='other_hash',
            file_size=len(sample_py),
            extracted_text=sample_py,
            word_count=len(sample_py.split()),
            char_count=len(sample_py),
            status='uploaded'
        )
        db.session.add(det_other)
        db.session.commit()
        job_other = AnalysisJob(
            detection_id=det_other.id,
            user_id=other_user.id,
            analysis_type='code',
            status='pending',
            settings_json=json.dumps({"enable_online_search": False})
        )
        db.session.add(job_other)
        db.session.commit()
        res_other = pipeline.run_analysis_sync(job_other.analysis_id)
        self.assertTrue(res_other["success"])
        db.session.refresh(det_other)
        self.assertEqual(det_other.similarity_score, 0.0)

    def test_08_different_programs_do_not_falsely_match(self):
        """Genuinely different algorithms and scripts must remain 'No Significant Match' (<25%)."""
        p_fact = "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n - 1)\nprint(factorial(5))\n"
        p_fib = "def fibonacci(n):\n    a, b = 0, 1\n    for _ in range(n):\n        print(a)\n        a, b = b, a + b\nfibonacci(10)\n"
        p_prime = "def is_prime(num):\n    if num < 2:\n        return False\n    for i in range(2, int(num ** 0.5) + 1):\n        if num % i == 0:\n            return False\n    return True\n"
        for a, b in [(p_fact, p_fib), (p_fact, p_prime), (p_fib, p_prime)]:
            res = CodeSimilarityEngine.compare_code(a, b, "Python", "Python", threshold=0.30)
            self.assertEqual(res["detection_status"], "No Significant Match")
            self.assertLess(res["similarity_score"], 25.0)

        qr_ref = ReferenceContent.query.filter_by(reference_id="REF-CODE-001").first()
        web_ref = ReferenceContent.query.filter_by(reference_id="REF-CODE-002").first()
        qs_ref = ReferenceContent.query.filter_by(reference_id="REF-PUB-002").first()
        ms_ref = ReferenceContent.query.filter_by(reference_id="REF-PUB-003").first()
        if qr_ref and web_ref:
            res = CodeSimilarityEngine.compare_code(qr_ref.content_text, web_ref.content_text, "Python", "Python")
            self.assertEqual(res["detection_status"], "No Significant Match")
            self.assertLess(res["similarity_score"], 25.0)
        if qs_ref and ms_ref:
            res = CodeSimilarityEngine.compare_code(qs_ref.content_text, ms_ref.content_text, "Python", "Python")
            self.assertEqual(res["detection_status"], "No Significant Match")
            self.assertLess(res["similarity_score"], 25.0)

    def test_09_two_box_code_compare_endpoint_and_ui(self):
        """Test two-box /detection/code UI and /detection/code/compare API across all input combinations."""
        import io
        import logging

        # 0. Verify UI renders both boxes, ANALYZE button, and endpoint hook cleanly
        page = self.client.get('/detection/code')
        self.assertEqual(page.status_code, 200)
        html = page.data.decode('utf-8')
        for marker in [
            '1. Original Source Code',
            '2. Copyright / Reference Code',
            'id="original_code_file"',
            'id="original_code_text"',
            'id="reference_code_file"',
            'id="reference_code_text"',
            'id="btn_analyze_compare"',
            '/detection/code/compare',
            'id="code_compare_error"',
            'id="code_compare_result"',
            'data-bound' if False else 'dataset.bound',
        ]:
            self.assertIn(marker, html)
        self.assertEqual(html.count('id="btn_analyze_compare"'), 1)

        base_py = (
            "def binary_search(sorted_collection, item):\n"
            "    # Standard iterative binary search\n"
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
        renamed_comment_fmt_py = (
            "# Renamed variables, modified comments, and extra blank lines\n\n"
            "def locate_target(arr, key):\n\n"
            "    low = 0\n"
            "    high = len(arr) - 1\n"
            "    while low <= high:\n"
            "        mid = low + (high - low) // 2  # middle index\n"
            "        val = arr[mid]\n"
            "        if val == key:\n"
            "            return mid\n"
            "        elif key < val:\n"
            "            high = mid - 1\n"
            "        else:\n"
            "            low = mid + 1\n"
            "    return -1\n"
        )
        partial_py = (
            "def load_header(path):\n"
            "    with open(path, 'r') as fh:\n"
            "        return fh.readline().strip()\n\n"
            "def format_banner(title):\n"
            "    return f'=== {title.upper()} ==='\n\n"
            + base_py
        )
        different_py = (
            "class InvoiceBuilder:\n"
            "    def __init__(self, tax_rate=0.18):\n"
            "        self.tax_rate = tax_rate\n"
            "        self.items = []\n\n"
            "    def add_line(self, name, qty, price):\n"
            "        self.items.append({'name': name, 'qty': qty, 'price': price})\n\n"
            "    def grand_total(self):\n"
            "        subtotal = sum(i['qty'] * i['price'] for i in self.items)\n"
            "        return round(subtotal * (1 + self.tax_rate), 2)\n"
        )

        # Capture debug logs and confirm source code body is NOT leaked into logs
        with self.assertLogs(self.app.logger, level=logging.INFO) as log_ctx:
            # TEST 1a: Paste identical code in both boxes
            r1 = self.client.post('/detection/code/compare', data={
                'original_code': base_py,
                'reference_code': base_py,
            })
            self.assertEqual(r1.status_code, 200)
            d1 = r1.get_json()
            self.assertTrue(d1['success'])
            self.assertEqual(d1['similarity_score'], 100.0)
            self.assertEqual(d1['detection_status'], 'Confirmed Match')
            self.assertEqual(d1['original']['source'], 'paste')
            self.assertEqual(d1['reference']['source'], 'paste')
            self.assertGreater(len(d1['matched_sections']), 0)
            self.assertGreater(len(d1['matched_functions']), 0)
            self.assertGreater(d1['matched_line_count'], 0)
            self.assertEqual(d1['different_line_count'], 0)

        joined_logs = "\n".join(log_ctx.output)
        self.assertIn("original_received=True", joined_logs)
        self.assertIn("reference_received=True", joined_logs)
        self.assertIn("Passing both inputs to CodeSimilarityEngine.compare_code", joined_logs)
        self.assertIn("Comparison executed", joined_logs)
        self.assertIn("Returning comparison JSON response successfully", joined_logs)
        self.assertNotIn("sorted_collection", joined_logs)

        # TEST 1b: Paste code with renamed variables, changed comments, and formatting
        r1b = self.client.post('/detection/code/compare', data={
            'original_code': base_py,
            'reference_code': renamed_comment_fmt_py,
        })
        self.assertEqual(r1b.status_code, 200)
        d1b = r1b.get_json()
        self.assertTrue(d1b['success'])
        self.assertGreaterEqual(d1b['similarity_score'], 75.0)
        self.assertEqual(d1b['detection_status'], 'Confirmed Match')
        self.assertGreater(len(d1b['matched_sections']), 0)

        # TEST 1c: Partially copied code
        r1c = self.client.post('/detection/code/compare', data={
            'original_code': partial_py,
            'reference_code': base_py,
        })
        self.assertEqual(r1c.status_code, 200)
        d1c = r1c.get_json()
        self.assertTrue(d1c['success'])
        self.assertGreaterEqual(d1c['similarity_score'], 75.0)
        self.assertGreater(d1c['different_line_count'], 0)
        self.assertGreater(d1c['matched_line_count'], 0)

        # TEST 2: Upload original code file + paste reference code
        r2 = self.client.post('/detection/code/compare', data={
            'original_file': (io.BytesIO(base_py.encode('utf-8')), 'student_work.py'),
            'reference_code': renamed_comment_fmt_py,
        }, content_type='multipart/form-data')
        self.assertEqual(r2.status_code, 200)
        d2 = r2.get_json()
        self.assertTrue(d2['success'])
        self.assertEqual(d2['original']['filename'], 'student_work.py')
        self.assertEqual(d2['original']['source'], 'file')
        self.assertEqual(d2['reference']['source'], 'paste')
        self.assertGreaterEqual(d2['similarity_score'], 75.0)

        # TEST 3: Paste original code + upload reference code file
        r3 = self.client.post('/detection/code/compare', data={
            'original_code': base_py,
            'reference_file': (io.BytesIO(renamed_comment_fmt_py.encode('utf-8')), 'copyright_ref.py'),
        }, content_type='multipart/form-data')
        self.assertEqual(r3.status_code, 200)
        d3 = r3.get_json()
        self.assertTrue(d3['success'])
        self.assertEqual(d3['original']['source'], 'paste')
        self.assertEqual(d3['reference']['filename'], 'copyright_ref.py')
        self.assertEqual(d3['reference']['source'], 'file')
        self.assertGreaterEqual(d3['similarity_score'], 75.0)

        # TEST 4: Upload both code files
        r4 = self.client.post('/detection/code/compare', data={
            'original_file': (io.BytesIO(base_py.encode('utf-8')), 'orig.py'),
            'reference_file': (io.BytesIO(base_py.encode('utf-8')), 'ref_copy.py'),
        }, content_type='multipart/form-data')
        self.assertEqual(r4.status_code, 200)
        d4 = r4.get_json()
        self.assertTrue(d4['success'])
        self.assertEqual(d4['original']['filename'], 'orig.py')
        self.assertEqual(d4['reference']['filename'], 'ref_copy.py')
        self.assertEqual(d4['similarity_score'], 100.0)

        # TEST 5: Empty/missing input validation
        r5a = self.client.post('/detection/code/compare', data={
            'original_code': base_py,
            'reference_code': '   ',
        })
        self.assertEqual(r5a.status_code, 400)
        self.assertFalse(r5a.get_json()['success'])
        self.assertIn('Copyright / Reference Code', r5a.get_json()['error'])

        r5b = self.client.post('/detection/code/compare', data={
            'original_code': '',
            'reference_code': base_py,
        })
        self.assertEqual(r5b.status_code, 400)
        self.assertFalse(r5b.get_json()['success'])
        self.assertIn('Original Source Code', r5b.get_json()['error'])

        r5c = self.client.post('/detection/code/compare', data={})
        self.assertEqual(r5c.status_code, 400)
        self.assertFalse(r5c.get_json()['success'])

        r5d = self.client.post('/detection/code/compare', data={
            'original_file': (io.BytesIO(b'   \n'), 'empty.py'),
            'reference_code': base_py,
        }, content_type='multipart/form-data')
        self.assertEqual(r5d.status_code, 400)
        self.assertIn('empty', r5d.get_json()['error'])

        r5e = self.client.post('/detection/code/compare', data={
            'original_file': (io.BytesIO(b'MZ\x90\x00\x03\x00binary'), 'bad.py'),
            'reference_code': base_py,
        }, content_type='multipart/form-data')
        self.assertEqual(r5e.status_code, 400)
        self.assertIn('binary', r5e.get_json()['error'])

        # TEST 6: Two completely different code samples -> No Significant Match
        r6 = self.client.post('/detection/code/compare', data={
            'original_code': base_py,
            'reference_code': different_py,
        })
        self.assertEqual(r6.status_code, 200)
        d6 = r6.get_json()
        self.assertTrue(d6['success'])
        self.assertEqual(d6['detection_status'], 'No Significant Match')
        self.assertLess(d6['similarity_score'], 25.0)
        self.assertGreater(d6['originality_score'], 75.0)
        self.assertTrue(len(d6['side_by_side']['target_lines']) > 0)
        self.assertTrue(len(d6['side_by_side']['reference_lines']) > 0)

        # Multi-language matrix: JS, TS, Java, C, C++, Go, HTML, CSS, JSON, TXT
        lang_samples = [
            ('app.js', 'JavaScript', "function sumArray(nums) {\n  let total = 0;\n  for (const n of nums) {\n    total += n;\n  }\n  return total;\n}\n"),
            ('app.ts', 'TypeScript', "function sumArray(nums: number[]): number {\n  let total: number = 0;\n  for (const n of nums) {\n    total += n;\n  }\n  return total;\n}\n"),
            ('Calc.java', 'Java', "public class Calc {\n    public static int addAll(int[] arr) {\n        int total = 0;\n        for (int v : arr) {\n            total += v;\n        }\n        return total;\n    }\n}\n"),
            ('main.c', 'C', "#include <stdio.h>\nint add_all(int arr[], int n) {\n    int sum = 0;\n    for (int i = 0; i < n; i++) {\n        sum += arr[i];\n    }\n    return sum;\n}\n"),
            ('main.cpp', 'C++', "#include <vector>\nint addAll(const std::vector<int>& v) {\n    int sum = 0;\n    for (int x : v) {\n        sum += x;\n    }\n    return sum;\n}\n"),
            ('main.go', 'Go', "package main\nfunc sumAll(nums []int) int {\n    total := 0\n    for _, n := range nums {\n        total += n\n    }\n    return total\n}\n"),
            ('page.html', 'HTML', "<!DOCTYPE html>\n<html>\n<body>\n  <div class=\"card\">\n    <h1>VARSA Shield</h1>\n    <p>Report content here.</p>\n  </div>\n</body>\n</html>\n"),
            ('style.css', 'CSS', ".card {\n  background: #0f172a;\n  color: #f8fafc;\n  padding: 16px;\n  border-radius: 8px;\n}\n"),
            ('config.json', 'JSON', '{\n  "app": "VARSA Shield",\n  "version": "2.4",\n  "enabled": true,\n  "threshold": 0.3\n}\n'),
            ('notes.txt', 'Python', base_py),
        ]
        for fname, expected_lang, content in lang_samples:
            rm = self.client.post('/detection/code/compare', data={
                'original_file': (io.BytesIO(content.encode('utf-8')), fname),
                'reference_file': (io.BytesIO(content.encode('utf-8')), f'ref_{fname}'),
            }, content_type='multipart/form-data')
            self.assertEqual(rm.status_code, 200, f"Failed for {fname}")
            dm = rm.get_json()
            self.assertTrue(dm['success'], f"Unsuccessful for {fname}")
            self.assertEqual(dm['similarity_score'], 100.0, f"Score mismatch for {fname}")
            self.assertEqual(dm['original']['language'], expected_lang, f"Lang mismatch for {fname}")


if __name__ == '__main__':
    unittest.main()
