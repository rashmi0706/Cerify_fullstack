import os
import sys
from pathlib import Path
from flask import Flask, send_from_directory, jsonify

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent
SKY_DIR = PROJECT_ROOT / "sky"

if __package__ in (None, ""):
    sys.path.insert(0, str(PROJECT_ROOT))
    from backend.config import Config
    from backend.extensions import db, bcrypt, login_manager
    from backend.models import Admin
    from backend.auth_routes import auth_bp
    from backend.opportunity_routes import opp_bp
else:
    from .config import Config
    from .extensions import db, bcrypt, login_manager
    from .models import Admin
    from .auth_routes import auth_bp
    from .opportunity_routes import opp_bp


def create_app(config_class=Config):
    app = Flask(
        __name__,
        static_folder=str(SKY_DIR),
        static_url_path="",
    )
    app.config.from_object(config_class)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def _load_admin(admin_id):
        try:
            return db.session.get(Admin, int(admin_id))
        except (ValueError, TypeError):
            return None

    app.register_blueprint(auth_bp)
    app.register_blueprint(opp_bp)

    @app.get("/")
    def index():
        return send_from_directory(str(SKY_DIR), "admin.html")

    @app.get("/healthz")
    def healthz():
        return jsonify(ok=True), 200

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
