from datetime import datetime
from sqlalchemy import text
from ..extensions import db

# Examination Slot
# A time slot created by an examiner.

# Attributes:

# Slot ID
# Examination ID
# Examiner ID
# Date
# Start Time
# End Time
# Maximum Student Capacity
# Available Seats
# Status (Available / Full / Cancelled / Completed)
# Extra fields etc.
class ExaminationSlot(db.Model):
    __tablename__ = 'examination_slots'
    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=1)
    avl_seat = db.Column(db.Integer,nullable=False)
    status = db.Column(db.String(10), nullable=False,default='Open')

    examination = db.relationship('Examination', back_populates='slots')
    examiner = db.relationship('User', back_populates='slots')
    bookings = db.relationship('Booking', back_populates='slot', cascade='all, delete-orphan')

    __table_args__ = (
        db.CheckConstraint('start_time < end_time', name='ck_slot_times'),
        db.CheckConstraint('capacity > 0', name='ck_slot_capacity'),
        db.CheckConstraint("status IN ('Available','Full','Cancelled','Completed')", name='ck_slot_status'),
    )

    @property
    def date(self):
        return self.start_time.date()
    @property
    def booked_count(self):
        return sum(1 for b in self.bookings if b.status in ('booked', 'completed'))
    @property
    def seats_left(self):
        return self.capacity - self.booked_count


# Booking
# A record of a student booking an examination slot.

# Attributes:

# Booking ID
# Student ID
# Slot ID
# Booking Date
# Status (Booked / Cancelled / Completed)
# Extra fields etc.

class Booking(db.Model):
    __tablename__ = 'bookings'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slots.id'), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='booked')
    booked_at = db.Column(db.DateTime, default=datetime.utcnow)
    cancelled_at = db.Column(db.DateTime)

    student = db.relationship('User', back_populates='bookings')
    slot = db.relationship('ExaminationSlot', back_populates='bookings')
    examination = db.relationship('Examination')
    evaluation = db.relationship('Evaluation', back_populates='booking',uselist=False, cascade='all, delete-orphan')

    __table_args__ = (
        db.CheckConstraint("status IN ('booked','cancelled','completed')", name='ck_booking_status'),
        db.Index('uq_active_booking', 'student_id', 'examination_id', unique=True,
                 sqlite_where=text("status IN ('booked','completed')"),
                 postgresql_where=text("status IN ('booked','completed')")),
    )