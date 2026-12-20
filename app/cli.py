import os

import click

from .extensions import db, pwd_context
from .models import User
from .validators import is_valid_email, password_error


def register_cli(app):
    @app.cli.command("create-admin")
    def create_admin():
        """Create an admin user (or promote an existing one) from ADMIN_EMAIL and ADMIN_PASSWORD."""
        email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD")
        if not email or not password:
            raise click.ClickException("Set ADMIN_EMAIL and ADMIN_PASSWORD in the environment.")
        if not is_valid_email(email):
            raise click.ClickException("ADMIN_EMAIL is not a valid email address.")

        user = User.query.filter_by(email=email).first()
        if user:
            user.is_admin = True
            db.session.commit()
            click.echo(f"Existing user {email} is now an admin.")
            return

        problem = password_error(password, email=email)
        if problem:
            raise click.ClickException(problem)
        db.session.add(User(email=email, password=pwd_context.hash(password),
                            first_name="Admin", last_name="User", is_admin=True))
        db.session.commit()
        click.echo(f"Admin user {email} created.")
