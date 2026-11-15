import math

from polars import datetime
from ..extensions import db
from ..models import Booking, Evaluation, ExaminationSlot, RubricScore, Examination
from .errors import ServiceError, NotFound, PermissionDenied

MAX_REMARKS = 2000


def evaluate_booking(examiner, booking_id, scores, remarks=''):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        raise NotFound('Booking not found.')
    if not examiner.is_approved_examiner or booking.slot.examiner_id != examiner.id:
        raise PermissionDenied('You can only evaluate students booked into your own slots.')
    if booking.status == 'cancelled':
        raise ServiceError('Cancelled bookings cannot be evaluated.')

    exam = booking.examination
    if exam.status != 'closed':
        raise ServiceError('Evaluation opens once the examination is closed.')

    rubrics = {r.id: r for r in exam.rubrics}
    if not rubrics:
        raise ServiceError('This examination has no rubrics.')

    try:
        clean = {int(k): float(v) for k, v in scores.items()}
    except (TypeError, ValueError, AttributeError):
        raise ServiceError('Marks must be valid numbers.')
    if set(clean) != set(rubrics):
        raise ServiceError('Provide marks for every rubric.')
    for rid, marks in clean.items():
        r = rubrics[rid]
        if not math.isfinite(marks) or marks < 0 or marks > r.max_marks:
            raise ServiceError(f'Marks for {r.criterion} must be between 0 and {r.max_marks}.')

    remarks = (remarks or '').strip()
    if len(remarks) > MAX_REMARKS:
        raise ServiceError(f'Remarks must be at most {MAX_REMARKS} characters.')

    ev = booking.evaluation
    if ev is None:
        ev = Evaluation(booking=booking, evaluator_id=examiner.id, total_obtained=0)
        db.session.add(ev)
    elif ev.scores:
        ev.scores.clear() 
        db.session.flush()

    ev.scores = [RubricScore(rubric_id=rid, marks=m) for rid, m in clean.items()]
    ev.total_obtained = sum(clean.values())
    ev.remarks = remarks
    ev.evaluator_id = examiner.id
    ev.evaluated_at = datetime.utcnow()
    booking.status = 'completed'
    db.session.commit()
    return ev


def publish_results(user, exam_id):
    if not db.session.get(Examination, exam_id):
        raise NotFound('Examination not found.')
    is_admin = user.role == 'admin'
    if not (is_admin or user.is_approved_examiner):
        raise PermissionDenied('Not allowed to publish results.')

    q = (Evaluation.query
         .join(Booking, Evaluation.booking_id == Booking.id)
         .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
         .filter(Booking.examination_id == exam_id, Evaluation.is_published.is_(False)))
    if not is_admin:
        q = q.filter(ExaminationSlot.examiner_id == user.id)

    evaluations = q.all()
    for ev in evaluations:
        ev.is_published = True
    db.session.commit()
    return len(evaluations)