from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import Booking, ExaminationSlot
from .errors import ServiceError, NotFound, PermissionDenied

Occupying = ('booked', 'completed') 