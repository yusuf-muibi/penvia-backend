from datetime import datetime, timezone

from decimal import Decimal

from .extensions import db

Money = db.Numeric(14, 2)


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
    monthly_income = db.Column(Money, nullable=False, default=Decimal("0"), server_default="0")
    savings_balance = db.Column(Money, nullable=False, default=Decimal("0"), server_default="0")
    previous_80_balance = db.Column(Money, nullable=False, default=Decimal("0"), server_default="0")
    created_at = db.Column(db.DateTime, default=utcnow)

    def __repr__(self):
        return f"<User id={self.id} email={self.email}>"


class Income(db.Model):
    """One row per user per month, so repeating a request cannot count income twice."""
    __tablename__ = "incomes"
    __table_args__ = (db.UniqueConstraint("user_id", "month", name="uq_incomes_user_month"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    month = db.Column(db.Date, nullable=False)
    amount = db.Column(Money, nullable=False)
    savings = db.Column(Money, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)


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
    amount = db.Column(Money, nullable=False)
    category = db.Column(db.String(20), nullable=False, default="essentials", server_default="essentials")
    description = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    limit = db.Column(Money, nullable=False)
    spent = db.Column(Money, default=Decimal("0"))
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship("User", backref=db.backref("budgets", lazy=True))
    category = db.relationship("Category", backref=db.backref("budgets", lazy=True))
