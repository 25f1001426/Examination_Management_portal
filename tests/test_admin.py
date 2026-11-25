from datetime import timedelta
from app.extensions import db
from app.models import Course
from app.utils.timeutils import utcnow
from .conftest import make_user, login, make_exam


def _admin(client):
    make_user('admin', 'admin@x.com')
    login(client, 'admin@x.com')


def test_dashboard_counts(client):
    _admin(client)
    r = client.get('/admin/dashboard')
    assert r.status_code == 200


def test_non_admin_blocked(client):
    make_user('student', 's@x.com')
    login(client, 's@x.com')
    assert client.get('/admin/courses').status_code == 403


def test_course_create_edit_delete(client):
    _admin(client)
    r = client.post('/admin/courses/new', data={'name': 'Physics', 'code': 'phy101'})
    assert r.status_code == 302
    c = Course.query.filter_by(code='PHY101').first()
    assert c is not None
    client.post(f'/admin/courses/{c.id}/edit', data={'name': 'Physics II', 'code': 'PHY101'})
    assert db.session.get(Course, c.id).name == 'Physics II'
    client.post(f'/admin/courses/{c.id}/delete')
    assert db.session.get(Course, c.id) is None


def test_duplicate_course_code_rejected(client):
    _admin(client)
    client.post('/admin/courses/new', data={'name': 'A', 'code': 'X1'})
    r = client.post('/admin/courses/new', data={'name': 'B', 'code': 'x1'})
    assert r.status_code == 200
    assert Course.query.filter_by(code='X1').count() == 1


def test_course_with_bookings_cannot_be_deleted(client):
    from app.models import Booking
    from .conftest import make_slot
    _admin(client)
    ex, stu = make_user('examiner', 'e@x.com'), make_user('student', 's@x.com')
    exam = make_exam(examiners=[ex])
    slot = make_slot(exam, ex)
    db.session.add(Booking(student_id=stu.id, slot_id=slot.id, examination_id=exam.id))
    db.session.commit()
    client.post(f'/admin/courses/{exam.course_id}/delete')
    assert db.session.get(Course, exam.course_id) is not None


def test_exam_create_validates_timelines(client):
    _admin(client)
    course = Course(name='C', code='C1')
    db.session.add(course)
    db.session.commit()
    now = utcnow()
    fmt = '%Y-%m-%dT%H:%M'
    data = {'name': 'Midterm', 'course_id': course.id,
            'exam_date': (now + timedelta(days=9)).strftime(fmt),
            'duration_minutes': 60, 'total_marks': 100,
            'booking_start': (now + timedelta(days=3)).strftime(fmt),
            'booking_end': (now + timedelta(days=2)).strftime(fmt)}   # ends before it starts
    r = client.post('/admin/examinations/new', data=data)
    assert r.status_code == 200          # stays on the form
    data['booking_end'] = (now + timedelta(days=4)).strftime(fmt)
    r = client.post('/admin/examinations/new', data=data)
    assert r.status_code == 302