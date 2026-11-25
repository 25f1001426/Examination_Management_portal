from ..extensions import db
from ..models import ExaminationRubric
from .errors import ServiceError, NotFound


def _ensure_editable(exam):
    if exam.status != 'draft':
        raise ServiceError('Rubrics can only be changed while the examination is a draft.')


def _validate(exam, criterion, marks, ignore_id=None):
    criterion = (criterion or '').strip()
    if not criterion:
        raise ServiceError('Criterion is required.')
    if not isinstance(marks, int) or marks <= 0:
        raise ServiceError('Marks must be a positive whole number.')
    others = [r for r in exam.rubrics if r.id != ignore_id]
    if any(r.criterion.lower() == criterion.lower() for r in others):
        raise ServiceError('This criterion already exists for the examination.')
    used = sum(r.max_marks for r in others)
    if used + marks > exam.total_marks:
        raise ServiceError(
            f'Rubric marks would total {used + marks}, above the exam total of '
            f'{exam.total_marks} ({exam.total_marks - used} left).')
    return criterion


def add_rubric(exam, criterion, description, max_marks):
    _ensure_editable(exam)
    criterion = _validate(exam, criterion, max_marks)
    rubric = ExaminationRubric(examination_id=exam.id, criterion=criterion,description=(description or '').strip(), max_marks=max_marks)
    db.session.add(rubric)
    db.session.commit()
    return rubric


def update_rubric(rubric_id, criterion, description, max_marks):
    rubric = db.session.get(ExaminationRubric, rubric_id)
    if not rubric:
        raise NotFound('Rubric not found.')
    _ensure_editable(rubric.examination)
    rubric.criterion = _validate(rubric.examination, criterion, max_marks, ignore_id=rubric.id)
    rubric.description = (description or '').strip()
    rubric.max_marks = max_marks
    db.session.commit()
    return rubric


def delete_rubric(rubric_id):
    rubric = db.session.get(ExaminationRubric, rubric_id)
    if not rubric:
        raise NotFound('Rubric not found.')
    _ensure_editable(rubric.examination)
    db.session.delete(rubric)
    db.session.commit()