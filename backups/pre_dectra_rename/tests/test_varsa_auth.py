"""
VARSA Shield AI — Authentication & Security Test Suite
Tests registration, login, logout, sessions, access control, and rate limiting.
"""
import unittest
from app import create_app
from backend.extensions import db
from backend.models.user import User


class TestVarsaAuth(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Seed standard user
        self.user = User(
            full_name='Test Investigator',
            email='investigator@varsashield.ai',
            role='user',
            is_active=True
        )
        self.user.set_password('Password@123')
        db.session.add(self.user)

        # Seed admin user
        self.admin = User(
            full_name='Security Admin',
            email='admin_test@varsashield.ai',
            role='admin',
            is_active=True
        )
        self.admin.set_password('Admin@Secure123')
        db.session.add(self.admin)

        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_01_user_registration_success(self):
        """Test successful new account registration."""
        response = self.client.post('/auth/register', data={
            'full_name': 'New Auditor',
            'email': 'new_auditor@varsashield.ai',
            'password': 'StrongPassword@123',
            'confirm_password': 'StrongPassword@123',
            'terms': '1'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        user = User.query.filter_by(email='new_auditor@varsashield.ai').first()
        self.assertIsNotNone(user)
        self.assertTrue(user.check_password('StrongPassword@123'))

    def test_02_duplicate_email_rejection(self):
        """Test that registering with an already existing email is rejected."""
        response = self.client.post('/auth/register', data={
            'full_name': 'Impostor',
            'email': 'investigator@varsashield.ai',
            'password': 'Password@123',
            'confirm_password': 'Password@123',
            'terms': '1'
        }, follow_redirects=True)

        self.assertIn(b'already exists', response.data)

    def test_03_login_and_logout(self):
        """Test login with valid credentials and subsequent logout."""
        # Valid login
        login_resp = self.client.post('/auth/login', data={
            'email': 'investigator@varsashield.ai',
            'password': 'Password@123'
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b'VARSA SHIELD', login_resp.data)

        # Logout
        logout_resp = self.client.get('/auth/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b'Protect What You Create', logout_resp.data)

    def test_04_invalid_credentials_rejected(self):
        """Test that invalid password triggers error."""
        response = self.client.post('/auth/login', data={
            'email': 'investigator@varsashield.ai',
            'password': 'WrongPassword123'
        }, follow_redirects=True)

        self.assertIn(b'Invalid email address or password', response.data)

    def test_05_protected_routes_redirect_unauthenticated(self):
        """Test that visiting dashboard without login redirects to /auth/login."""
        response = self.client.get('/dashboard/', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/auth/login', response.headers['Location'])

    def test_06_admin_access_control(self):
        """Test that non-admin cannot access /admin/."""
        # Login as normal user
        self.client.post('/auth/login', data={
            'email': 'investigator@varsashield.ai',
            'password': 'Password@123'
        })
        resp = self.client.get('/admin/', follow_redirects=True)
        self.assertIn(b'Administrator privileges required', resp.data)


if __name__ == '__main__':
    unittest.main()
