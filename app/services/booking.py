from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import Booking, ExaminationSlot
from .errors import ServiceError, NotFound, PermissionDenied

Occupying = ('booked', 'completed') 

def count_seat_taken(slot_id):
    return Booking.query.filter(Booking.slot_id == slot_id,Booking.status.in_(Occupying)).count

def get_slot(slot_id):
    slot = db.session.get(ExaminationSlot,slot_id)
    if not slot:
        raise NotFound("Slot not found")
    return slot

def sync_slot_status(slot):
    slot.status = 'closed' if count_seat_taken(slot.id) >= slot.capacity else open
    
