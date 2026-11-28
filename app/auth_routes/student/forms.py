from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length


class ProfileForm(FlaskForm):
    name = StringField('Full name', validators=[DataRequired(), Length(2, 80)])
    submit = SubmitField('Save profile')