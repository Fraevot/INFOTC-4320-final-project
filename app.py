from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)

# App config
app.config['SECRET_KEY'] = 'dahsecret'
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'reservations.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Login config
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

# Admin database model
class Admin(UserMixin, db.Model):
    __tablename__ = 'admins'

    username = db.Column(db.Text, primary_key=True)
    password = db.Column(db.Text, nullable=False)

    def get_id(self):
        return self.username

# Reservation database model
class Reservation(db.Model):
    __tablename__ = 'reservations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    passenger_name = db.Column('passengerName', db.Text, nullable=False)
    seat_row = db.Column('seatRow', db.Integer, nullable=False)
    seat_column = db.Column('seatColumn', db.Integer, nullable=False)
    reservation_code = db.Column('eTicketNumber', db.Text, nullable=False)
    created = db.Column(db.DateTime, nullable=False,
                        server_default=db.func.current_timestamp())

    @property
    def first_name(self):
        return self.passenger_name.split(' ', 1)[0]

    @property
    def last_name(self):
        parts = self.passenger_name.split(' ', 1)
        return parts[1] if len(parts) > 1 else ''

    @property
    def price(self):
        return get_cost_matrix()[self.seat_row][self.seat_column]

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, (user_id))

# Cost matrix
def get_cost_matrix():
    cost_matrix = [[100, 75, 50, 100] for row in range(12)]
    return cost_matrix

# Create db and admin
def initialize_database():
    with app.app_context():
        db.create_all()

        admin = Admin.query.filter_by(username='admin').first()

        if not admin:
            hashed_password = generate_password_hash('password')
            new_admin = Admin(
                username='admin',
                password=hashed_password
            )
            db.session.add(new_admin)
            db.session.commit()

# Main menu
@app.route('/')
def index():
    return render_template('index.html')

# Admin login page
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        admin = Admin.query.filter_by(username=username).first()

        if admin and check_password_hash(admin.password, password):
            login_user(admin)
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))

        flash('Invalid username or password.', 'danger')

    return render_template('admin_login.html')

# Administrator dashboard
@app.route('/admin-dashboard')
@login_required
def admin_dashboard():

    reservations = Reservation.query.all()

    total_sales = sum(
        reservation.price for reservation in reservations
    )

    # Seating chart
    seating_chart = []

    for row in range(12):
        seats = []

        for column in range(4):

            reservation = Reservation.query.filter_by(
                seat_row=row + 1,
                seat_column=column + 1
            ).first()

            seats.append({
                'row': row + 1,
                'column': column + 1,
                'occupied': reservation is not None
            })

        seating_chart.append(seats)

    return render_template(
        'admin_dashboard.html',
        reservations=reservations,
        total_sales=total_sales,
        seating_chart=seating_chart
        )

# Delete reservation
@app.route('/delete-reservation/<int:reservation_id>', methods=['POST'])
@login_required
def delete_reservation(reservation_id):

    reservation = db.session.get(Reservation, reservation_id)

    if reservation:
        db.session.delete(reservation)
        db.session.commit()
        flash('Reservation successfully deleted.', 'success')
    else:
        flash('Reservation not found.', 'danger')
    
    return redirect(url_for('admin_dashboard'))

# Admin logout
@app.route('/admin-logout')
@login_required
def admin_logout():

    logout_user()
    flash('You have successfully logged out.', 'success')

    return redirect(url_for('index'))

if __name__ == '__main__':
    initialize_database()
    app.run(debug=True)