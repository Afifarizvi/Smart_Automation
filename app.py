from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'smart_parking_secret_key'
base_dir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(base_dir, 'parking.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class ParkingSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.String(10), unique=True, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    is_occupied = db.Column(db.Boolean, default=False)
    ev_available = db.Column(db.Boolean, default=False)
    price = db.Column(db.Integer, default=30)  # price in INR
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80))
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slot.id'))
    ev_charging = db.Column(db.Boolean, default=False)
    amount = db.Column(db.Integer)
    status = db.Column(db.String(30), default="booked")  # booked, paid, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Routes
# Welcome page
@app.route('/')
def welcome():
    return render_template('welcome.html')

# User Entry / Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        session['user'] = username
        return redirect(url_for('map_view'))
    return render_template('login.html')


@app.route('/map')
def map_view():
    slots = ParkingSlot.query.all()
    slots_data = [
        {
            "id": s.id,
            "slot_number": s.slot_number,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "is_occupied": s.is_occupied,
            "ev_available": s.ev_available,
            "price": s.price
        }
        for s in slots
    ]
    return render_template('map.html', slots=slots_data)


@app.route('/book/<int:slot_id>', methods=['GET', 'POST'])
def book_slot(slot_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    slot = ParkingSlot.query.get_or_404(slot_id)
    if request.method == 'POST':
        ev_option = request.form.get('ev_option') == 'on'
        # simple price: base + ev surcharge
        amount = slot.price + (50 if ev_option and slot.ev_available else 0)
        # mark slot occupied
        slot.is_occupied = True
        db.session.add(slot)
        booking = Booking(
            username=session['user'],
            slot_id=slot.id,
            ev_charging=ev_option and slot.ev_available,
            amount=amount,
            status='booked'
        )
        db.session.add(booking)
        db.session.commit()
        session['booking_id'] = booking.id
        return redirect(url_for('navigation', slot_id=slot.id))
    return render_template('booking.html', slot=slot)

@app.route('/navigation/<int:slot_id>')
def navigation(slot_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    slot = ParkingSlot.query.get_or_404(slot_id)
    booking_id = session.get('booking_id')
    return render_template('navigation.html', slot=slot, booking_id=booking_id)

@app.route('/payment/<int:slot_id>', methods=['GET', 'POST'])
def payment(slot_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    slot = ParkingSlot.query.get_or_404(slot_id)
    booking_id = session.get('booking_id')
    booking = Booking.query.get(booking_id) if booking_id else None
    if not booking:
        flash("No booking found. Please book a slot first.", "error")
        return redirect(url_for('map_view'))

    if request.method == 'POST':
        method = request.form.get('method')
        # Mock payment processing
        booking.status = 'paid'
        db.session.add(booking)
        db.session.commit()
        # If booking had EV charging, we'll simulate that charging session is shown in rewards
        return redirect(url_for('rewards'))

    return render_template('payment.html', slot=slot, booking=booking)

@app.route('/rewards')
def rewards():
    if 'user' not in session:
        return redirect(url_for('login'))
    # Simple mock points logic: show 50 points for every paid booking with ev or if user carpools (not implemented)
    booking_id = session.get('booking_id')
    booking = Booking.query.get(booking_id) if booking_id else None
    points = 0
    reasons = []
    if booking and booking.status == 'paid':
        points += 50
        reasons.append('Paid booking')
        if booking.ev_charging:
            points += 25
            reasons.append('Used EV charging')
    return render_template('rewards.html', points=points, reasons=reasons)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# Setup default data
def seed_data():
    if ParkingSlot.query.count() == 0:
        sample = [
            {'slot_number': 'P1', 'latitude': 28.6139, 'longitude': 77.2090, 'ev_available': True, 'price': 40},
            {'slot_number': 'P2', 'latitude': 28.6143, 'longitude': 77.2086, 'ev_available': False, 'price': 30},
            {'slot_number': 'P3', 'latitude': 28.6151, 'longitude': 77.2078, 'ev_available': True, 'price': 45},
            {'slot_number': 'P4', 'latitude': 28.6128, 'longitude': 77.2105, 'ev_available': False, 'price': 25},
            {'slot_number': 'P5', 'latitude': 28.6132, 'longitude': 77.2065, 'ev_available': True, 'price': 50},
        ]
        for s in sample:
            slot = ParkingSlot(
                slot_number=s['slot_number'],
                latitude=s['latitude'],
                longitude=s['longitude'],
                ev_available=s['ev_available'],
                price=s['price']
            )
            db.session.add(slot)
        db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True)
