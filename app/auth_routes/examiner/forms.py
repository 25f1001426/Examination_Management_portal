from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, IntegerField, DateTimeLocalField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class ProfileForm(FlaskForm):
    name = StringField('Full name', validators=[DataRequired(), Length(2, 80)])
    department = StringField('Department', validators=[DataRequired(), Length(max=100)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    bio = TextAreaField('Bio', validators=[Optional(), Length(max=1000)])
    submit = SubmitField('Save profile')


class SlotForm(FlaskForm):
    start_time = DateTimeLocalField('Start', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    end_time = DateTimeLocalField('End', format='%Y-%m-%dT%H:%M',validators=[DataRequired()])
    capacity = IntegerField('Capacity (students)', default=1,validators=[DataRequired(), NumberRange(1, 50)])
    submit = SubmitField('Save slot')