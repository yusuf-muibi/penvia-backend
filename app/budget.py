from datetime import datetime

from flask import Blueprint, current_app, jsonify
from flask_jwt_extended import jwt_required
from flask_mail import Message
from sqlalchemy import func

from .auth import current_user, json_body
from .extensions import db, mail
from .models import Spending, utcnow

budget_bp = Blueprint("budget", __name__)

SAVINGS_SHARE = 0.20      # 20% of income goes to savings
SPENDABLE_SHARE = 0.80    # the remaining 80% is split below
ESSENTIALS_SHARE = 0.50   # 50% of the spendable part
WANTS_SHARE = 0.30        # 30% of the spendable part; the last 20% is carried over

CATEGORY_SHARES = {"essentials": ESSENTIALS_SHARE, "wants": WANTS_SHARE}


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def category_limit(user, category):
    return user.monthly_income * SPENDABLE_SHARE * CATEGORY_SHARES[category]


def month_start():
    now = utcnow()
    return datetime(now.year, now.month, 1)


def month_total(user, category):
    total = (
        db.session.query(func.coalesce(func.sum(Spending.amount), 0.0))
        .filter(
            Spending.user_id == user.id,
            Spending.category == category,
            Spending.created_at >= month_start(),
        )
        .scalar()
    )
    return float(total)


@budget_bp.post("/income")
@jwt_required()
def set_income():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    income = json_body().get("income")
    if not is_number(income) or income <= 0:
        return jsonify({"error": "Valid income is required"}), 400

    spendable = income * SPENDABLE_SHARE
    essentials = spendable * ESSENTIALS_SHARE
    wants = spendable * WANTS_SHARE

    user.monthly_income = float(income)
    user.savings_balance += income * SAVINGS_SHARE
    user.previous_80_balance = spendable - essentials - wants
    db.session.commit()

    return jsonify({
        "message": "Income set successfully",
        "monthly_income": user.monthly_income,
        "current_savings": user.savings_balance,
        "remaining_essentials": essentials,
        "remaining_wants": wants,
        "previous_balance": user.previous_80_balance,
    }), 200


@budget_bp.post("/spending")
@jwt_required()
def track_spending():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = json_body()
    category = data.get("category")
    amount = data.get("spending")

    if not category or amount is None:
        return jsonify({"error": "Category and spending amount are required"}), 400
    if category not in CATEGORY_SHARES:
        return jsonify({"error": "Invalid category. Use 'essentials' or 'wants'."}), 400
    if not is_number(amount) or amount <= 0:
        return jsonify({"error": "Spending must be a positive number"}), 400
    if user.monthly_income <= 0:
        return jsonify({"error": "Set your monthly income first using /api/v1/income"}), 400

    limit = category_limit(user, category)
    spent_so_far = month_total(user, category)
    if spent_so_far + amount > limit and data.get("confirm") is not True:
        return jsonify({
            "message": "Warning: this would exceed your budget limit. Send confirm=true to proceed.",
            "budget_limit": limit,
            "spent_so_far": spent_so_far,
        }), 400

    db.session.add(Spending(
        category=category,
        amount=float(amount),
        description=data.get("description"),
        user_id=user.id,
    ))
    db.session.commit()
    return jsonify({"message": f"Spending tracked for {category}."}), 200


@budget_bp.get("/budget_limit")
@jwt_required()
def budget_limit_monitoring():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    result = {}
    for category in CATEGORY_SHARES:
        limit = category_limit(user, category)
        spent = month_total(user, category)
        result[category] = {"limit": limit, "spent": spent, "exceeded": spent > limit}
        if spent > limit:
            send_notification(user, f"{category.capitalize()} budget exceeded", limit)

    return jsonify({
        "essentials_limit": result["essentials"]["limit"],
        "wants_limit": result["wants"]["limit"],
        "total_essentials_spending": result["essentials"]["spent"],
        "total_wants_spending": result["wants"]["spent"],
        "essentials_exceeded": result["essentials"]["exceeded"],
        "wants_exceeded": result["wants"]["exceeded"],
    }), 200


def send_notification(user, message, limit):
    """Email the user that a budget was exceeded. Does nothing if mail is not configured."""
    if not current_app.config.get("MAIL_USERNAME"):
        return
    try:
        mail.send(Message(
            subject="Budget Limit Exceeded",
            recipients=[user.email],
            body=f"Dear {user.first_name},\n\n{message}.\nYour limit for this category was {limit:.2f}.",
        ))
    except Exception:
        current_app.logger.exception("Failed to send budget notification email")
