from datetime import timedelta
from flask import Flask
from app.config import Config
from app.db import init_db
from app.routes import bp

def create_app():
    app = Flask(__name__)
    app.secret_key = Config.SECRET_KEY
    app.config.update(
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=Config.SESSION_TIMEOUT_MINUTES),
    )
    init_db()
    app.register_blueprint(bp)
    return app
