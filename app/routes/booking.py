from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models.train import Train, TrainClass
from app.models.booking import Booking, Passenger
from app.forms import BookingForm
from app import db
from datetime import datetime
import random
import string

booking = Blueprint('booking', __name__)

@booking.route('/book_train/<int:train_id>/<class_name>/<journey_date>')
@login_required
def book_train(train_id, class_name, journey_date):
    train = Train.query.get_or_404(train_id)
    train_class = TrainClass.query.filter_by(train_id=train_id, class_name=class_name).first_or_404()

    journey_date_obj = datetime.strptime(journey_date, '%Y-%m-%d').date()
    available_seats = train_class.get_available_seats(journey_date_obj)

    if available_seats <= 0:
        flash('No seats available for the selected class.', 'error')
        return redirect(url_for('main.search_trains'))

    form = BookingForm()
    form.train_id.data = train_id
    form.class_name.data = class_name
    form.journey_date.data = journey_date_obj

    return render_template('booking/book_ticket.html', 
                         train=train, 
                         train_class=train_class,
                         form=form,
                         available_seats=available_seats)

@booking.route('/confirm_booking', methods=['POST'])
@login_required
def confirm_booking():
    form = BookingForm()
    if form.validate_on_submit():
        # Create booking
        pnr = ''.join(random.choices(string.digits, k=10))
        while Booking.query.filter_by(pnr=pnr).first():
            pnr = ''.join(random.choices(string.digits, k=10))

        train_class = TrainClass.query.filter_by(
            train_id=form.train_id.data,
            class_name=form.class_name.data
        ).first()

        booking = Booking(
            pnr=pnr,
            user_id=current_user.id,
            train_id=form.train_id.data,
            class_name=form.class_name.data,
            journey_date=form.journey_date.data,
            total_fare=train_class.fare,
            status='Confirmed',
            payment_status='Completed'
        )

        db.session.add(booking)
        db.session.flush()  # Get booking ID

        # Create passenger
        passenger = Passenger(
            booking_id=booking.id,
            name=form.passenger_name.data,
            age=form.passenger_age.data,
            gender=form.passenger_gender.data,
            berth_preference=form.berth_preference.data
        )

        db.session.add(passenger)
        db.session.commit()

        flash(f'Booking confirmed! Your PNR is {pnr}', 'success')
        return redirect(url_for('booking.booking_details', pnr=pnr))

    flash('There was an error with your booking. Please try again.', 'error')
    return redirect(url_for('main.index'))

@booking.route('/booking_details/<pnr>')
@login_required
def booking_details(pnr):
    booking = Booking.query.filter_by(pnr=pnr, user_id=current_user.id).first_or_404()
    return render_template('booking/ticket_details.html', booking=booking)

@booking.route('/cancel_booking/<pnr>')
@login_required
def cancel_booking(pnr):
    booking = Booking.query.filter_by(pnr=pnr, user_id=current_user.id).first_or_404()

    if booking.can_cancel():
        booking.cancel_booking()
        db.session.commit()
        flash('Booking cancelled successfully.', 'success')
    else:
        flash('This booking cannot be cancelled.', 'error')

    return redirect(url_for('main.my_bookings'))