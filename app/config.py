import os
from datetime import timedelta


class Config:
    """Settings read from environment variables."""

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER") or os.getenv("MAIL_USERNAME")

    @classmethod
    def load(cls):
        database_url = os.getenv("DATABASE_URL")
        jwt_secret = os.getenv("JWT_SECRET_KEY")
        if not database_url:
            raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
        if not jwt_secret:
            raise RuntimeError("JWT_SECRET_KEY is not set. Copy .env.example to .env and fill it in.")
        hours = float(os.getenv("JWT_ACCESS_TOKEN_HOURS", "1"))
        return {
            **{k: v for k, v in vars(cls).items() if k.isupper()},
            "SQLALCHEMY_DATABASE_URI": database_url,
            "JWT_SECRET_KEY": jwt_secret,
            "JWT_ACCESS_TOKEN_EXPIRES": timedelta(hours=hours),
        }
