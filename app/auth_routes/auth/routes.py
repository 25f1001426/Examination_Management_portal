from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user, login_required
from ...extensions import db
from ...models import User, ExaminerProfile
from .forms import LoginForm, RegisterStudentForm, RegisterExaminerForm

auth_bp = Blueprint('auth', __name__)


def dashboard(user):
    return url_for(f'{user.role}.dashboard')


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(dashboard(current_user))
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(dashboard(current_user))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()

        if not user or not user.check_password(form.password.data):
            flash('Invalid email or password.', 'danger')
        elif user.role == 'examiner' and not user.examiner_profile.is_approved:
            flash('Your account is awaiting admin approval.', 'warning')
        elif user.role == 'examiner' and not user.examiner_profile.is_active:
            flash('Your account has been deactivated. Contact the admin.', 'danger')
        else:
            login_user(user)
            return redirect(dashboard(user))
    return render_template('auth/login.html', form=form) # html page login ke liye bnnana hai


@auth_bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if current_user.is_authenticated:
        return redirect(dashboard(current_user))

    form = RegisterStudentForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(),email=form.email.data.lower().strip(),role='student')  
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register_student.html', form=form) # html page student ke liye bnnana hai


@auth_bp.route('/register/examiner', methods=['GET', 'POST'])
def register_examiner():
    if current_user.is_authenticated:
        return redirect(dashboard(current_user))

    form = RegisterExaminerForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(),email=form.email.data.lower().strip(),role='examiner')
        user.set_password(form.password.data)
        user.examiner_profile = ExaminerProfile(
            department=form.department.data.strip(),
            phone=(form.phone.data or '').strip(),
            is_approved=False)
        db.session.add(user)
        db.session.commit()
        flash('Registration submitted. You can log in once the admin approves you.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/register_examiner.html', form=form) # html page examiner ke liye bnnana hai


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))