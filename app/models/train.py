
from app import db
from datetime import datetime

class Station(db.Model):
    __tablename__ = 'stations'

    id = db.Column(db.Integer, primary_key=True)
    station_code = db.Column(db.String(10), unique=True, nullable=False)
    station_name = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(50), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Station {self.station_code} - {self.station_name}>'

class Train(db.Model):
    __tablename__ = 'trains'

    id = db.Column(db.Integer, primary_key=True)
    train_number = db.Column(db.String(10), unique=True, nullable=False)
    train_name = db.Column(db.String(100), nullable=False)
    source_station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    destination_station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    departure_time = db.Column(db.Time, nullable=False)
    arrival_time = db.Column(db.Time, nullable=False)
    total_seats = db.Column(db.Integer, nullable=False)
    distance = db.Column(db.Numeric(8, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    source_station = db.relationship('Station', foreign_keys=[source_station_id])
    destination_station = db.relationship('Station', foreign_keys=[destination_station_id])
    train_classes = db.relationship('TrainClass', backref='train', lazy='dynamic')
    bookings = db.relationship('Booking', backref='train', lazy='dynamic')

    def get_duration(self):
        from datetime import datetime, timedelta
        departure = datetime.combine(datetime.today(), self.departure_time)
        arrival = datetime.combine(datetime.today(), self.arrival_time)

        if arrival < departure:
            arrival += timedelta(days=1)

        duration = arrival - departure
        hours, remainder = divmod(duration.seconds, 3600)
        minutes = remainder // 60
        return f"{hours}h {minutes}m"

    def __repr__(self):
        return f'<Train {self.train_number} - {self.train_name}>'

class TrainClass(db.Model):
    __tablename__ = 'train_classes'

    id = db.Column(db.Integer, primary_key=True)
    train_id = db.Column(db.Integer, db.ForeignKey('trains.id'), nullable=False)
    class_name = db.Column(db.Enum('SL', '3AC', '2AC', '1AC'), nullable=False)
    total_seats = db.Column(db.Integer, nullable=False)
    fare = db.Column(db.Numeric(10, 2), nullable=False)

    __table_args__ = (db.UniqueConstraint('train_id', 'class_name'),)

    def get_available_seats(self, journey_date):
        from app.models.booking import Booking
        booked_seats = Booking.query.filter_by(
            train_id=self.train_id,
            class_name=self.class_name,
            journey_date=journey_date
        ).filter(Booking.status != 'Cancelled').count()

        return max(0, self.total_seats - booked_seats)

    def __repr__(self):
        return f'<TrainClass {self.class_name} - Train {self.train_id}>'
