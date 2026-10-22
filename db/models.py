from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    
    __table_args__ = (
        db.CheckConstraint(role.in_(['admin', 'examiner', 'student']), name='check_role'),
        )
    
class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    course_name = db.Column(db.String(100), nullable=False)
    course_code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    examinations = db.relationship('Examination', backref='course', cascade="all, delete-orphan")

class Examination(db.Model):
    __tablename__ = 'examinations'
    id = db.Column(db.Integer, primary_key=True)
    exam_name = db.Column(db.String(100), nullable=False)
    exam_date = db.Column(db.DateTime, nullable=False)
    exam_duration = db.Column(db.Integer, nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    
    course = db.relationship('Course',back_populates="examinations")
    rubrics = db.relationship('Rubric', backref='examination', cascade="all, delete-orphan")
    slots = db.relationship('ExaminationSlot', backref='examination', cascade="all, delete-orphan")
    
    
    