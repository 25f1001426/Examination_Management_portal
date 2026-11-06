import pytest
from app import create_app
from app.extensions import db
from app.models import User, ExaminerProfile
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(role, email, password='Pass@1234', approved=True):
    u = User(name=email.split('@')[0], email=email, role=role)
    u.set_password(password)
    if role == 'examiner':
        u.examiner_profile = ExaminerProfile(is_approved=approved)
    db.session.add(u)
    db.session.commit()
    return u


def login(client, email, password='Pass@1234'):
    return client.post('/login', data={'email': email, 'password': password},
                       follow_redirects=False)