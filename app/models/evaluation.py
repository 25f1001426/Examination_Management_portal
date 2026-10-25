from datetime import datetime
from ..extensions import db


class Evaluation(db.Model):
    __tablename__ = 'evaluations'
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), unique=True, nullable=False)
    evaluator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_obtained = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.Text)
    is_published = db.Column(db.Boolean, nullable=False, default=False)
    evaluated_at = db.Column(db.DateTime)

    booking = db.relationship('Booking', back_populates='evaluation')
    evaluator = db.relationship('User')
    scores = db.relationship('RubricScore', back_populates='evaluation',
                             cascade='all, delete-orphan')


class RubricScore(db.Model):
    __tablename__ = 'rubric_scores'
    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey('evaluations.id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('examination_rubrics.id'), nullable=False)
    marks = db.Column(db.Float, nullable=False)

    evaluation = db.relationship('Evaluation', back_populates='scores')
    rubric = db.relationship('ExaminationRubric')

    __table_args__ = (
        db.UniqueConstraint('evaluation_id', 'rubric_id', name='uq_score_per_rubric'),
        db.CheckConstraint('marks >= 0', name='ck_score_nonneg'),
    )