from functools import wraps

from flask import session, redirect, url_for, flash
from models import User


def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        user_id = session.get("user_id")

        if not user_id or not User.query.get(user_id):
            session.clear()
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return decorated_function


def admin_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        user_id = session.get("user_id")

        if not user_id:
            flash("Please log in as an administrator.", "error")
            return redirect(url_for("login"))

        user = User.query.get(user_id)

        if not user:
            session.clear()
            flash("Your session is invalid. Please log in again.", "error")
            return redirect(url_for("login"))

        if user.role != "Admin":
            flash("Access denied. Administrator privileges required.", "error")
            return redirect(url_for("citizen_portal"))

        return function(*args, **kwargs)

    return decorated_function


def demo_or_admin_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        user_id = session.get("user_id")

        # Visitors without an account can view public demo pages.
        if not user_id:
            return function(*args, **kwargs)

        user = User.query.get(user_id)

        if not user:
            session.clear()
            return function(*args, **kwargs)

        if user.role == "Admin":
            return function(*args, **kwargs)

        return redirect(url_for("citizen_portal"))

    return decorated_function
