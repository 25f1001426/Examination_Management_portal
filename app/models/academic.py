# Course
# A course under which one or more examinations are conducted.

# Attributes:

# Course ID
# Course Code
# Course Name
# Description
# Status
# Extra fields etc.

# Examination
# An examination created by the Admin for a particular course.

# Attributes:

# Exam ID
# Course ID
# Examination Name
# Examination Type (Viva / Practical / Project Demo / Assessment)
# Duration
# Maximum Marks
# Slot Creation Start Date
# Slot Creation End Date
# Slot Booking Start Date
# Slot Booking End Date
# Status (Draft / Slot Creation / Booking Open / Closed / Completed)
# Extra fields etc.

from ..extensions import db
exam_examiners = db.Table(
    'exam_examiners',
    db.Column('examination_id', db.Integer, db.ForeignKey('examinations.id'), primary_key=True),
    db.Column('examiner_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
)

EXAM_STATUSES = ('draft', 'slot_creation', 'booking_open', 'closed', 'completed')


class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20),nullable = False, default='active')
    
    examinations = db.relationship('Examination', back_populates='course',cascade='all, delete-orphan')


class Examination(db.Model):
    __tablename__ = 'examinations'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    exam_date = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    total_marks = db.Column(db.Integer, nullable=False, default=100)
    status = db.Column(db.String(20), nullable=False, default='draft')
    slot_creation_start = db.Column(db.DateTime)
    slot_creation_end = db.Column(db.DateTime)
    booking_start = db.Column(db.DateTime)
    booking_end = db.Column(db.DateTime)
    slot_creation_open = db.Column(db.Boolean, nullable=False, default=False)
    booking_open = db.Column(db.Boolean, nullable=False, default=False)

    course = db.relationship('Course', back_populates='examinations')
    rubrics = db.relationship('ExaminationRubric', back_populates='examination',cascade='all, delete-orphan')
    slots = db.relationship('ExaminationSlot', back_populates='examination',cascade='all, delete-orphan')
    examiners = db.relationship('User', secondary=exam_examiners, backref='assigned_examinations')

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('draft','slot_creation','booking_open','closed','completed')",
            name='ck_exam_status'),
        db.CheckConstraint('duration_minutes > 0', name='ck_exam_duration'),
    )

# Defines the evaluation criteria for an examination.

# Attributes:

# Rubric ID
# Examination ID
# Criterion Name
# Maximum Marks
# Weightage
# Description
# Extra fields etc.

class ExaminationRubric(db.Model):
    __tablename__ = 'examination_rubrics'
    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    criterion = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    max_marks = db.Column(  db.Integer, nullable=False)

    examination = db.relationship('Examination', back_populates='rubrics')

    __table_args__ = (db.CheckConstraint('max_marks > 0', name='ck_rubric_marks'),)

    @property
    def weightage(self):
            total = self.examination.total_marks if self.examination else 0
            return round(self.max_marks * 100 / total, 1) if total else 0