from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from .extensions import db, pwd_context
from .models import User
from .validators import is_valid_email, password_error

auth_bp = Blueprint("auth", __name__)


def current_user():
    """Return the logged in user, or None if the token's user no longer exists."""
    identity = get_jwt_identity()
    return db.session.get(User, int(identity)) if identity is not None else None


def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@auth_bp.post("/register")
def register():
    data = json_body()
    for field in ("email", "password", "confirm_password", "first_name", "last_name"):
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400

    email = data["email"].strip().lower()
    password = data["password"]

    if not is_valid_email(email):
        return jsonify({"error": "Invalid email format."}), 400
    if password != data["confirm_password"]:
        return jsonify({"error": "Passwords do not match"}), 400

    problem = password_error(password, data["first_name"], data["last_name"], email)
    if problem:
        return jsonify({"error": problem}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "The provided email is already registered."}), 409

    user = User(
        email=email,
        password=pwd_context.hash(password),
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
    )
    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "The provided email is already registered."}), 409
    return jsonify({"message": "User registered successfully"}), 201


@auth_bp.post("/login")
def login():
    data = json_body()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not pwd_context.verify(password, user.password):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"message": "Login successful", "access_token": token}), 200


@auth_bp.put("/update-profile")
@jwt_required()
def update_profile():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = json_body()
    fields = ("email", "password", "first_name", "last_name")
    if not any(data.get(f) for f in fields):
        return jsonify({"error": "Provide at least one of: email, password, first_name, last_name"}), 400

    if data.get("email"):
        new_email = data["email"].strip().lower()
        if not is_valid_email(new_email):
            return jsonify({"error": "Invalid email format."}), 400
        taken = User.query.filter(User.email == new_email, User.id != user.id).first()
        if taken:
            return jsonify({"error": "The provided email is already registered."}), 409
        user.email = new_email
    if data.get("first_name"):
        user.first_name = data["first_name"].strip()
    if data.get("last_name"):
        user.last_name = data["last_name"].strip()
    if data.get("password"):
        problem = password_error(data["password"], user.first_name, user.last_name, user.email)
        if problem:
            return jsonify({"error": problem}), 400
        user.password = pwd_context.hash(data["password"])

    db.session.commit()
    return jsonify({"message": "Profile updated successfully"}), 200


@auth_bp.get("/users")
@jwt_required()
def list_users():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404
    if not user.is_admin:
        return jsonify({"error": "Admin access required"}), 403

    users = User.query.order_by(User.id).all()
    return jsonify({"users": [
        {
            "id": u.id,
            "email": u.email,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]}), 200
