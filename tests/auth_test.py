from app.extensions import db
from app.models import User
from .conf_test import make_user, login


def test_student_registration_and_login(client):
    r = client.post('/register/student', data={
        'name': 'rohan', 'email': 'rohan@gmail.com',
        'password': 'Pass@1234', 'confirm': 'Pass@1234'})
    assert r.status_code == 302
    assert User.query.filter_by(email='rohan@gmail.com').first().role == 'student'
    r = login(client, 'rohan@gmail.com')
    assert r.headers['Location'].endswith('/student/dashboard')


def test_duplicate_email_rejected(client):
    make_user('student', 'rohit@gmail.com')
    r = client.post('/register/student', data={
        'name': 'rohit', 'email': 'rohit@gmail.com',
        'password': 'Pass@1234', 'confirm': 'Pass@1234'})
    assert r.status_code == 200
    assert User.query.filter_by(email='rohit@gmail.com').count() == 1


def test_unapproved_examiner_cannot_login(client):
    make_user('examiner', 'ex@gmail.com', approved=False)
    r = login(client, 'ex@gmail.com')
    assert r.status_code == 200   


def test_approved_examiner_redirects_to_dashboard(client):
    make_user('examiner', 'ex@gmail.com', approved=True)
    r = login(client, 'ex@gmail.com')
    assert r.headers['Location'].endswith('/examiner/dashboard')


def test_admin_login_redirect(client):
    make_user('admin', 'admin@gmail.com')
    r = login(client, 'admin@gmail.com')
    assert r.headers['Location'].endswith('/admin/dashboard')


def test_student_blocked_from_admin_and_examiner(client):
    make_user('student', 's@gmail.com')
    login(client, 's@gmail.com')
    assert client.get('/admin/dashboard').status_code == 403
    assert client.get('/examiner/dashboard').status_code == 403


def test_anonymous_redirected_to_login(client):
    r = client.get('/admin/dashboard')
    assert r.status_code == 302 and '/login' in r.headers['Location']


def test_deactivated_examiner_loses_access_mid_session(client):
    u = make_user('examiner', 'ex@gmail.com')
    login(client, 'ex@gmail.com')
    u.examiner_profile.is_active = False
    db.session.commit()
    assert client.get('/examiner/dashboard').status_code == 403


def test_cannot_register_as_admin(client):
    client.post('/register/student', data={
        'name': 'aditya', 'email': 'aditya@gmail.com', 'role': 'admin',
        'password': 'Pass@1234', 'confirm': 'Pass@1234'})
    assert User.query.filter_by(email='aditya@gmail.com').first().role == 'student'