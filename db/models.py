from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String(20), primary_key=True)
    user_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    
    __table_args__ = (
        db.CheckConstraint(role.in_(['admin', 'examiner', 'student']), name='check_role'),
        )
    
class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.String(20), primary_key=True)
    course_name = db.Column(db.String(100), nullable=False)
    course_code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    examinations = db.relationship('Examination', backref='course', cascade="all, delete-orphan")

class Examination(db.Model):
    __tablename__ = 'examinations'
    id = db.Column(db.String(20), primary_key=True)
    exam_name = db.Column(db.String(100), nullable=False)
    exam_date = db.Column(db.DateTime, nullable=False)
    exam_duration = db.Column(db.Integer, nullable=False)
    course_id = db.Column(db.String(20), db.ForeignKey('courses.id'), nullable=False)
    
    course = db.relationship('Course',back_populates="examinations")
    rubrics = db.relationship('Rubric', backref='examination', cascade="all, delete-orphan")
    slots = db.relationship('ExaminationSlot', backref='examination', cascade="all, delete-orphan")
    
class ExaminationRubric(db.Model):
    __tablename__ = 'examination_rubrics'
    id = db.Column(db.String(20), primary_key=True)
    criterion = db.Column(db.String(100), nullable=False)
    rubric_description = db.Column(db.Text)
    total_marks = db.Column(db.Integer, nullable=False)
    examination_id = db.Column(db.String(20), db.ForeignKey('examinations.id'), nullable=False)
    
    examination = db.relationship('Examination', back_populates="rubrics")
    
    
    
class ExaminationSlot(db.Model):
    __tablename__ = 'examination_slots'
    id = db.Column(db.String(20), primary_key=True)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    examination_id = db.Column(db.String(20), db.ForeignKey('examinations.id'), nullable=False)
    
    examination = db.relationship('Examination', back_populates="slots")
    bookings = db.relationship('ExaminationBooking', backref='examination_slot', cascade="all, delete-orphan")
    __table_args__ = (
        db.CheckConstraint('start_time < end_time', name='check_start_end_time'),
    )

class Booking(db.Model):
    __tablename__ = 'bookings'
    id = db.Column(db.String(20), primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('users.id'), nullable=False)
    examination_slot_id = db.Column(db.String(20), db.ForeignKey('examination_slots.id'), nullable=False)
    
    student = db.relationship('User')
    examination_slot = db.relationship('ExaminationSlot', backref='bookings')
    
    __table_args__ = (
        db.UniqueConstraint('student_id', 'examination_slot_id', name='unique_student_booking'),
        CheckConstraint('status IN ("confirmed", "cancelled", "completed")', name='check_booking_status')
    )