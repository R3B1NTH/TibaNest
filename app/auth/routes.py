
import logging

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    current_user,
    login_required
)

from flask_limiter.util import get_remote_address

from app.auth import auth
from app.extensions import limiter
from app.models import User


def login_attempt_key():
    """
    Combine the request IP and submitted email.
    This prevents one IP from making unlimited attempts
    against different email addresses.
    """
    email = request.form.get("email", "").strip().lower()
    ip_address = get_remote_address()

    return f"{ip_address}:{email[:255]}"


@auth.route("/login", methods=["GET", "POST"])
@limiter.limit(
    "20 per 15 minutes",
    methods=["POST"]
)
@limiter.limit(
    "5 per 15 minutes",
    key_func=login_attempt_key,
    methods=["POST"]
)
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Reject excessively large input.
        if len(email) > 255 or len(password) > 1024:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        user = User.query.filter_by(email=email).first()

        if (
            user
            and user.is_active
            and user.check_password(password)
        ):
            login_user(user, remember=False, fresh=True)

            current_app.logger.info(
                "Successful login from IP %s",
                get_remote_address()
            )

            return redirect(url_for("dashboard.index"))

        current_app.logger.warning(
            "Failed login attempt from IP %s",
            get_remote_address()
        )

        # Do not reveal whether the email address exists.
        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html")


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have signed out successfully.", "success")

    return redirect(url_for("auth.login"))
