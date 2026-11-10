from ..extensions import db
from ..models import Examination,Booking
from .errors import ServiceError

## first we will create the slot then
# start the booking
# booking closes
# booking is completed

Transitions= {
    'draft':('slot_creation'),
    'slot_creation': ('booking_open', 'draft'),
    'booking_open':  ('closed',),
    'closed':        ('completed', 'booking_open'), 
    'completed':     (),
}

def validate_timelines(c_start=None,c_end=None,b_start=None,b_end=None):
    if c_start and c_end and c_start >= c_end:
        raise ServiceError("Booking slot ended before it started")
    if b_start and b_end and b_start >= b_end:
        raise ServiceError('Booking must start before it ends.')
    if c_end and b_start and c_end > b_start:
        raise ServiceError('Slot creation must end before student booking starts.')

def rubric_total(e):
    return(sum(r.exam_marks for r in e.rubrics))

def check_slot_creation(exam):
    total = rubric_total(exam)
    if not exam.rubrics:
        raise ServiceError("No Rubrics,To acreate slot add exam rubrics")
    
    if(total != exam.total_marks):
        raise ServiceError("Contradition in the total exam marks")
    if not exam.examiners:
        raise ServiceError("No examiner assinged")

def change_status(exam, new_status, force_complete=False):
    if new_status not in Transitions.get(exam.status, ()):
        raise ServiceError(f'Cannot move from {exam.status} to {new_status}.')

    if exam.status == 'draft' and new_status == 'slot_creation':
        check_slot_creation(exam)

    if new_status == 'booking_open' and not exam.slots:
        raise ServiceError('Create at least one slot before opening booking.')

    if new_status == 'completed' and not force_complete:
        pending = Booking.query.filter_by(examination_id=exam.id, status='booked').count()
        if pending:
            raise ServiceError(f'{pending} booking(s) still have pending evaluation.')

    exam.status = new_status
    exam.slot_creation_open = new_status == 'slot_creation'
    exam.booking_open = new_status == 'booking_open'
    db.session.commit()
    return exam


def auto_close_expired(now=None):
    expired = Examination.query.filter(
        Examination.status == 'booking_open',
        Examination.booking_end.isnot(None),
        Examination.booking_end < now).all()
    for exam in expired:
        exam.status = 'closed'
        exam.booking_open = False
    db.session.commit()
    return len(expired)