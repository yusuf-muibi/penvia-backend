import pytest

from app import create_app
from app.extensions import db, pwd_context
from app.models import User

PASSWORD = "Str0ngPass99"


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "test-secret-key-that-is-long-enough-for-hs256",
        "MAIL_USERNAME": None,
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, email="ada@example.com", password=PASSWORD, **overrides):
    payload = {
        "email": email,
        "password": password,
        "confirm_password": password,
        "first_name": "Ada",
        "last_name": "Obi",
    }
    payload.update(overrides)
    return client.post("/register", json=payload)


def login(client, email="ada@example.com", password=PASSWORD):
    return client.post("/login", json={"email": email, "password": password})


@pytest.fixture()
def auth(client):
    register(client)
    token = login(client).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_auth(client, app):
    db.session.add(User(email="boss@example.com", password=pwd_context.hash(PASSWORD),
                        first_name="Boss", last_name="Admin", is_admin=True))
    db.session.commit()
    token = login(client, "boss@example.com").get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
