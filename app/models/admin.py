"""
Admin models for the IRCTC application.
Contains models for admin users, system logs, and administrative functions.
"""

from app import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class Admin(UserMixin, db.Model):
    """Admin user model for system administration."""
    __tablename__ = 'admins'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.Enum('super_admin', 'admin', 'operator'), default='admin')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('admins.id'))

    # Relationships
    created_admins = db.relationship('Admin', backref=db.backref('creator', remote_side=[id]))
    system_logs = db.relationship('SystemLog', backref='admin', lazy='dynamic')

    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Check if provided password matches hash."""
        return check_password_hash(self.password_hash, password)

    def has_permission(self, permission):
        """Check if admin has specific permission."""
        permissions = {
            'super_admin': [
                'manage_admins', 'manage_trains', 'manage_stations', 
                'manage_bookings', 'view_reports', 'system_config'
            ],
            'admin': [
                'manage_trains', 'manage_stations', 'manage_bookings', 'view_reports'
            ],
            'operator': [
                'view_bookings', 'cancel_bookings', 'view_reports'
            ]
        }
        return permission in permissions.get(self.role, [])

    def update_last_login(self):
        """Update last login timestamp."""
        self.last_login = datetime.utcnow()
        db.session.commit()

    def __repr__(self):
        return f'<Admin {self.username}>'


class SystemLog(db.Model):
    """System activity log model."""
    __tablename__ = 'system_logs'

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.id'))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))  # train, booking, user, etc.
    entity_id = db.Column(db.Integer)
    description = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<SystemLog {self.action} by Admin {self.admin_id}>'


class SystemConfig(db.Model):
    """System configuration model."""
    __tablename__ = 'system_config'

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.Text)
    updated_by = db.Column(db.Integer, db.ForeignKey('admins.id'))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    updater = db.relationship('Admin', backref='config_updates')

    @staticmethod
    def get_config(key, default=None):
        """Get configuration value by key."""
        config = SystemConfig.query.filter_by(key=key).first()
        return config.value if config else default

    @staticmethod
    def set_config(key, value, description=None, admin_id=None):
        """Set configuration value."""
        config = SystemConfig.query.filter_by(key=key).first()

        if config:
            config.value = value
            if description:
                config.description = description
            config.updated_by = admin_id
            config.updated_at = datetime.utcnow()
        else:
            config = SystemConfig(
                key=key,
                value=value,
                description=description,
                updated_by=admin_id
            )
            db.session.add(config)

        db.session.commit()
        return config

    def __repr__(self):
        return f'<SystemConfig {self.key}>'


class TrainRoute(db.Model):
    """Train route model for managing intermediate stations."""
    __tablename__ = 'train_routes'

    id = db.Column(db.Integer, primary_key=True)
    train_id = db.Column(db.Integer, db.ForeignKey('trains.id'), nullable=False)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    sequence_number = db.Column(db.Integer, nullable=False)
    arrival_time = db.Column(db.Time)
    departure_time = db.Column(db.Time)
    halt_duration = db.Column(db.Integer, default=2)  # minutes
    distance_from_source = db.Column(db.Numeric(8, 2))
    platform_number = db.Column(db.String(10))
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    train = db.relationship('Train', backref='route_stations')
    station = db.relationship('Station', backref='train_routes')

    __table_args__ = (
        db.UniqueConstraint('train_id', 'station_id'),
        db.UniqueConstraint('train_id', 'sequence_number'),
    )

    def __repr__(self):
        return f'<TrainRoute Train:{self.train_id} Station:{self.station_id} Seq:{self.sequence_number}>'


class BookingAudit(db.Model):
    """Booking audit trail model."""
    __tablename__ = 'booking_audit'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    action = db.Column(db.Enum('created', 'modified', 'cancelled', 'refunded'), nullable=False)
    old_status = db.Column(db.String(50))
    new_status = db.Column(db.String(50))
    reason = db.Column(db.Text)
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    booking = db.relationship('Booking', backref='audit_trail')
    admin = db.relationship('Admin', backref='booking_audits')
    user = db.relationship('User', backref='booking_audits')

    def __repr__(self):
        return f'<BookingAudit {self.action} for Booking {self.booking_id}>'


class TrainMaintenance(db.Model):
    """Train maintenance schedule model."""
    __tablename__ = 'train_maintenance'

    id = db.Column(db.Integer, primary_key=True)
    train_id = db.Column(db.Integer, db.ForeignKey('trains.id'), nullable=False)
    maintenance_type = db.Column(db.Enum('scheduled', 'emergency', 'repair'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    cost = db.Column(db.Numeric(10, 2))
    status = db.Column(db.Enum('planned', 'in_progress', 'completed', 'cancelled'), default='planned')
    created_by = db.Column(db.Integer, db.ForeignKey('admins.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    train = db.relationship('Train', backref='maintenance_records')
    created_by_admin = db.relationship('Admin', backref='maintenance_schedules')

    def is_active_on_date(self, check_date):
        """Check if maintenance is active on given date."""
        return self.start_date <= check_date <= self.end_date and self.status in ['planned', 'in_progress']

    def __repr__(self):
        return f'<TrainMaintenance Train:{self.train_id} {self.maintenance_type} {self.start_date}>'


class DailyReport(db.Model):
    """Daily system reports model."""
    __tablename__ = 'daily_reports'

    id = db.Column(db.Integer, primary_key=True)
    report_date = db.Column(db.Date, unique=True, nullable=False)
    total_bookings = db.Column(db.Integer, default=0)
    total_cancellations = db.Column(db.Integer, default=0)
    total_revenue = db.Column(db.Numeric(12, 2), default=0)
    new_users = db.Column(db.Integer, default=0)
    active_trains = db.Column(db.Integer, default=0)
    system_errors = db.Column(db.Integer, default=0)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    generated_by = db.Column(db.Integer, db.ForeignKey('admins.id'))

    # Relationships
    generator = db.relationship('Admin', backref='generated_reports')

    @staticmethod
    def generate_report(report_date, admin_id=None):
        """Generate daily report for given date."""
        from app.models.booking import Booking
        from app.models.user import User
        from app.models.train import Train

        # Check if report already exists
        existing_report = DailyReport.query.filter_by(report_date=report_date).first()
        if existing_report:
            return existing_report

        # Calculate metrics
        bookings_count = Booking.query.filter(
            db.func.date(Booking.booking_date) == report_date
        ).count()

        cancellations_count = Booking.query.filter(
            db.func.date(Booking.booking_date) == report_date,
            Booking.status == 'Cancelled'
        ).count()

        revenue = db.session.query(db.func.sum(Booking.total_fare)).filter(
            db.func.date(Booking.booking_date) == report_date,
            Booking.payment_status == 'Completed'
        ).scalar() or 0

        new_users_count = User.query.filter(
            db.func.date(User.created_at) == report_date
        ).count()

        active_trains_count = Train.query.filter_by(is_active=True).count()

        # Create report
        report = DailyReport(
            report_date=report_date,
            total_bookings=bookings_count,
            total_cancellations=cancellations_count,
            total_revenue=revenue,
            new_users=new_users_count,
            active_trains=active_trains_count,
            generated_by=admin_id
        )

        db.session.add(report)
        db.session.commit()

        return report

    def __repr__(self):
        return f'<DailyReport {self.report_date}>'
