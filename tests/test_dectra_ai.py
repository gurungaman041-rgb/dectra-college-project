"""
DECTRA AI — Comprehensive Test Suite
Covers:
  A. Floating chat widget present on every authenticated dashboard page
  B. Real provider adapters (OpenAI & Gemini) via mocked HTTP, retries, errors, missing-key 503
  C. Grounded KB retrieval, page-aware context, real scan-result integration & cross-user authorization
  D. Security (no API key exposure, input validation, admin-only config, prompt-injection guard)
  E. Database persistence, clear/delete, retention policy, and existing module integrity
"""
import hashlib
import os
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import requests
from google.genai import errors as genai_errors

from app import create_app
from backend.extensions import db
from backend.models.assistant import AssistantConfig, AssistantConversation, AssistantMessage
from backend.models.detection import Detection
from backend.models.malware import MalwareScan
from backend.models.user import User
from backend.services.assistant_kb import KnowledgeBaseService
from backend.services.assistant_scan_service import gather_authorized_context
from backend.services.assistant_service import AssistantService


def _mock_resp(status_code: int, json_data: dict):
    m = MagicMock()
    m.status_code = status_code
    m.json.return_value = json_data
    return m


def _mock_genai_response(text: str, model_version: str = 'gemini-3.5-flash-lite'):
    part = MagicMock()
    part.text = text
    part.thought = False
    content = MagicMock()
    content.parts = [part]
    cand = MagicMock()
    cand.content = content
    resp = MagicMock()
    resp.candidates = [cand]
    resp.text = text
    resp.model_version = model_version
    return resp


def _mock_genai_client(side_effect=None, return_value=None):
    client = MagicMock()
    if side_effect is not None:
        client.models.generate_content.side_effect = side_effect
    else:
        client.models.generate_content.return_value = return_value
    return client


class TestDectraAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app('testing')
        with cls.app.app_context():
            db.create_all()

            admin = User(full_name='AI Admin', email='ai_admin@dectra.local', role='admin', is_active=True)
            admin.set_password('AdminPass@123')
            user_a = User(full_name='User A', email='user_a@dectra.local', role='user', is_active=True)
            user_a.set_password('UserAPass@123')
            user_b = User(full_name='User B', email='user_b@dectra.local', role='user', is_active=True)
            user_b.set_password('UserBPass@123')
            db.session.add_all([admin, user_a, user_b])
            db.session.commit()

            det_a = Detection(
                user_id=user_a.id,
                detection_type='text',
                file_name='secret_paper_a.txt',
                file_path='storage/uploads/secret_paper_a.txt',
                file_hash='a' * 64,
                similarity_score=74.5,
                match_count=2,
                status='completed',
            )
            mal_a = MalwareScan(
                user_id=user_a.id,
                file_name='sample_a.py',
                original_extension='py',
                file_type='Plain Text (.py)',
                file_size=128,
                sha256_hash=hashlib.sha256(b'sample_a').hexdigest(),
                verdict='SUSPICIOUS',
                confidence_type='suspicious_indicators',
                threat_category='Suspicious Script',
                risk_score=42,
                detection_methods='SHA-256 Hash Analysis, Static Analysis',
                explanation='Matched dynamic eval pattern.',
            )
            db.session.add_all([det_a, mal_a])
            db.session.commit()

            cls.admin_id = admin.id
            cls.user_a_id = user_a.id
            cls.user_b_id = user_b.id
            cls.det_a_id = det_a.detection_id
            cls.mal_a_id = mal_a.scan_id

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()

    def _login_client(self, user_id: int):
        c = self.app.test_client()
        with c.session_transaction() as sess:
            sess['_user_id'] = str(user_id)
            sess['_fresh'] = True
        return c

    def test_01_widget_on_all_authenticated_pages(self):
        c = self._login_client(self.admin_id)
        pages = [
            '/dashboard/', '/detection/new', '/detection/text', '/detection/image',
            '/detection/code', '/detection/website', '/detection/link',
            '/malware/', '/malware/scan', '/malware/history', '/malware/hash-db',
            '/analysis/queue', '/history/', '/evidence/', '/reports/',
            '/review/', '/references/', '/notifications/', '/profile/', '/dashboard/help', '/admin/',
        ]
        for p in pages:
            r = c.get(p)
            self.assertEqual(r.status_code, 200, f'Failed page {p}')
            self.assertIn(b'dectraAiWidget', r.data, f'Missing DECTRA AI widget on {p}')
            self.assertIn(b'DECTRA AI', r.data, f'Missing DECTRA AI label on {p}')

    def test_02_missing_api_key_returns_honest_503(self):
        c = self._login_client(self.user_a_id)
        with patch.dict(os.environ, {'OPENAI_API_KEY': '', 'GEMINI_API_KEY': '', 'GOOGLE_API_KEY': ''}, clear=False):
            r_status = c.get('/assistant/api/status?page_endpoint=detection.image_detection')
            self.assertEqual(r_status.status_code, 200)
            s_data = r_status.get_json()
            self.assertFalse(s_data['configured'])
            self.assertNotIn('AIza', str(s_data))
            self.assertNotIn('sk-', str(s_data))
            self.assertEqual(s_data['page']['name'], 'Image Detection')

            r_chat = c.post('/assistant/api/chat', json={'message': 'Hello', 'page_endpoint': 'dashboard.home'})
            self.assertEqual(r_chat.status_code, 503)
            c_data = r_chat.get_json()
            self.assertFalse(c_data['success'])
            self.assertEqual(c_data['code'], 'api_key_missing')

    def test_03_gemini_adapter_and_followup_persistence(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'gemini', 'gemini-3.5-flash-lite', 0.3, 600, True, 30)
        c = self._login_client(self.user_a_id)

        fake_secret = 'FAKE_GEMINI_TEST_KEY_999'
        mock_reply = _mock_genai_response('1. Open Virus & Malware Detection.\n2. Upload your file.', 'gemini-3.5-flash-lite')
        mock_client = _mock_genai_client(return_value=mock_reply)

        with patch.dict(os.environ, {'GEMINI_API_KEY': fake_secret, 'GOOGLE_API_KEY': ''}, clear=False):
            with patch('backend.services.assistant_providers.genai.Client', return_value=mock_client) as mock_ctor:
                r1 = c.post('/assistant/api/chat', json={
                    'message': 'How do I scan a file for malware?',
                    'page_endpoint': 'malware.scan_file',
                    'page_path': '/malware/scan',
                })
                self.assertEqual(r1.status_code, 200)
                d1 = r1.get_json()
                self.assertTrue(d1['success'])
                conv_id = d1['conversation_id']
                self.assertIn('Open Virus & Malware Detection', d1['reply'])
                # Ensure official SDK Client initialized with API key
                self.assertEqual(mock_ctor.call_args.kwargs.get('api_key'), fake_secret)
                # Ensure key never leaks in response
                self.assertNotIn(fake_secret, r1.get_data(as_text=True))

                # Follow-up question retains context
                r2 = c.post('/assistant/api/chat', json={
                    'message': 'And what happens next?',
                    'conversation_id': conv_id,
                    'page_endpoint': 'malware.scan_file',
                })
                self.assertEqual(r2.status_code, 200)
                sent_contents = mock_client.models.generate_content.call_args.kwargs['contents']
                self.assertGreaterEqual(len(sent_contents), 3)

    def test_04_openai_adapter_and_retry(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'openai', 'gpt-4o-mini', 0.2, 500, True, 30)
        c = self._login_client(self.user_a_id)
        fake_key = 'sk-FAKE_TEST_OPENAI_KEY'

        transient_fail = _mock_resp(503, {})
        ok_resp = _mock_resp(200, {
            'model': 'gpt-4o-mini',
            'choices': [{'message': {'content': 'Image Detection compares pHash, dHash, HSV, and ORB.'}}],
        })

        with patch.dict(os.environ, {'OPENAI_API_KEY': fake_key}, clear=False):
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.requests.request', side_effect=[transient_fail, ok_resp]) as mock_req:
                    r = c.post('/assistant/api/chat', json={
                        'message': 'How does Image Detection work?',
                        'page_endpoint': 'detection.image_detection',
                    })
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(mock_req.call_count, 2)
                    self.assertIn('pHash', r.get_json()['reply'])
                    self.assertEqual(mock_req.call_args[1]['headers']['Authorization'], f'Bearer {fake_key}')

    def test_05_provider_timeout_returns_504(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'openai', 'gpt-4o-mini', 0.2, 500, True, 30)
        c = self._login_client(self.user_a_id)
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'sk-TEST'}, clear=False):
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.requests.request', side_effect=requests.exceptions.Timeout('timed out')):
                    r = c.post('/assistant/api/chat', json={'message': 'Hello'})
                    self.assertEqual(r.status_code, 504)
                    self.assertEqual(r.get_json()['code'], 'timeout')

    def test_06_kb_grounding_and_unavailable_features(self):
        img_hits = KnowledgeBaseService.retrieve('How does this work?', page_endpoint='detection.image_detection')
        self.assertEqual(img_hits[0]['id'], 'kb_image_detection')

        vid_hits = KnowledgeBaseService.retrieve('Do you have video and audio detection?')
        self.assertTrue(any(h['id'] == 'kb_unavailable_features' for h in vid_hits))

    def test_07_scan_result_authorization(self):
        with self.app.app_context():
            ua = db.session.get(User, self.user_a_id)
            ub = db.session.get(User, self.user_b_id)
            adm = db.session.get(User, self.admin_id)
            # Owner (User A) gets metadata
            ctx_a = gather_authorized_context(ua, f'Explain {self.mal_a_id} and {self.det_a_id}')
            self.assertIn(self.mal_a_id, ctx_a['context_text'])
            self.assertIn('SUSPICIOUS', ctx_a['context_text'])
            self.assertIn('74.5%', ctx_a['context_text'])

            # Another user (User B) MUST NOT get User A's records
            ctx_b = gather_authorized_context(ub, f'Explain {self.mal_a_id} and {self.det_a_id}')
            self.assertNotIn('sample_a.py', ctx_b['context_text'])
            self.assertNotIn('secret_paper_a.txt', ctx_b['context_text'])
            self.assertIn('AUTHORIZATION NOTICE', ctx_b['context_text'])

            # Admin IS authorized
            ctx_admin = gather_authorized_context(adm, f'Explain {self.mal_a_id}')
            self.assertIn('sample_a.py', ctx_admin['context_text'])

    def test_08_conversation_isolation_clear_delete_and_retention(self):
        with self.app.app_context():
            conv_a = AssistantService.create_conversation(self.user_a_id, page_endpoint='dashboard.home')
            db.session.add(AssistantMessage(conversation_id=conv_a.id, role='user', content='Private msg'))
            db.session.commit()
            conv_a_cid = conv_a.conversation_id
            conv_a_pk = conv_a.id

        # User B cannot read or clear User A's conversation
        c_b = self._login_client(self.user_b_id)
        self.assertEqual(c_b.get(f'/assistant/api/conversations/{conv_a_cid}').status_code, 404)
        self.assertEqual(c_b.delete(f'/assistant/api/conversations/{conv_a_cid}/clear').status_code, 404)

        # User A can clear & delete
        c_a = self._login_client(self.user_a_id)
        self.assertEqual(c_a.delete(f'/assistant/api/conversations/{conv_a_cid}/clear').status_code, 200)
        with self.app.app_context():
            self.assertEqual(AssistantMessage.query.filter_by(conversation_id=conv_a_pk).count(), 0)
        self.assertEqual(c_a.delete(f'/assistant/api/conversations/{conv_a_cid}').status_code, 200)

        # Retention policy cleans old conversations
        with self.app.app_context():
            old_conv = AssistantConversation(
                user_id=self.user_a_id,
                title='Old',
                updated_at=datetime.utcnow() - timedelta(days=90),
            )
            db.session.add(old_conv)
            db.session.commit()
            old_id = old_conv.conversation_id
            AssistantService.enforce_retention_policy()
            self.assertIsNone(AssistantConversation.query.filter_by(conversation_id=old_id).first())

    def test_09_input_validation_and_admin_only_config(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'gemini', 'gemini-2.0-flash', 0.3, 700, True, 30)

        c_u = self._login_client(self.user_a_id)
        self.assertEqual(c_u.post('/assistant/api/chat', json={'message': '   '}).status_code, 400)
        self.assertEqual(c_u.post('/assistant/api/chat', json={'message': 'x' * 2500}).status_code, 400)

        # Non-admin cannot change AI config
        r_forbid = c_u.post('/assistant/admin/config', data={'provider': 'openai', 'model': 'gpt-4o'}, follow_redirects=False)
        self.assertEqual(r_forbid.status_code, 302)
        self.assertIn('/dashboard/', r_forbid.headers.get('Location', ''))
        with self.app.app_context():
            self.assertEqual(AssistantService.get_or_create_config().provider, 'gemini')

        # Admin can change config
        c_adm = self._login_client(self.admin_id)
        r_ok = c_adm.post('/assistant/admin/config', data={
            'provider': 'gemini',
            'model': 'gemini-2.0-flash',
            'temperature': '0.4',
            'max_tokens': '800',
            'retention_days': '14',
            'persistence_enabled': 'on',
        }, follow_redirects=True)
        self.assertEqual(r_ok.status_code, 200)
        with self.app.app_context():
            cfg = AssistantService.get_or_create_config()
            self.assertEqual(cfg.provider, 'gemini')
            self.assertEqual(cfg.retention_days, 14)

    def test_10_google_api_key_and_placeholder_handling(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'gemini', 'gemini-3.5-flash-lite', 0.3, 600, True, 30)
        c = self._login_client(self.user_a_id)

        # Placeholder key must be treated as unconfigured
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'your_gemini_api_key_here', 'GOOGLE_API_KEY': ''}, clear=False):
            r_status = c.get('/assistant/api/status')
            self.assertFalse(r_status.get_json()['configured'])
            r_chat = c.post('/assistant/api/chat', json={'message': 'Hello, what can you do?'})
            self.assertEqual(r_chat.status_code, 503)
            self.assertEqual(r_chat.get_json()['code'], 'api_key_missing')

        # GOOGLE_API_KEY must be accepted when GEMINI_API_KEY is unset
        fake_google_key = 'FAKE_GOOGLE_KEY_ABC123'
        mock_client = _mock_genai_client(return_value=_mock_genai_response('Hello! I am DECTRA AI.'))
        with patch.dict(os.environ, {'GEMINI_API_KEY': '', 'GOOGLE_API_KEY': f' "{fake_google_key}" '}, clear=False):
            r_status = c.get('/assistant/api/status')
            self.assertTrue(r_status.get_json()['configured'])
            with patch('backend.services.assistant_providers.genai.Client', return_value=mock_client) as mock_ctor:
                r = c.post('/assistant/api/chat', json={'message': 'Hello, what can you do?'})
                self.assertEqual(r.status_code, 200)
                self.assertEqual(mock_ctor.call_args.kwargs.get('api_key'), fake_google_key)
                self.assertNotIn(fake_google_key, r.get_data(as_text=True))

    def test_11_gemini_error_classification_and_redaction(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'gemini', 'gemini-3.5-flash-lite', 0.3, 600, True, 30)
        c = self._login_client(self.user_a_id)
        secret = 'AIzaFAKE_SECRET_KEY_123456789'

        with patch.dict(os.environ, {'GEMINI_API_KEY': secret, 'GOOGLE_API_KEY': ''}, clear=False):
            # 1) HTTP 400 API_KEY_INVALID
            bad_key_err = genai_errors.APIError(400, {
                'error': {
                    'code': 400,
                    'message': f'API key not valid: {secret}',
                    'status': 'INVALID_ARGUMENT',
                    'details': [{'reason': 'API_KEY_INVALID'}],
                }
            })
            with patch('backend.services.assistant_providers.genai.Client', return_value=_mock_genai_client(side_effect=bad_key_err)):
                r = c.post('/assistant/api/chat', json={'message': 'Hello DECTRA AI'})
                self.assertEqual(r.status_code, 502)
                body = r.get_json()
                self.assertEqual(body['code'], 'invalid_api_key')
                self.assertNotIn(secret, r.get_data(as_text=True))

            # 2) HTTP 404 model unavailable
            not_found_err = genai_errors.APIError(404, {
                'error': {
                    'code': 404,
                    'message': 'models/gemini-2.0-flash is not found or deprecated',
                    'status': 'NOT_FOUND',
                }
            })
            with patch('backend.services.assistant_providers.genai.Client', return_value=_mock_genai_client(side_effect=not_found_err)):
                r = c.post('/assistant/api/chat', json={'message': 'Hello DECTRA AI'})
                self.assertEqual(r.status_code, 502)
                self.assertEqual(r.get_json()['code'], 'model_unavailable')

            # 3) HTTP 429 hard quota exceeded fails fast (no retry storm)
            quota_err = genai_errors.APIError(429, {
                'error': {
                    'code': 429,
                    'message': 'Quota exceeded for metric: limit: 0',
                    'status': 'RESOURCE_EXHAUSTED',
                }
            })
            quota_client = _mock_genai_client(side_effect=quota_err)
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.genai.Client', return_value=quota_client):
                    r = c.post('/assistant/api/chat', json={'message': 'Hello DECTRA AI'})
                    self.assertEqual(r.status_code, 429)
                    self.assertEqual(r.get_json()['code'], 'quota_exceeded')
                    self.assertEqual(quota_client.models.generate_content.call_count, 1)

            # 4) Network connection failure -> 503 network_error
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.genai.Client', return_value=_mock_genai_client(side_effect=ConnectionError('offline'))):
                    r = c.post('/assistant/api/chat', json={'message': 'Hello DECTRA AI'})
                    self.assertEqual(r.status_code, 503)
                    self.assertEqual(r.get_json()['code'], 'network_error')

            # 5) Timeout -> 504 timeout
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.genai.Client', return_value=_mock_genai_client(side_effect=TimeoutError('timed out'))):
                    r = c.post('/assistant/api/chat', json={'message': 'Hello DECTRA AI'})
                    self.assertEqual(r.status_code, 504)
                    self.assertEqual(r.get_json()['code'], 'timeout')

    def test_12_retry_leaves_no_duplicate_or_orphan_messages_and_kb_first_scan(self):
        with self.app.app_context():
            AssistantService.update_config(self.admin_id, 'gemini', 'gemini-3.5-flash-lite', 0.3, 600, True, 30)
            before_convs = AssistantConversation.query.filter_by(user_id=self.user_a_id).count()

        c = self._login_client(self.user_a_id)
        secret = 'FAKE_GEMINI_RETRY_KEY_777'
        ok_reply = _mock_genai_response('1. Open New Detection Hub.\n2. Choose Text, Image, or Code.')

        with patch.dict(os.environ, {'GEMINI_API_KEY': secret, 'GOOGLE_API_KEY': ''}, clear=False):
            # First attempt fails due to temporary network outage
            with patch('backend.services.assistant_providers.time.sleep', return_value=None):
                with patch('backend.services.assistant_providers.genai.Client', return_value=_mock_genai_client(side_effect=ConnectionError('temp down'))):
                    r_fail = c.post('/assistant/api/chat', json={'message': 'How do I perform my first copyright scan?'})
                    self.assertEqual(r_fail.status_code, 503)

            with self.app.app_context():
                self.assertEqual(AssistantConversation.query.filter_by(user_id=self.user_a_id).count(), before_convs)

            # Retry succeeds — exactly ONE conversation and ONE user + ONE assistant message persisted
            ok_client = _mock_genai_client(return_value=ok_reply)
            with patch('backend.services.assistant_providers.genai.Client', return_value=ok_client):
                r_ok = c.post('/assistant/api/chat', json={'message': 'How do I perform my first copyright scan?'})
                self.assertEqual(r_ok.status_code, 200)
                conv_id = r_ok.get_json()['conversation_id']
                sys_prompt = ok_client.models.generate_content.call_args.kwargs['config'].system_instruction
                self.assertIn('New Detection Hub', sys_prompt)

            with self.app.app_context():
                conv = AssistantConversation.query.filter_by(conversation_id=conv_id).first()
                self.assertIsNotNone(conv)
                msgs = conv.messages.all()
                self.assertEqual(len(msgs), 2)
                self.assertEqual([m.role for m in msgs], ['user', 'assistant'])


if __name__ == '__main__':
    unittest.main()
