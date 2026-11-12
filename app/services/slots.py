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

def check_overlap(exam, start, end):
    overlapping_slots = ExaminationSlot.query.filter(
        ExaminationSlot.examination_id == exam.id,
        ExaminationSlot.start_time < end,
        ExaminationSlot.end_time > start
    ).all()
    if overlapping_slots:
        raise ServiceError("The new slot overlaps with existing slots.")