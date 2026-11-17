import pytest
from app import create_app
from app.extensions import db
from app.models import User, ExaminerProfile
from config import TestConfig
import itertools
from datetime import datetime, timedelta
from app.models import Course, Examination, ExaminationRubric, ExaminationSlot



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

_n = itertools.count(1)


def make_exam(status='booking_open', examiners=(), with_rubrics=True, total_marks=100):
    n, now = next(_n), datetime.utcnow()
    exam = Examination(
        name=f'Exam {n}', course=Course(name=f'Course {n}', code=f'C{n}'),
        exam_date=now + timedelta(days=10), duration_minutes=60, total_marks=total_marks,
        status=status,
        slot_creation_start=now - timedelta(days=2), slot_creation_end=now + timedelta(days=1),
        booking_start=now - timedelta(days=1), booking_end=now + timedelta(days=5),
        slot_creation_open=(status == 'slot_creation'), booking_open=(status == 'booking_open'))
    if with_rubrics:
        exam.rubrics = [ExaminationRubric(criterion='Content', max_marks=60),
                        ExaminationRubric(criterion='Delivery', max_marks=40)]
    exam.examiners = list(examiners)
    db.session.add(exam)
    db.session.commit()
    return exam


def make_slot(exam, examiner, capacity=2, hours=48):
    start = datetime.utcnow() + timedelta(hours=hours)
    slot = ExaminationSlot(examination=exam, examiner=examiner, capacity=capacity,
                           start_time=start, end_time=start + timedelta(hours=1))
    db.session.add(slot)
    db.session.commit()
    return slot