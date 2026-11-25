from datetime import datetime, timedelta
from app.utils.timeutils import utcnow
import pytest
from app.extensions import db
from app.models import Booking
from app.services.exam_status import change_status, auto_close_expired, validate_timelines
from app.services.errors import ServiceError
from .conftest import make_user, make_exam, make_slot


def test_full_lifecycle_syncs_flags(app):
    ex = make_user('examiner', 'ex@x.com')
    exam = make_exam(status='draft', examiners=[ex])
    change_status(exam, 'slot_creation')
    assert exam.slot_creation_open and not exam.booking_open
    make_slot(exam, ex)
    change_status(exam, 'booking_open')
    assert exam.booking_open and not exam.slot_creation_open
    change_status(exam, 'closed')
    assert not exam.booking_open
    change_status(exam, 'completed')
    assert exam.status == 'completed'


def test_invalid_transition(app):
    exam = make_exam(status='draft')
    with pytest.raises(ServiceError, match='Cannot move'):
        change_status(exam, 'closed')


def test_needs_rubrics(app):
    ex = make_user('examiner', 'ex@x.com')
    exam = make_exam(status='draft', examiners=[ex], with_rubrics=False)
    with pytest.raises(ServiceError, match='rubrics'):
        change_status(exam, 'slot_creation')


def test_rubric_total_must_match(app):
    ex = make_user('examiner', 'ex@x.com')
    exam = make_exam(status='draft', examiners=[ex], total_marks=90)
    with pytest.raises(ServiceError, match='add up'):
        change_status(exam, 'slot_creation')


def test_needs_examiner(app):
    exam = make_exam(status='draft')
    with pytest.raises(ServiceError, match='examiner'):
        change_status(exam, 'slot_creation')


def test_booking_needs_a_slot(app):
    exam = make_exam(status='slot_creation')
    with pytest.raises(ServiceError, match='at least one slot'):
        change_status(exam, 'booking_open')


def test_complete_blocked_by_pending_evaluations(app):
    ex, stu = make_user('examiner', 'ex@x.com'), make_user('student', 's@x.com')
    exam = make_exam(status='closed', examiners=[ex])
    slot = make_slot(exam, ex)
    db.session.add(Booking(student_id=stu.id, slot_id=slot.id, examination_id=exam.id))
    db.session.commit()
    with pytest.raises(ServiceError, match='pending'):
        change_status(exam, 'completed')
    change_status(exam, 'completed', force_complete=True)


def test_auto_close_expired(app):
    exam = make_exam(status='booking_open')
    exam.booking_end = utcnow() - timedelta(hours=1)
    db.session.commit()
    assert auto_close_expired() == 1
    assert exam.status == 'closed' and not exam.booking_open


def test_validate_timelines():
    now = datetime.utcnow()
    with pytest.raises(ServiceError):
        validate_timelines(booking_start=now, booking_end=now - timedelta(days=1))
    with pytest.raises(ServiceError):
        validate_timelines(slot_creation_end=now + timedelta(days=2), booking_start=now)