from polars import datetime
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
    
def open_booking(exam,now):
    if exam.status !='booking_open':
        raise ServiceError('Booking for exam is currently closed')
    
    if exam.booking_start and now < exam.booking_start:
        raise ServiceError('Booking has not started')
    if exam.booking_end and now >exam.booking_end:
        raise ServiceError('Booking deadline has passed')

def book_slot(user, slot_id,now):
    if(user.role != 'student'):
        raise PermissionDenied("Only students can book exam slot")

    slot = get_slot(slot_id)
    exam = slot.examination
    open_booking(exam,now)
    
    if(slot.start_time <= now):
        raise ServiceError('This slot already started')
    
    flag = Booking.query.filter(Booking.student_id== user.id,Booking.examination_id == exam.id,Booking.status.in_(Occupying)).first()
    
    if flag:
        raise ServiceError('Booking for this examination already exists')
    
    if slot.status != 'open' or count_seat_taken(slot.id) >= slot.capacity:
        sync_slot_status(slot)
        db.session.commit()
        raise ServiceError('The slots are full')
    
    booking = Booking(student_id = user.id, slot_id= slot.id, examination_id=exam.id) 
    db.session.add(booking)
    
    # adding try & catch block to avoid any error in database to avoid duplicacy or any other integrity error
    
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        raise ServiceError('Already have booking for this examination')
    
    sync_slot_status(slot)
    db.session.commit()
    return booking

def reschedule_booking(booking_id, new_slot_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        raise NotFound('Booking not found.')
    if booking.status != 'booked':
        raise ServiceError('Only active bookings can be rescheduled.')

    new_slot = get_slot(new_slot_id)
    old_slot = booking.slot
    if new_slot.id == old_slot.id:
        raise ServiceError('The booking is already in this slot.')
    if new_slot.examination_id != booking.examination_id:
        raise ServiceError('The new slot must belong to the same examination.')
    if count_seat_taken(new_slot.id) >= new_slot.capacity:
        raise ServiceError('The new slot is full.')

    booking.slot = new_slot
    db.session.flush()
    sync_slot_status(old_slot)
    sync_slot_status(new_slot)
    db.session.commit()
    return booking

def cancel_booking(student, booking_id, now=None):
    now = now or datetime.utcnow()
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.student_id != student.id:
        raise NotFound('Booking not found.')
    if booking.status != 'booked':
        raise ServiceError(f'A {booking.status} booking cannot be cancelled.')

    exam = booking.examination
    if exam.status != 'booking_open' or (exam.booking_end and now > exam.booking_end):
        raise ServiceError('Cancellation is no longer allowed: the booking deadline has passed.')

    booking.status = 'cancelled'
    booking.cancelled_at = now
    sync_slot_status(booking.slot)
    db.session.commit()
    return booking