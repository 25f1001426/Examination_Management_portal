from datetime import datetime, timedelta
from types import SimpleNamespace
import pytest
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import Booking
from app.services import booking as bs
from app.services.errors import ServiceError, NotFound
from .conftest import make_user, make_exam, make_slot


@pytest.fixture
def s(app):
    ex = make_user('examiner', 'ex@x.com')
    exam = make_exam(examiners=[ex])
    return SimpleNamespace(
        ex=ex, exam=exam,
        s1=make_slot(exam, ex, capacity=1, hours=48),
        s2=make_slot(exam, ex, capacity=2, hours=72),
        a=make_user('student', 'a@x.com'), b=make_user('student', 'b@x.com'))


def test_book_success(s):
    assert bs.book_slot(s.a, s.s1.id).status == 'booked'


def test_slot_auto_closes_at_capacity(s):
    bs.book_slot(s.a, s.s1.id)
    assert s.s1.status == 'closed'
    with pytest.raises(ServiceError, match='full'):
        bs.book_slot(s.b, s.s1.id)


def test_duplicate_booking_same_exam_rejected(s):
    bs.book_slot(s.a, s.s2.id)
    with pytest.raises(ServiceError, match='already'):
        bs.book_slot(s.a, s.s1.id)


def test_booking_closed(s):
    s.exam.status = 'closed'
    db.session.commit()
    with pytest.raises(ServiceError, match='closed'):
        bs.book_slot(s.a, s.s1.id)


def test_booking_after_deadline(s):
    s.exam.booking_end = datetime.utcnow() - timedelta(hours=1)
    db.session.commit()
    with pytest.raises(ServiceError, match='deadline'):
        bs.book_slot(s.a, s.s1.id)


def test_booking_before_start(s):
    s.exam.booking_start = datetime.utcnow() + timedelta(hours=1)
    db.session.commit()
    with pytest.raises(ServiceError, match='not started'):
        bs.book_slot(s.a, s.s1.id)


def test_cancel_reopens_slot_and_allows_rebooking(s):
    booking = bs.book_slot(s.a, s.s1.id)
    bs.cancel_booking(s.a, booking.id)
    assert booking.status == 'cancelled' and s.s1.status == 'open'
    bs.book_slot(s.b, s.s1.id)   
    bs.book_slot(s.a, s.s2.id)     


def test_cancel_after_deadline(s):
    booking = bs.book_slot(s.a, s.s1.id)
    s.exam.booking_end = datetime.utcnow() - timedelta(minutes=1)
    db.session.commit()
    with pytest.raises(ServiceError, match='no longer'):
        bs.cancel_booking(s.a, booking.id)


def test_cannot_cancel_someone_elses_booking(s):
    booking = bs.book_slot(s.a, s.s1.id)
    with pytest.raises(NotFound):
        bs.cancel_booking(s.b, booking.id)


def test_reschedule_moves_booking(s):
    booking = bs.book_slot(s.a, s.s1.id)
    bs.reschedule_booking(booking.id, s.s2.id)
    assert booking.slot_id == s.s2.id and s.s1.status == 'open'


def test_reschedule_to_full_slot_rejected(s):
    booking = bs.book_slot(s.a, s.s2.id)
    bs.book_slot(s.b, s.s1.id)
    with pytest.raises(ServiceError, match='full'):
        bs.reschedule_booking(booking.id, s.s1.id)


def test_reschedule_to_other_exam_rejected(s):
    other_slot = make_slot(make_exam(examiners=[s.ex]), s.ex)
    booking = bs.book_slot(s.a, s.s1.id)
    with pytest.raises(ServiceError, match='same examination'):
        bs.reschedule_booking(booking.id, other_slot.id)


def test_database_blocks_duplicate_active_booking(s):
    """Even if the service check is bypassed, the partial unique index holds."""
    for slot in (s.s1, s.s2):
        db.session.add(Booking(student_id=s.a.id, slot_id=slot.id, examination_id=s.exam.id))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()