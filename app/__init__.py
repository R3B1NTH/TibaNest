
import click

from flask import Flask
from flask_login import current_user
from flask_wtf.csrf import CSRFError

from config import Config
from app.extensions import db, login_manager, csrf, limiter


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app.auth import auth
    from app.dashboard import dashboard

    app.register_blueprint(auth)
    app.register_blueprint(dashboard)

    @app.route("/")
    def home():
        from flask import redirect, url_for
        if current_user.is_authenticated:
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        from flask import render_template
        return render_template(
            "auth/login.html",
            csrf_error="Your session expired. Please try again."
        ), 400

    @app.cli.command("init-db")
    def init_db():
        """Create the database tables."""
        with app.app_context():
            db.create_all()
        click.echo("TibaNest database tables created.")

    @app.cli.command("create-owner")
    def create_owner():
        """Create the first business, branch and owner account."""
        from app.models import Business, Branch, User, BranchMembership

        with app.app_context():
            business_name = click.prompt("Business name")
            branch_name = click.prompt("First branch name")
            full_name = click.prompt("Owner's full name")
            email = click.prompt("Owner's email").strip().lower()
            password = click.prompt(
                "Owner's password", hide_input=True,
                confirmation_prompt=True
            )

            if len(password) < 12:
                raise click.ClickException(
                    "Password must contain at least 12 characters."
                )

            if User.query.filter_by(email=email).first():
                raise click.ClickException(
                    "An account with that email already exists."
                )

            business = Business(name=business_name)
            db.session.add(business)
            db.session.flush()

            branch = Branch(
                business_id=business.id,
                name=branch_name
            )
            db.session.add(branch)
            db.session.flush()

            owner = User(
                full_name=full_name,
                email=email
            )
            owner.set_password(password)
            db.session.add(owner)
            db.session.flush()

            membership = BranchMembership(
                user_id=owner.id,
                branch_id=branch.id,
                role="owner"
            )
            db.session.add(membership)
            db.session.commit()

            click.echo("Business, branch and owner account created.")

    return app
