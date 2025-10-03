
from app import db
from datetime import datetime
import random
import string

class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    pnr = db.Column(db.String(10), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    train_id = db.Column(db.Integer, db.ForeignKey('trains.id'), nullable=False)
    class_name = db.Column(db.Enum('SL', '3AC', '2AC', '1AC'), nullable=False)
    journey_date = db.Column(db.Date, nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_fare = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.Enum('Confirmed', 'RAC', 'Waitlisted', 'Cancelled'), default='Confirmed')
    payment_status = db.Column(db.Enum('Pending', 'Completed', 'Failed', 'Refunded'), default='Pending')

    # Relationships
    passengers = db.relationship('Passenger', backref='booking', lazy='dynamic', cascade='all, delete-orphan')

    @staticmethod
    def generate_pnr():
        return ''.join(random.choices(string.digits, k=10))

    def get_total_passengers(self):
        return self.passengers.count()

    def can_cancel(self):
        from datetime import date, timedelta
        return self.journey_date > date.today() + timedelta(days=1) and self.status != 'Cancelled'

    def cancel_booking(self):
        if self.can_cancel():
            self.status = 'Cancelled'
            self.payment_status = 'Refunded'
            return True
        return False

    def __repr__(self):
        return f'<Booking PNR: {self.pnr}>'

class Passenger(db.Model):
    __tablename__ = 'passengers'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.Enum('Male', 'Female', 'Other'), nullable=False)
    seat_number = db.Column(db.String(10))
    berth_preference = db.Column(db.Enum('Lower', 'Middle', 'Upper', 'Side Lower', 'Side Upper', 'No Preference'), default='No Preference')

    def __repr__(self):
        return f'<Passenger {self.name}>'
