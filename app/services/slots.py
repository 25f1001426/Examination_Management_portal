from ..extensions import db
from ..models import Examination, ExaminationSlot, User
from .booking import count_seat_taken
from .errors import ServiceError, NotFound, PermissionDenied