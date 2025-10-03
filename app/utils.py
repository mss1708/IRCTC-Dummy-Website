"""
Utility functions for the IRCTC Flask application.
Contains helper functions for common operations like PNR generation,
fare calculations, date/time utilities, and data validation.
"""

import random
import string
import re
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash
from flask import current_app
import secrets


def generate_pnr():
    """
    Generate a unique 10-digit PNR number.
    Returns a string of 10 random digits.
    """
    return ''.join(random.choices(string.digits, k=10))


def generate_seat_number(class_name, coach_number=None):
    """
    Generate seat number based on train class.

    Args:
        class_name (str): Train class (SL, 3AC, 2AC, 1AC)
        coach_number (int): Optional coach number

    Returns:
        str: Generated seat number
    """
    if not coach_number:
        coach_number = random.randint(1, 10)

    seat_patterns = {
        'SL': ['L', 'M', 'U', 'SL', 'SU'],  # Lower, Middle, Upper, Side Lower, Side Upper
        '3AC': ['L', 'M', 'U', 'SL', 'SU'],
        '2AC': ['L', 'U', 'SL', 'SU'],  # No middle berth in 2AC
        '1AC': ['L', 'U'],  # Only Lower and Upper in 1AC
    }

    berth_type = random.choice(seat_patterns.get(class_name, ['L', 'U']))
    seat_num = random.randint(1, 72)  # Typical seat numbers per coach

    return f"{class_name}{coach_number}-{seat_num}{berth_type}"


def calculate_age(birth_date):
    """
    Calculate age from birth date.

    Args:
        birth_date (date): Date of birth

    Returns:
        int: Age in years
    """
    if not isinstance(birth_date, date):
        return None

    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


def validate_phone_number(phone):
    """
    Validate Indian phone number format.

    Args:
        phone (str): Phone number to validate

    Returns:
        bool: True if valid, False otherwise
    """
    pattern = r'^[6-9]\d{9}$'  # Indian mobile number pattern
    return bool(re.match(pattern, phone.replace('+91', '').replace('-', '').replace(' ', '')))


def validate_email(email):
    """
    Validate email format.

    Args:
        email (str): Email to validate

    Returns:
        bool: True if valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def format_currency(amount):
    """
    Format currency amount in Indian format.

    Args:
        amount (float): Amount to format

    Returns:
        str: Formatted currency string
    """
    return f"₹{amount:,.2f}"


def format_duration(departure_time, arrival_time):
    """
    Calculate and format journey duration.

    Args:
        departure_time (time): Departure time
        arrival_time (time): Arrival time

    Returns:
        str: Formatted duration (e.g., "15h 30m")
    """
    # Convert time objects to datetime for calculation
    dep = datetime.combine(date.today(), departure_time)
    arr = datetime.combine(date.today(), arrival_time)

    # Handle next day arrival
    if arr < dep:
        arr += timedelta(days=1)

    duration = arr - dep
    hours, remainder = divmod(duration.seconds, 3600)
    minutes = remainder // 60

    return f"{hours}h {minutes}m"


def get_journey_status(journey_date, current_status='Confirmed'):
    """
    Determine journey status based on date and current status.

    Args:
        journey_date (date): Date of journey
        current_status (str): Current booking status

    Returns:
        str: Journey status description
    """
    today = date.today()

    if current_status == 'Cancelled':
        return 'Cancelled'

    if journey_date < today:
        return 'Completed'
    elif journey_date == today:
        return 'Today'
    else:
        days_remaining = (journey_date - today).days
        if days_remaining == 1:
            return 'Tomorrow'
        else:
            return f'In {days_remaining} days'


def can_cancel_booking(journey_date, booking_date=None, hours_before=4):
    """
    Check if booking can be cancelled based on journey date and cancellation rules.

    Args:
        journey_date (date): Date of journey
        booking_date (datetime): When booking was made (optional)
        hours_before (int): Hours before journey when cancellation is allowed

    Returns:
        bool: True if cancellation is allowed
    """
    now = datetime.now()
    journey_datetime = datetime.combine(journey_date, datetime.min.time())

    # Check if journey is in the future and within cancellation window
    time_difference = journey_datetime - now
    hours_remaining = time_difference.total_seconds() / 3600

    return hours_remaining > hours_before


def generate_ticket_number():
    """
    Generate a unique ticket number.

    Returns:
        str: Ticket number in format YYYYMMDD-XXXXXX
    """
    today = datetime.now()
    date_part = today.strftime('%Y%m%d')
    random_part = ''.join(random.choices(string.digits, k=6))

    return f"{date_part}-{random_part}"


def sanitize_station_name(station_name):
    """
    Sanitize station name for search operations.

    Args:
        station_name (str): Station name to sanitize

    Returns:
        str: Sanitized station name
    """
    if not station_name:
        return ''

    # Remove extra spaces and convert to title case
    sanitized = ' '.join(station_name.strip().split())
    return sanitized.title()


def get_class_display_name(class_code):
    """
    Get display name for train class code.

    Args:
        class_code (str): Class code (SL, 3AC, 2AC, 1AC)

    Returns:
        str: Human-readable class name
    """
    class_names = {
        'SL': 'Sleeper Class',
        '3AC': 'Third AC',
        '2AC': 'Second AC', 
        '1AC': 'First AC',
        'CC': 'Chair Car',
        'EC': 'Executive Class'
    }

    return class_names.get(class_code, class_code)


def calculate_refund_amount(total_fare, cancellation_charges=None):
    """
    Calculate refund amount after deducting cancellation charges.

    Args:
        total_fare (float): Original ticket fare
        cancellation_charges (float): Optional cancellation charges

    Returns:
        float: Refund amount
    """
    if cancellation_charges is None:
        # Default cancellation charges based on fare
        if total_fare <= 500:
            cancellation_charges = 60
        elif total_fare <= 1000:
            cancellation_charges = 120
        else:
            cancellation_charges = min(240, total_fare * 0.1)  # 10% or max 240

    refund = max(0, total_fare - cancellation_charges)
    return round(refund, 2)


def get_berth_preference_display(preference):
    """
    Get display name for berth preference.

    Args:
        preference (str): Berth preference code

    Returns:
        str: Human-readable preference name
    """
    preferences = {
        'Lower': 'Lower Berth',
        'Middle': 'Middle Berth',
        'Upper': 'Upper Berth',
        'Side Lower': 'Side Lower',
        'Side Upper': 'Side Upper',
        'No Preference': 'No Preference'
    }

    return preferences.get(preference, preference)


def generate_secure_token(length=32):
    """
    Generate a secure random token.

    Args:
        length (int): Length of token

    Returns:
        str: Secure random token
    """
    return secrets.token_urlsafe(length)


def log_user_activity(user_id, activity, details=None):
    """
    Log user activity for audit purposes.

    Args:
        user_id (int): User ID
        activity (str): Activity description
        details (dict): Optional activity details
    """
    # In a real application, this would write to a log file or database
    timestamp = datetime.now().isoformat()
    log_entry = f"[{timestamp}] User {user_id}: {activity}"

    if details:
        log_entry += f" - Details: {details}"

    # Log to application logger
    current_app.logger.info(log_entry)


def parse_train_number(train_number):
    """
    Parse and validate train number format.

    Args:
        train_number (str): Train number to parse

    Returns:
        dict: Parsed train information
    """
    if not train_number or not train_number.isdigit():
        return {'valid': False, 'error': 'Invalid train number format'}

    # Indian Railways train numbering system
    first_digit = int(train_number[0])
    train_info = {
        'valid': True,
        'number': train_number,
        'type': 'Unknown'
    }

    if first_digit == 1:
        train_info['type'] = 'Rajdhani/Shatabdi/Duronto'
    elif first_digit == 2:
        train_info['type'] = 'Rajdhani/Shatabdi'
    elif first_digit in [5, 6]:
        train_info['type'] = 'Passenger'
    elif first_digit in [7, 8]:
        train_info['type'] = 'Mixed'
    else:
        train_info['type'] = 'Express/Mail'

    return train_info


def get_distance_fare_multiplier(distance_km):
    """
    Get fare multiplier based on distance (for dynamic pricing).

    Args:
        distance_km (float): Distance in kilometers

    Returns:
        float: Fare multiplier
    """
    if distance_km <= 100:
        return 1.0
    elif distance_km <= 500:
        return 1.1
    elif distance_km <= 1000:
        return 1.2
    else:
        return 1.3


def format_train_schedule_time(time_obj, show_next_day=False):
    """
    Format train schedule time with optional next day indicator.

    Args:
        time_obj (time): Time object
        show_next_day (bool): Whether to show +1 for next day

    Returns:
        str: Formatted time string
    """
    formatted_time = time_obj.strftime('%H:%M')

    if show_next_day:
        formatted_time += '+1'

    return formatted_time


# Pagination helper
def paginate_results(query, page, per_page=10):
    """
    Helper function for paginating query results.

    Args:
        query: SQLAlchemy query object
        page (int): Current page number
        per_page (int): Results per page

    Returns:
        Pagination object
    """
    return query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )


# Date and time utilities
def get_next_working_day(start_date=None):
    """
    Get the next working day (excluding weekends).

    Args:
        start_date (date): Starting date (default: today)

    Returns:
        date: Next working day
    """
    if start_date is None:
        start_date = date.today()

    next_day = start_date + timedelta(days=1)

    # Skip weekends (Saturday=5, Sunday=6)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)

    return next_day


def is_valid_journey_date(journey_date, advance_days=120):
    """
    Validate if journey date is within booking window.

    Args:
        journey_date (date): Proposed journey date
        advance_days (int): Maximum advance booking days

    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(journey_date, date):
        return False, "Invalid date format"

    today = date.today()

    if journey_date < today:
        return False, "Journey date cannot be in the past"

    max_booking_date = today + timedelta(days=advance_days)
    if journey_date > max_booking_date:
        return False, f"Bookings allowed only {advance_days} days in advance"

    return True, "Valid date"
