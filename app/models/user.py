from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    examiner_profile = db.relationship('ExaminerProfile', back_populates='user',uselist=False, cascade='all, delete-orphan')
    bookings = db.relationship('Booking', back_populates='student')
    slots = db.relationship('ExaminationSlot', back_populates='examiner')

    __table_args__ = (
        db.CheckConstraint("role IN ('admin','examiner','student')", name='ck_user_role'),
    )

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    @property
    def is_approved_examiner(self):
        p = self.examiner_profile
        return self.role == 'examiner' and bool(p and p.is_approved and p.is_active)

# Examiner Profile
# Details of a registered examiner.

# Attributes:

# Examiner ID
# Name
# Contact Details
# Department
# Status
# Extra fields etc.
class ExaminerProfile(db.Model):
    __tablename__ = 'examiner_profiles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    bio = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending / approved / deactivated
    # is_approved = db.Column(db.Boolean, nullable=False, default=False)
    # is_active = db.Column(db.Boolean, nullable=False, default=True)

    user = db.relationship('User', back_populates='examiner_profile')
    check_constraints = (
        db.CheckConstraint("status IN ('pending','approved','deactivated')", name='ck_examiner_status'),
    )


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))