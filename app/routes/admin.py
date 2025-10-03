"""
Admin routes for the IRCTC application.
Handles all administrative functions including user management,
train operations, booking management, and system reports.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps
from app import db
from app.models.admin import Admin, SystemLog, SystemConfig, TrainRoute, BookingAudit, DailyReport
from app.models.user import User
from app.models.train import Train, Station, TrainClass
from app.models.booking import Booking, Passenger
from app.forms import AdminLoginForm, TrainForm, StationForm
from datetime import datetime, date, timedelta
import csv
from io import StringIO
from flask import make_response

admin = Blueprint('admin', __name__)


def admin_required(role='admin'):
    """Decorator to require admin access with specific role."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Admin login required.', 'error')
                return redirect(url_for('admin.login'))

            if not isinstance(current_user, Admin):
                flash('Admin access required.', 'error')
                return redirect(url_for('main.index'))

            if not current_user.has_permission('view_admin_panel'):
                flash('Insufficient permissions.', 'error')
                return redirect(url_for('main.index'))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def log_admin_action(action, entity_type=None, entity_id=None, description=None):
    """Log admin action to system logs."""
    log = SystemLog(
        admin_id=current_user.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        description=description,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')
    )
    db.session.add(log)
    db.session.commit()


@admin.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login page."""
    if current_user.is_authenticated and isinstance(current_user, Admin):
        return redirect(url_for('admin.dashboard'))

    form = AdminLoginForm()
    if form.validate_on_submit():
        admin_user = Admin.query.filter_by(email=form.email.data).first()

        if admin_user and admin_user.check_password(form.password.data) and admin_user.is_active:
            from flask_login import login_user
            login_user(admin_user)
            admin_user.update_last_login()

            log_admin_action('admin_login', description=f'Admin login: {admin_user.username}')
            flash('Admin login successful!', 'success')

            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/admin'):
                next_page = url_for('admin.dashboard')
            return redirect(next_page)

        flash('Invalid admin credentials or account disabled.', 'error')

    return render_template('admin/login.html', form=form)


@admin.route('/logout')
@admin_required()
def logout():
    """Admin logout."""
    log_admin_action('admin_logout', description=f'Admin logout: {current_user.username}')
    from flask_login import logout_user
    logout_user()
    flash('Admin logged out successfully.', 'info')
    return redirect(url_for('admin.login'))


@admin.route('/dashboard')
@admin_required()
def dashboard():
    """Admin dashboard with key metrics."""
    # Get dashboard statistics
    today = date.today()

    stats = {
        'total_users': User.query.count(),
        'total_trains': Train.query.filter_by(is_active=True).count(),
        'total_stations': Station.query.count(),
        'today_bookings': Booking.query.filter(
            db.func.date(Booking.booking_date) == today
        ).count(),
        'pending_bookings': Booking.query.filter_by(payment_status='Pending').count(),
        'total_revenue': db.session.query(db.func.sum(Booking.total_fare)).filter(
            Booking.payment_status == 'Completed'
        ).scalar() or 0
    }

    # Recent bookings
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(10).all()

    # Recent system logs
    recent_logs = SystemLog.query.order_by(SystemLog.created_at.desc()).limit(10).all()

    log_admin_action('view_dashboard', description='Accessed admin dashboard')

    return render_template('admin/dashboard.html', 
                         stats=stats, 
                         recent_bookings=recent_bookings,
                         recent_logs=recent_logs)


@admin.route('/users')
@admin_required()
def manage_users():
    """Manage system users."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    query = User.query
    if search:
        query = query.filter(
            (User.username.like(f'%{search}%')) |
            (User.email.like(f'%{search}%')) |
            (User.first_name.like(f'%{search}%')) |
            (User.last_name.like(f'%{search}%'))
        )

    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    log_admin_action('view_users', description=f'Viewed users list (search: {search})')

    return render_template('admin/users.html', users=users, search=search)


@admin.route('/users/<int:user_id>/toggle-status')
@admin_required()
def toggle_user_status(user_id):
    """Toggle user active status."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()

    status = 'activated' if user.is_active else 'deactivated'
    log_admin_action('toggle_user_status', 'user', user_id, 
                    f'User {user.username} {status}')

    flash(f'User {user.username} has been {status}.', 'success')
    return redirect(url_for('admin.manage_users'))


@admin.route('/trains')
@admin_required()
def manage_trains():
    """Manage trains."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    query = Train.query
    if search:
        query = query.filter(
            (Train.train_number.like(f'%{search}%')) |
            (Train.train_name.like(f'%{search}%'))
        )

    trains = query.order_by(Train.train_number).paginate(
        page=page, per_page=15, error_out=False
    )

    log_admin_action('view_trains', description=f'Viewed trains list (search: {search})')

    return render_template('admin/trains.html', trains=trains, search=search)


@admin.route('/trains/add', methods=['GET', 'POST'])
@admin_required()
def add_train():
    """Add new train."""
    form = TrainForm()

    if form.validate_on_submit():
        train = Train(
            train_number=form.train_number.data,
            train_name=form.train_name.data,
            source_station_id=form.source_station.data,
            destination_station_id=form.destination_station.data,
            departure_time=form.departure_time.data,
            arrival_time=form.arrival_time.data,
            total_seats=form.total_seats.data,
            distance=form.distance.data
        )

        db.session.add(train)
        db.session.flush()  # Get train ID

        # Add train classes
        for class_data in form.train_classes.data:
            if class_data['class_name'] and class_data['total_seats'] and class_data['fare']:
                train_class = TrainClass(
                    train_id=train.id,
                    class_name=class_data['class_name'],
                    total_seats=class_data['total_seats'],
                    fare=class_data['fare']
                )
                db.session.add(train_class)

        db.session.commit()

        log_admin_action('add_train', 'train', train.id, 
                        f'Added train {train.train_number} - {train.train_name}')

        flash(f'Train {train.train_number} added successfully!', 'success')
        return redirect(url_for('admin.manage_trains'))

    return render_template('admin/add_train.html', form=form)


@admin.route('/trains/<int:train_id>/edit', methods=['GET', 'POST'])
@admin_required()
def edit_train(train_id):
    """Edit existing train."""
    train = Train.query.get_or_404(train_id)
    form = TrainForm(obj=train)

    if form.validate_on_submit():
        form.populate_obj(train)
        db.session.commit()

        log_admin_action('edit_train', 'train', train_id, 
                        f'Modified train {train.train_number}')

        flash(f'Train {train.train_number} updated successfully!', 'success')
        return redirect(url_for('admin.manage_trains'))

    return render_template('admin/edit_train.html', form=form, train=train)


@admin.route('/trains/<int:train_id>/toggle-status')
@admin_required()
def toggle_train_status(train_id):
    """Toggle train active status."""
    train = Train.query.get_or_404(train_id)
    train.is_active = not train.is_active
    db.session.commit()

    status = 'activated' if train.is_active else 'deactivated'
    log_admin_action('toggle_train_status', 'train', train_id, 
                    f'Train {train.train_number} {status}')

    flash(f'Train {train.train_number} has been {status}.', 'success')
    return redirect(url_for('admin.manage_trains'))


@admin.route('/stations')
@admin_required()
def manage_stations():
    """Manage stations."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    query = Station.query
    if search:
        query = query.filter(
            (Station.station_name.like(f'%{search}%')) |
            (Station.station_code.like(f'%{search}%')) |
            (Station.city.like(f'%{search}%'))
        )

    stations = query.order_by(Station.station_code).paginate(
        page=page, per_page=20, error_out=False
    )

    log_admin_action('view_stations', description=f'Viewed stations list (search: {search})')

    return render_template('admin/stations.html', stations=stations, search=search)


@admin.route('/stations/add', methods=['GET', 'POST'])
@admin_required()
def add_station():
    """Add new station."""
    form = StationForm()

    if form.validate_on_submit():
        station = Station(
            station_code=form.station_code.data.upper(),
            station_name=form.station_name.data,
            city=form.city.data,
            state=form.state.data
        )

        db.session.add(station)
        db.session.commit()

        log_admin_action('add_station', 'station', station.id, 
                        f'Added station {station.station_code} - {station.station_name}')

        flash(f'Station {station.station_code} added successfully!', 'success')
        return redirect(url_for('admin.manage_stations'))

    return render_template('admin/add_station.html', form=form)


@admin.route('/bookings')
@admin_required()
def manage_bookings():
    """Manage bookings."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    status = request.args.get('status', '')

    query = Booking.query

    if search:
        query = query.filter(Booking.pnr.like(f'%{search}%'))

    if status:
        query = query.filter_by(status=status)

    bookings = query.order_by(Booking.booking_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    log_admin_action('view_bookings', description=f'Viewed bookings (search: {search}, status: {status})')

    return render_template('admin/bookings.html', bookings=bookings, search=search, status=status)


@admin.route('/bookings/<pnr>/cancel')
@admin_required()
def cancel_booking_admin(pnr):
    """Cancel booking as admin."""
    booking = Booking.query.filter_by(pnr=pnr).first_or_404()

    if booking.status == 'Cancelled':
        flash('Booking is already cancelled.', 'warning')
        return redirect(url_for('admin.manage_bookings'))

    old_status = booking.status
    booking.status = 'Cancelled'
    booking.payment_status = 'Refunded'

    # Create audit record
    audit = BookingAudit(
        booking_id=booking.id,
        action='cancelled',
        old_status=old_status,
        new_status='Cancelled',
        reason='Cancelled by admin',
        admin_id=current_user.id
    )

    db.session.add(audit)
    db.session.commit()

    log_admin_action('cancel_booking', 'booking', booking.id, 
                    f'Cancelled booking {pnr}')

    flash(f'Booking {pnr} cancelled successfully.', 'success')
    return redirect(url_for('admin.manage_bookings'))


@admin.route('/reports')
@admin_required()
def reports():
    """System reports dashboard."""
    # Get date range from request
    end_date = request.args.get('end_date', date.today().strftime('%Y-%m-%d'))
    start_date = request.args.get('start_date', 
                                 (date.today() - timedelta(days=30)).strftime('%Y-%m-%d'))

    # Generate summary statistics
    bookings_summary = db.session.query(
        db.func.count(Booking.id).label('total_bookings'),
        db.func.sum(Booking.total_fare).label('total_revenue'),
        db.func.count(db.case([(Booking.status == 'Cancelled', 1)])).label('cancelled_bookings')
    ).filter(
        db.func.date(Booking.booking_date).between(start_date, end_date)
    ).first()

    # Popular trains
    popular_trains = db.session.query(
        Train.train_number,
        Train.train_name,
        db.func.count(Booking.id).label('booking_count')
    ).join(Booking).filter(
        db.func.date(Booking.booking_date).between(start_date, end_date)
    ).group_by(Train.id).order_by(db.desc('booking_count')).limit(10).all()

    log_admin_action('view_reports', description=f'Viewed reports for {start_date} to {end_date}')

    return render_template('admin/reports.html', 
                         bookings_summary=bookings_summary,
                         popular_trains=popular_trains,
                         start_date=start_date,
                         end_date=end_date)


@admin.route('/reports/export/<report_type>')
@admin_required()
def export_report(report_type):
    """Export reports as CSV."""
    output = StringIO()
    writer = csv.writer(output)

    if report_type == 'bookings':
        # Export bookings report
        writer.writerow(['PNR', 'Train Number', 'Train Name', 'User Email', 'Journey Date', 
                        'Booking Date', 'Status', 'Total Fare', 'Payment Status'])

        bookings = Booking.query.join(Train).join(User).all()
        for booking in bookings:
            writer.writerow([
                booking.pnr,
                booking.train.train_number,
                booking.train.train_name,
                booking.user.email,
                booking.journey_date.strftime('%Y-%m-%d'),
                booking.booking_date.strftime('%Y-%m-%d %H:%M'),
                booking.status,
                booking.total_fare,
                booking.payment_status
            ])

    elif report_type == 'users':
        # Export users report
        writer.writerow(['Username', 'Email', 'Full Name', 'Phone', 'Registration Date', 'Active'])

        users = User.query.all()
        for user in users:
            writer.writerow([
                user.username,
                user.email,
                user.get_full_name(),
                user.phone,
                user.created_at.strftime('%Y-%m-%d'),
                'Yes' if user.is_active else 'No'
            ])

    # Create CSV response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename={report_type}_report.csv'

    log_admin_action('export_report', description=f'Exported {report_type} report')

    return response


@admin.route('/system-logs')
@admin_required()
def system_logs():
    """View system logs."""
    page = request.args.get('page', 1, type=int)
    action_filter = request.args.get('action', '')
    admin_filter = request.args.get('admin_id', '')

    query = SystemLog.query

    if action_filter:
        query = query.filter(SystemLog.action.like(f'%{action_filter}%'))

    if admin_filter:
        query = query.filter_by(admin_id=admin_filter)

    logs = query.order_by(SystemLog.created_at.desc()).paginate(
        page=page, per_page=50, error_out=False
    )

    # Get list of admins for filter dropdown
    admins = Admin.query.all()

    return render_template('admin/system_logs.html', 
                         logs=logs, 
                         admins=admins,
                         action_filter=action_filter,
                         admin_filter=admin_filter)


@admin.route('/api/dashboard-stats')
@admin_required()
def api_dashboard_stats():
    """API endpoint for dashboard statistics."""
    today = date.today()

    stats = {
        'today_bookings': Booking.query.filter(
            db.func.date(Booking.booking_date) == today
        ).count(),
        'today_revenue': db.session.query(db.func.sum(Booking.total_fare)).filter(
            db.func.date(Booking.booking_date) == today,
            Booking.payment_status == 'Completed'
        ).scalar() or 0,
        'pending_bookings': Booking.query.filter_by(payment_status='Pending').count(),
        'active_users': User.query.filter_by(is_active=True).count()
    }

    return jsonify(stats)
