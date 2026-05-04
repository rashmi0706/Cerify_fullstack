import re
import secrets
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user

from .extensions import db, bcrypt
from .models import Admin, PasswordResetToken

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _json():
    return request.get_json(silent=True) or {}


def _err(message, status=400, **extra):
    payload = {"error": message}
    payload.update(extra)
    return jsonify(payload), status


@auth_bp.post("/signup")
def signup():
    data = _json()
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""

    if not full_name:
        return _err("Full name is required")
    if not email or not EMAIL_RE.match(email):
        return _err("A valid email is required")
    if len(password) < 8:
        return _err("Password must be at least 8 characters")
    if password != confirm:
        return _err("Passwords do not match")

    if Admin.query.filter_by(email=email).first():
        return _err("Email already registered", status=409)

    admin = Admin(
        full_name=full_name,
        email=email,
        password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
    )
    db.session.add(admin)
    db.session.commit()

    return jsonify(ok=True, admin=admin.to_dict()), 201


@auth_bp.post("/login")
def login():
    data = _json()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    remember_me = bool(data.get("remember_me"))

    generic = "Invalid email or password"

    if not email or not password:
        return _err(generic, status=401)

    admin = Admin.query.filter_by(email=email).first()
    if not admin or not bcrypt.check_password_hash(admin.password_hash, password):
        return _err(generic, status=401)

    login_user(admin, remember=remember_me)
    from flask import session
    session.permanent = remember_me

    return jsonify(ok=True, admin=admin.to_dict()), 200


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return jsonify(ok=True), 200


@auth_bp.get("/me")
@login_required
def me():
    return jsonify(admin=current_user.to_dict()), 200


@auth_bp.post("/forgot-password")
def forgot_password():
    data = _json()
    email = (data.get("email") or "").strip().lower()

    if email and EMAIL_RE.match(email):
        admin = Admin.query.filter_by(email=email).first()
        if admin:
            token = secrets.token_urlsafe(32)
            row = PasswordResetToken(
                admin_id=admin.id,
                token=token,
                expires_at=PasswordResetToken.make_expiry(
                    hours=current_app.config["PASSWORD_RESET_TTL_HOURS"]
                ),
            )
            db.session.add(row)
            db.session.commit()
            reset_url = f"/?reset_token={token}"
            current_app.logger.info(
                "[PASSWORD RESET] %s -> %s (expires in %sh)",
                email,
                reset_url,
                current_app.config["PASSWORD_RESET_TTL_HOURS"],
            )

    return jsonify(ok=True), 200


@auth_bp.post("/reset-password")
def reset_password():
    data = _json()
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not token:
        return _err("Reset token is required")
    if len(new_password) < 8:
        return _err("Password must be at least 8 characters")

    row = PasswordResetToken.query.filter_by(token=token).first()
    if not row or not row.is_valid():
        return _err("Reset link is invalid or has expired", status=400)

    admin = db.session.get(Admin, row.admin_id)
    if not admin:
        return _err("Reset link is invalid or has expired", status=400)

    admin.password_hash = bcrypt.generate_password_hash(new_password).decode("utf-8")
    row.used = True
    db.session.commit()

    return jsonify(ok=True), 200
