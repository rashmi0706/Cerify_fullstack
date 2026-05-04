from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()


@login_manager.unauthorized_handler
def _unauthorized():
    from flask import jsonify
    return jsonify(error="Unauthorized"), 401
