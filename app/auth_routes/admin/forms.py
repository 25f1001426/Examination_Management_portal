from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, IntegerField, DateTimeLocalField, SelectField, SelectMultipleField, SubmitField)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError
from ...models import Course


class CourseForm(FlaskForm):
    name = StringField('Course name', validators=[DataRequired(), Length(max=100)])
    code = StringField('Course code', validators=[DataRequired(), Length(max=20)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=2000)])
    submit = SubmitField('Save')

    def __init__(self, *args, course_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.course_id = course_id

    def validate_code(self, field):
        q = Course.query.filter(Course.code == field.data.strip().upper())
        if self.course_id:
            q = q.filter(Course.id != self.course_id)
        if q.first():
            raise ValidationError('This course code already exists.')


class ExaminationForm(FlaskForm):
    name = StringField('Examination name', validators=[DataRequired(), Length(max=100)])
    course_id = SelectField('Course', coerce=int, validators=[DataRequired()])
    exam_date = DateTimeLocalField('Exam date', format='%Y-%m-%dT%H:%M',validators=[DataRequired()])
    duration_minutes = IntegerField('Duration (minutes)',validators=[DataRequired(), NumberRange(1, 600)])
    total_marks = IntegerField('Total marks', validators=[DataRequired(), NumberRange(1, 1000)])
    slot_creation_start = DateTimeLocalField('Slot creation opens', format='%Y-%m-%dT%H:%M',validators=[Optional()])
    slot_creation_end = DateTimeLocalField('Slot creation closes', format='%Y-%m-%dT%H:%M',validators=[Optional()])
    booking_start = DateTimeLocalField('Booking opens', format='%Y-%m-%dT%H:%M',validators=[Optional()])
    booking_end = DateTimeLocalField('Booking deadline', format='%Y-%m-%dT%H:%M',validators=[Optional()])
    examiner_ids = SelectMultipleField('Assigned examiners', coerce=int, validators=[Optional()])
    submit = SubmitField('Save')