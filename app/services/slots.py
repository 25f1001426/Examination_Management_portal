from ..extensions import db
from ..models import Examination, ExaminationSlot, User
from .booking import count_seat_taken
from .errors import ServiceError, NotFound, PermissionDenied

max_capacity = 50

def check_fields(start,end,capacity):
    if start >= end:
        raise ServiceError("Slot ended before it started")
    if capacity <= 0 or capacity > max_capacity:
        raise ServiceError("Capacity must be greater than zero and less than or equal to the maximum capacity")

def check_overlap(examiner_id, start, end, slot_id=None):
    q = ExaminationSlot.query.filter(ExaminationSlot.examiner_id == examiner_id,ExaminationSlot.start_time < end, ExaminationSlot.end_time > start)
    if slot_id:
        q = q.filter(ExaminationSlot.id != slot_id)
    if q.first():
        raise ServiceError("This slot overlaps with another slot for the same examiner.")
