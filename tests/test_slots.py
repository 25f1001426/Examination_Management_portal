from datetime import datetime, timedelta
from types import SimpleNamespace
import pytest
from app.extensions import db
from app.services import slots as ss
from app.services.errors import ServiceError, PermissionDenied
from .conftest import make_user, make_exam, make_slot
from app.utils.timeutils import utcnow


@pytest.fixture
def s(app):
    ex, other = make_user('examiner', 'ex@x.com'), make_user('examiner', 'o@x.com')
    exam = make_exam(status='slot_creation', examiners=[ex])
    return SimpleNamespace(ex=ex, other=other, exam=exam,start=utcnow() + timedelta(days=2))


def _create(s, user=None, capacity=3, start=None):
    start = start or s.start
    return ss.create_slot(user or s.ex, s.exam.id, start, start + timedelta(hours=1), capacity)


def test_create_slot(s):
    assert _create(s).capacity == 3


def test_unassigned_examiner_denied(s):
    with pytest.raises(PermissionDenied):
        _create(s, user=s.other)


def test_creation_closed(s):
    s.exam.status = 'booking_open'
    db.session.commit()
    with pytest.raises(ServiceError, match='closed'):
        _create(s)


def test_outside_window(s):
    s.exam.slot_creation_end = datetime.utcnow() - timedelta(hours=1)
    db.session.commit()
    with pytest.raises(ServiceError, match='window'):
        _create(s)


def test_overlap_rejected(s):
    _create(s)
    with pytest.raises(ServiceError, match='overlaps'):
        _create(s, start=s.start + timedelta(minutes=30))


def test_bad_times_and_capacity(s):
    with pytest.raises(ServiceError, match='before'):
        ss.create_slot(s.ex, s.exam.id, s.start, s.start, 2)
    with pytest.raises(ServiceError, match='Capacity'):
        _create(s, capacity=0)


def test_update_and_delete_before_booking(s):
    slot = _create(s)
    ss.update_slot(s.ex, slot.id, s.start, s.start + timedelta(hours=2), 5)
    assert slot.capacity == 5
    ss.delete_slot(s.ex, slot.id)


def test_update_blocked_once_booking_started(s):
    slot = _create(s)
    s.exam.status = 'booking_open'
    db.session.commit()
    with pytest.raises(ServiceError, match='before student booking'):
        ss.update_slot(s.ex, slot.id, s.start, s.start + timedelta(hours=2), 5)


def test_cannot_touch_other_examiners_slot(s):
    slot = _create(s)
    with pytest.raises(PermissionDenied):
        ss.delete_slot(s.other, slot.id)


def test_admin_changes_examiner(s):
    slot = _create(s)
    ss.change_examiner(slot.id, s.other.id)
    assert slot.examiner_id == s.other.id and s.other in s.exam.examiners