from types import SimpleNamespace
import pytest
from app.extensions import db
from app.models import Booking, Evaluation
from app.services.evaluation import evaluate_booking, publish_results
from app.services.errors import ServiceError, PermissionDenied
from .conftest import make_user, make_exam, make_slot


@pytest.fixture
def s(app):
    ex, other = make_user('examiner', 'ex@x.com'), make_user('examiner', 'o@x.com')
    admin, stu = make_user('admin', 'ad@x.com'), make_user('student', 's@x.com')
    exam = make_exam(status='closed', examiners=[ex, other])
    slot = make_slot(exam, ex)
    booking = Booking(student_id=stu.id, slot_id=slot.id, examination_id=exam.id)
    db.session.add(booking)
    db.session.commit()
    rid = {r.criterion: r.id for r in exam.rubrics}
    return SimpleNamespace(ex=ex, other=other, admin=admin, stu=stu, exam=exam,
                           booking=booking, content=rid['Content'], delivery=rid['Delivery'])


def _good(s):
    return {s.content: 50, s.delivery: 35}


def test_evaluate_success(s):
    ev = evaluate_booking(s.ex, s.booking.id, _good(s), 'Well done')
    assert ev.total_obtained == 85 and s.booking.status == 'completed'


def test_reevaluation_updates_not_duplicates(s):
    evaluate_booking(s.ex, s.booking.id, _good(s))
    ev = evaluate_booking(s.ex, s.booking.id, {s.content: 10, s.delivery: 10}, 'Revised')
    assert Evaluation.query.count() == 1 and ev.total_obtained == 20 and len(ev.scores) == 2

def test_form_style_string_input(s):
    ev = evaluate_booking(s.ex, s.booking.id, {str(s.content): '55.5', str(s.delivery): '30'})
    assert ev.total_obtained == 85.5
def test_other_examiner_denied(s):
    with pytest.raises(PermissionDenied):
        evaluate_booking(s.other, s.booking.id, _good(s))
@pytest.mark.parametrize('content,delivery', [(61, 10), (-1, 10), (10, 41), (float('nan'), 10)])
def test_marks_out_of_range(s, content, delivery):
    with pytest.raises(ServiceError, match='between 0 and'):
        evaluate_booking(s.ex, s.booking.id, {s.content: content, s.delivery: delivery})


def test_missing_rubric(s):
    with pytest.raises(ServiceError, match='every rubric'):
        evaluate_booking(s.ex, s.booking.id, {s.content: 10})


def test_non_numeric(s):
    with pytest.raises(ServiceError, match='numbers'):
        evaluate_booking(s.ex, s.booking.id, {s.content: 'abc', s.delivery: 1})


def test_exam_must_be_closed(s):
    s.exam.status = 'booking_open'
    db.session.commit()
    with pytest.raises(ServiceError, match='closed'):
        evaluate_booking(s.ex, s.booking.id, _good(s))


def test_cancelled_booking_rejected(s):
    s.booking.status = 'cancelled'
    db.session.commit()
    with pytest.raises(ServiceError, match='Cancelled'):
        evaluate_booking(s.ex, s.booking.id, _good(s))


def test_publish_scoping(s):
    evaluate_booking(s.ex, s.booking.id, _good(s))
    assert publish_results(s.other, s.exam.id) == 0  
    assert publish_results(s.ex, s.exam.id) == 1
    assert Evaluation.query.first().is_published
    with pytest.raises(PermissionDenied):
        publish_results(s.stu, s.exam.id)