from getpass import getpass

from app import app
from extensions import db
from models import User


def create_admin():

    with app.app_context():

        email = input("Enter administrator email: ").strip().lower()
        name = input("Enter administrator name: ").strip()

        password = getpass("Enter administrator password: ")
        confirm_password = getpass("Confirm administrator password: ")

        if not name or not email or not password:
            print("All fields are required.")
            return

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            print("An account with this email already exists.")
            return

        admin = User(
            name=name,
            email=email,
            role="Admin"
        )

        admin.set_password(password)

        try:
            db.session.add(admin)
            db.session.commit()
            print("Administrator account created successfully.")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    create_admin()
