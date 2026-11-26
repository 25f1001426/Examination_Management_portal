import pytest
from app.extensions import db
from app.models import ExaminationRubric, User
from app.services import rubrics as rs
from app.services.errors import ServiceError
from .conftest import make_user, make_exam, login


@pytest.fixture
def exam(app):
    return make_exam(status='draft', with_rubrics=False, total_marks=100)


def test_add_rubrics_up_to_total(exam):
    rs.add_rubric(exam, 'Content', '', 60)
    rs.add_rubric(exam, 'Delivery', '', 40)
    assert sum(r.max_marks for r in exam.rubrics) == 100


def test_cannot_exceed_total(exam):
    rs.add_rubric(exam, 'Content', '', 60)
    with pytest.raises(ServiceError, match='above the exam total'):
        rs.add_rubric(exam, 'Delivery', '', 50)


def test_duplicate_criterion_rejected(exam):
    rs.add_rubric(exam, 'Content', '', 10)
    with pytest.raises(ServiceError, match='already exists'):
        rs.add_rubric(exam, 'content', '', 10)


def test_update_and_delete(exam):
    r = rs.add_rubric(exam, 'Content', '', 60)
    rs.update_rubric(r.id, 'Content', 'x', 70)
    assert db.session.get(ExaminationRubric, r.id).max_marks == 70
    rs.delete_rubric(r.id)
    assert db.session.get(ExaminationRubric, r.id) is None


def test_locked_after_draft(app):
    exam = make_exam(status='slot_creation')
    with pytest.raises(ServiceError, match='draft'):
        rs.add_rubric(exam, 'Extra', '', 1)


def _admin(client):
    make_user('admin', 'admin@x.com')
    login(client, 'admin@x.com')


def test_admin_approves_then_examiner_can_log_in(client):
    ex = make_user('examiner', 'ex@x.com', approved=False)
    _admin(client)
    assert client.post(f'/admin/examiners/{ex.id}/approve').status_code == 302
    assert db.session.get(User, ex.id).examiner_profile.is_approved
    client.post('/logout')
    assert login(client, 'ex@x.com').headers['Location'].endswith('/examiner/dashboard')


def test_deactivate_and_reactivate(client):
    ex = make_user('examiner', 'ex@x.com')
    _admin(client)
    client.post(f'/admin/examiners/{ex.id}/deactivate')
    assert not db.session.get(User, ex.id).examiner_profile.is_active
    client.post(f'/admin/examiners/{ex.id}/reactivate')
    assert db.session.get(User, ex.id).examiner_profile.is_active


def test_status_change_via_route(client):
    _admin(client)
    ex = make_user('examiner', 'ex@x.com')
    exam = make_exam(status='draft', examiners=[ex])
    client.post(f'/admin/examinations/{exam.id}/status', data={'status': 'slot_creation'})
    assert db.session.get(type(exam), exam.id).status == 'slot_creation'
    client.post(f'/admin/examinations/{exam.id}/status', data={'status': 'completed'})
    assert db.session.get(type(exam), exam.id).status == 'slot_creation'   # invalid jump refused