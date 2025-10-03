from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, IntegerField, DateField, HiddenField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, NumberRange
from app.models.user import User

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=50)])
    phone = StringField('Phone', validators=[DataRequired(), Length(min=10, max=15)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Repeat Password', 
                            validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose a different one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please choose a different one.')

class BookingForm(FlaskForm):
    train_id = HiddenField('Train ID', validators=[DataRequired()])
    class_name = HiddenField('Class', validators=[DataRequired()])
    journey_date = HiddenField('Journey Date', validators=[DataRequired()])

    # Passenger fields (for simplicity, handling single passenger)
    passenger_name = StringField('Passenger Name', validators=[DataRequired(), Length(max=100)])
    passenger_age = IntegerField('Age', validators=[DataRequired(), NumberRange(min=1, max=120)])
    passenger_gender = SelectField('Gender', choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    berth_preference = SelectField('Berth Preference', 
                                 choices=[('No Preference', 'No Preference'),
                                        ('Lower', 'Lower'), ('Middle', 'Middle'), 
                                        ('Upper', 'Upper'), ('Side Lower', 'Side Lower'), 
                                        ('Side Upper', 'Side Upper')])

    # Contact details
    contact_number = StringField('Contact Number', validators=[DataRequired(), Length(min=10, max=15)])

    submit = SubmitField('Book Ticket')

class TrainSearchForm(FlaskForm):
    from_station = StringField('From Station', validators=[DataRequired()])
    to_station = StringField('To Station', validators=[DataRequired()])
    journey_date = DateField('Journey Date', validators=[DataRequired()])
    class_preference = SelectField('Class', choices=[('', 'All Classes'), 
                                                   ('SL', 'Sleeper'), 
                                                   ('3AC', '3rd AC'), 
                                                   ('2AC', '2nd AC'), 
                                                   ('1AC', '1st AC')])
    submit = SubmitField('Search Trains')