from ..extensions import db
# from datetime import datetime, UTC, timezone
from ..utils.timeutils import utcnow
from ..models import Examination, ExaminationSlot, User
from .booking import count_seat_taken
from .errors import ServiceError, NotFound, PermissionDenied

max_capacity = 50

def check_fields(start,end,capacity):
    if start >= end:
        raise ServiceError("Slot ended before it started")
    if not isinstance(capacity, int) or capacity <= 0 or capacity > max_capacity:
        raise ServiceError("Capacity must be greater than zero and less than or equal to the maximum capacity")

def check_overlap(examiner_id, start, end, slot_id=None):
    q = ExaminationSlot.query.filter(ExaminationSlot.examiner_id == examiner_id,ExaminationSlot.start_time < end, ExaminationSlot.end_time > start)
    if slot_id:
        q = q.filter(ExaminationSlot.id != slot_id)
    if q.first():
        raise ServiceError("This slot overlaps with another slot for the same examiner.")

def create_slot(examiner, exam_id, start, end, capacity, now= None):
    now = now or utcnow()
    if examiner.is_approved == False: # is_approved wala function check krna hoga
        raise PermissionDenied("Examiner is not approved yet")
    exam = db.session.get(Examination, exam_id)
    if not exam:
        raise NotFound("Examination not found")
    if examiner not in exam.examiners:
        raise PermissionDenied("Examiner is not assigned to this examination")
    if exam.status != 'slot_creation':
        raise ServiceError("Slot creation is not open for this examination")
    if (exam.slot_creation_start and now < exam.slot_creation_start) or (exam.slot_creation_end and now > exam.slot_creation_end):
        raise ServiceError("Slot creation is not currently open for this examination")
    check_fields(start, end, capacity)
    
    if(start <= now):
        raise ServiceError('A slot cannot be created in the past')
    check_overlap(examiner.id, start, end)
    
    slot = ExaminationSlot(examination_id=exam.id, examiner_id = examiner.id,start_time = start, end_time = end, capacity=capacity)
    db.session.add(slot)
    db.session.commit()
    
    return slot

def edit_slot(examiner, slot_id):
    slot = db.session.get(ExaminationSlot, slot_id)
    if not slot:
        raise NotFound("Slot not found")
    if slot.examiner_id != examiner.id:
        raise PermissionDenied("You are not the owner of this slot")
    if slot.examination.status not in ('draft', 'slot_creation') or count_seat_taken(slot.id):
        raise ServiceError("Slot cannot be edited at this stage")
    return slot

def update_slot(examiner,slot_id,start,end,capacity):
    slot = edit_slot(examiner,slot_id)
    check_fields(start,end,capacity)
    check_overlap(examiner.id, start, end, slot_id=slot.id)
    slot.start_time = start
    slot.end_time = end
    slot.capacity = capacity
    db.session.commit() 
    return slot

def delete_slot(examiner, slot_id):
    slot = edit_slot(examiner, slot_id)
    db.session.delete(slot)
    db.session.commit()

def change_examiner(slot_id, new_examiner_id):
    slot = db.session.get(ExaminationSlot, slot_id)
    if not slot:
        raise NotFound('Slot not found.')
    new = db.session.get(User, new_examiner_id)
    if not new or not new.is_approved:
        raise ServiceError('The new examiner must be an approved by admin.')
    check_overlap(new.id, slot.start_time, slot.end_time, slot_id=slot.id)

    if new not in slot.examination.examiners:
        slot.examination.examiners.append(new)
    slot.examiner = new
    db.session.commit()
    return slot