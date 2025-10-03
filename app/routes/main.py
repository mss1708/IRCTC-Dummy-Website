
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.train import Train, Station, TrainClass
from app.models.booking import Booking
from app import db
from datetime import datetime, date, timedelta

main = Blueprint('main', __name__)

@main.route('/')
def index():
    stations = Station.query.order_by(Station.station_name).limit(10).all()
    recent_trains = Train.query.order_by(Train.created_at.desc()).limit(5).all()
    return render_template('index.html', stations=stations, recent_trains=recent_trains)

@main.route('/search_trains')
def search_trains():
    from_station = request.args.get('from_station', '')
    to_station = request.args.get('to_station', '')
    journey_date = request.args.get('journey_date', '')

    trains = []
    if from_station and to_station and journey_date:
        # Parse journey date
        try:
            journey_date_obj = datetime.strptime(journey_date, '%Y-%m-%d').date()

            # Find stations
            from_station_obj = Station.query.filter(
                (Station.station_name.like(f'%{from_station}%')) |
                (Station.city.like(f'%{from_station}%'))
            ).first()

            to_station_obj = Station.query.filter(
                (Station.station_name.like(f'%{to_station}%')) |
                (Station.city.like(f'%{to_station}%'))
            ).first()

            if from_station_obj and to_station_obj:
                trains = Train.query.filter(
                    Train.source_station_id == from_station_obj.id,
                    Train.destination_station_id == to_station_obj.id,
                    Train.is_active == True
                ).all()

                # Add class information and availability
                for train in trains:
                    train.class_info = []
                    for train_class in train.train_classes:
                        available_seats = train_class.get_available_seats(journey_date_obj)
                        train.class_info.append({
                            'class_name': train_class.class_name,
                            'fare': train_class.fare,
                            'available_seats': available_seats,
                            'total_seats': train_class.total_seats
                        })

        except ValueError:
            flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')

    return render_template('booking/search_trains.html', 
                         trains=trains, 
                         from_station=from_station,
                         to_station=to_station,
                         journey_date=journey_date)

@main.route('/api/stations')
def api_stations():
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])

    stations = Station.query.filter(
        (Station.station_name.like(f'%{query}%')) |
        (Station.city.like(f'%{query}%'))
    ).limit(10).all()

    results = []
    for station in stations:
        results.append({
            'id': station.id,
            'code': station.station_code,
            'name': station.station_name,
            'city': station.city,
            'display': f"{station.station_name} ({station.station_code})"
        })

    return jsonify(results)

@main.route('/my_bookings')
@login_required
def my_bookings():
    page = request.args.get('page', 1, type=int)
    bookings = Booking.query.filter_by(user_id=current_user.id)\
                            .order_by(Booking.booking_date.desc())\
                            .paginate(page=page, per_page=5, error_out=False)

    return render_template('my_bookings.html', bookings=bookings)
