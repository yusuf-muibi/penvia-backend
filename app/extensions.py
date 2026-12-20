from flask_jwt_extended import JWTManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from passlib.context import CryptContext

db = SQLAlchemy()
jwt = JWTManager()
mail = Mail()
migrate = Migrate()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
