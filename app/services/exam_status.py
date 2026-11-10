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