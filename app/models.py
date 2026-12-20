from datetime import datetime, timezone

from .extensions import db


def utcnow():
    """Current UTC time as a naive datetime (matches the existing database columns)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password = db.Column(db.String(100), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    is_admin = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    monthly_income = db.Column(db.Float, nullable=False, default=0.0, server_default="0")
    savings_balance = db.Column(db.Float, nullable=False, default=0.0, server_default="0")
    previous_80_balance = db.Column(db.Float, nullable=False, default=0.0, server_default="0")
    created_at = db.Column(db.DateTime, default=utcnow)

    def __repr__(self):
        return f"<User id={self.id} email={self.email}>"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship("User", backref=db.backref("categories", lazy=True))


class Spending(db.Model):
    __tablename__ = "spendings"

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(20), nullable=False, default="essentials", server_default="essentials")
    description = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    limit = db.Column(db.Float, nullable=False)
    spent = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship("User", backref=db.backref("budgets", lazy=True))
    category = db.relationship("Category", backref=db.backref("budgets", lazy=True))
