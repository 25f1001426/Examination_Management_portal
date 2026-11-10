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