from ..extensions import db
from ..models import Examination,Booking
from .errors import ServiceError
from ..utils.timeutils import utcnow

## first we will create the slot then
# start the booking
# booking closes
# booking is completed

Transitions= {
    'draft':('slot_creation',),
    'slot_creation': ('booking_open', 'draft'),
    'booking_open':  ('closed',),
    'closed':        ('completed', 'booking_open'), 
    'completed':     (),
}

# def validate_timelines(c_start=None,c_end=None,b_start=None,b_end=None):
#     if c_start and c_end and c_start >= c_end:
#         raise ServiceError("Booking slot ended before it started")
#     if b_start and b_end and b_start >= b_end:
#         raise ServiceError('Booking must start before it ends.')
#     if c_end and b_start and c_end > b_start:
#         raise ServiceError('Slot creation must end before student booking starts.')
def validate_timelines(slot_creation_start=None, slot_creation_end=None,booking_start=None, booking_end=None):
    if slot_creation_start and slot_creation_end and slot_creation_start >= slot_creation_end:
        raise ServiceError('Slot creation must start before it ends.')
    if booking_start and booking_end and booking_start >= booking_end:
        raise ServiceError('Booking must start before it ends.')
    if slot_creation_end and booking_start and slot_creation_end > booking_start:
        raise ServiceError('Slot creation must end before student booking starts.')

def rubric_total(e):
    return sum(r.max_marks for r in e.rubrics)

def check_slot_creation(exam):
    if not exam.rubrics:
        raise ServiceError("No Rubrics,To acreate slot add exam rubrics")
    total = rubric_total(exam)
    if(total != exam.total_marks):
        raise ServiceError("Rubric marks ({total}) must add up to the exam total ({exam.total_marks}).")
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
            raise ServiceError(f'{pending} bookings still have pending evaluation.')

    exam.status = new_status
    exam.slot_creation_open = new_status == 'slot_creation'
    exam.booking_open = new_status == 'booking_open'
    db.session.commit()
    return exam


def auto_close_expired(now=None):
    now = now or utcnow()
    expired = Examination.query.filter(Examination.status == 'booking_open',Examination.booking_end.isnot(None),Examination.booking_end < now).all()
    for exam in expired:
        exam.status = 'closed'
        exam.booking_open = False
    if expired:
        db.session.commit()
    return len(expired)