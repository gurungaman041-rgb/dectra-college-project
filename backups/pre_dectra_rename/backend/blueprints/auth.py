"""
VARSA Shield AI — Authentication Blueprint
Secure login, registration, logout, session management, and rate limiting.
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db, limiter
from backend.models.user import User
from backend.models.audit import AuditLog
from backend.services.notification_service import NotificationService

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("20 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.home'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        if not email or not password:
            flash('Please enter both email and password.', 'danger')
            return render_template('auth/login.html')

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('This account has been deactivated. Please contact support.', 'danger')
                return render_template('auth/login.html')

            user.last_login = datetime.utcnow()
            user.login_count = (user.login_count or 0) + 1
            db.session.commit()

            login_user(user, remember=remember)

            # Audit log
            log = AuditLog(
                user_id=user.id,
                action='USER_LOGIN',
                resource_type='user',
                resource_id=str(user.id),
                details=f"Successful authentication for {email}",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()

            next_page = request.args.get('next')
            flash(f'Welcome back, {user.full_name}!', 'success')
            return redirect(next_page or url_for('dashboard.home'))
        else:
            flash('Invalid email address or password. Please try again.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.home'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        terms = request.form.get('terms')

        if not full_name or not email or not password:
            flash('All required fields must be completed.', 'danger')
            return render_template('auth/register.html')

        if not terms:
            flash('You must agree to the Terms and Conditions to create an account.', 'warning')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match. Please re-enter.', 'danger')
            return render_template('auth/register.html')

        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'danger')
            return render_template('auth/register.html')

        if User.query.filter_by(email=email).first():
            flash('An account with this email address already exists. Please log in.', 'warning')
            return render_template('auth/register.html')

        new_user = User(
            full_name=full_name,
            email=email,
            role='user',
            is_active=True
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Audit log & Welcome Notification
        reg_log = AuditLog(
            user_id=new_user.id,
            action='USER_REGISTER',
            resource_type='user',
            resource_id=str(new_user.id),
            details=f"Account created for {email}",
            ip_address=request.remote_addr
        )
        db.session.add(reg_log)
        db.session.commit()
        NotificationService.create_notification(
            user_id=new_user.id,
            notification_type='security',
            title='Account Created Successfully',
            message='Welcome to VARSA Shield AI. Your cryptographic evidence vault is initialized and ready.',
            link='/dashboard'
        )

        flash('Your account has been created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    log = AuditLog(
        user_id=current_user.id,
        action='USER_LOGOUT',
        resource_type='user',
        resource_id=str(current_user.id),
        details="User logged out",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    logout_user()
    flash('You have been logged out securely.', 'info')
    return redirect(url_for('landing.index'))
