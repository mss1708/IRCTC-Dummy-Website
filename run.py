import os
from flask.cli import with_appcontext
import click
from app import create_app, db
from app.models.user import User
from app.models.train import Train, Station, TrainClass
from app.models.booking import Booking, Passenger

app = create_app(os.getenv('FLASK_ENV', 'default'))

@app.cli.command()
@with_appcontext
def init_db():
    """Initialize the database."""
    db.create_all()
    click.echo('Database initialized.')

@app.cli.command()
@with_appcontext
def create_admin():
    """Create an admin user."""
    admin = User(
        username='admin',
        email='admin@irctc.com',
        first_name='System',
        last_name='Administrator',
        phone='9999999999'
    )
    admin.set_password('admin123')

    db.session.add(admin)
    db.session.commit()
    click.echo('Admin user created.')

@app.cli.command()
@with_appcontext
def seed_data():
    """Seed the database with sample data."""
    # This would populate the database with sample stations and trains

    click.echo('Sample data seeded.')

# Run the Flask app on a custom port if executed directly
if __name__ == "__main__":
    app.run(port=5001, debug=True)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)