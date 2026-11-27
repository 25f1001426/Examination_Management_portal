from app.extensions import db
from app.models import Booking, ExaminationSlot
from app.services import booking as bs
from .conftest import make_user, make_exam, make_slot, login


def _admin(client):
    make_user('admin', 'admin@x.com')
    login(client, 'admin@x.com')


def test_student_search(client):
    _admin(client)
    make_user('student', 'alice@x.com')
    make_user('student', 'bob@x.com')
    r = client.get('/admin/students?q=ali')
    assert b'alice@x.com' in r.data and b'bob@x.com' not in r.data


def test_search_by_id(client):
    _admin(client)
    stu = make_user('student', 'carol@x.com')
    r = client.get(f'/admin/students?q={stu.id}')
    assert b'carol@x.com' in r.data


def test_lists_render(client):
    _admin(client)
    ex, stu = make_user('examiner', 'ex@x.com'), make_user('student', 's@x.com')
    exam = make_exam(examiners=[ex])
    slot = make_slot(exam, ex)
    bs.book_slot(stu, slot.id)
    for url in ('/admin/slots', f'/admin/slots/{slot.id}', '/admin/bookings',
                '/admin/history', '/admin/students', '/admin/examiners'):
        assert client.get(url).status_code == 200, url
    assert b's@x.com' in client.get('/admin/bookings?q=s@x.com').data


def test_admin_reschedules_booking(client):
    _admin(client)
    ex, stu = make_user('examiner', 'ex@x.com'), make_user('student', 's@x.com')
    exam = make_exam(examiners=[ex])
    s1, s2 = make_slot(exam, ex, hours=48), make_slot(exam, ex, hours=72)
    booking = bs.book_slot(stu, s1.id)
    assert client.get(f'/admin/bookings/{booking.id}/reschedule').status_code == 200
    r = client.post(f'/admin/bookings/{booking.id}/reschedule', data={'new_slot_id': s2.id})
    assert r.status_code == 302
    assert db.session.get(Booking, booking.id).slot_id == s2.id


def test_reschedule_to_full_slot_shows_error(client):
    _admin(client)
    ex = make_user('examiner', 'ex@x.com')
    a, b = make_user('student', 'a@x.com'), make_user('student', 'b@x.com')
    exam = make_exam(examiners=[ex])
    s1, s2 = make_slot(exam, ex, capacity=2, hours=48), make_slot(exam, ex, capacity=1, hours=72)
    booking = bs.book_slot(a, s1.id)
    bs.book_slot(b, s2.id)
    r = client.post(f'/admin/bookings/{booking.id}/reschedule', data={'new_slot_id': s2.id})
    assert r.status_code == 200 and b'full' in r.data
    assert db.session.get(Booking, booking.id).slot_id == s1.id


def test_admin_changes_slot_examiner(client):
    _admin(client)
    ex, other = make_user('examiner', 'ex@x.com'), make_user('examiner', 'o@x.com')
    exam = make_exam(status='slot_creation', examiners=[ex])
    slot = make_slot(exam, ex)
    r = client.post(f'/admin/slots/{slot.id}/examiner', data={'examiner_id': other.id})
    assert r.status_code == 302
    assert db.session.get(ExaminationSlot, slot.id).examiner_id == other.id


def test_unapproved_examiner_cannot_be_assigned(client):
    _admin(client)
    ex = make_user('examiner', 'ex@x.com')
    pending = make_user('examiner', 'p@x.com', approved=False)
    slot = make_slot(make_exam(examiners=[ex]), ex)
    client.post(f'/admin/slots/{slot.id}/examiner', data={'examiner_id': pending.id})
    assert db.session.get(ExaminationSlot, slot.id).examiner_id == ex.id


def test_student_blocked_from_admin_lists(client):
    make_user('student', 's@x.com')
    login(client, 's@x.com')
    for url in ('/admin/students', '/admin/slots', '/admin/bookings', '/admin/history'):
        assert client.get(url).status_code == 403