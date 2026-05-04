from datetime import date
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from .extensions import db
from .models import Opportunity, CATEGORY_CHOICES

opp_bp = Blueprint("opportunities", __name__, url_prefix="/api/opportunities")


def _json():
    return request.get_json(silent=True) or {}


def _err(message, status=400, **extra):
    payload = {"error": message}
    payload.update(extra)
    return jsonify(payload), status


def _parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _parse_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes", "y")
    return False


def _validate_payload(data, *, partial=False):
    errors = {}

    name = (data.get("name") or "").strip()
    duration = (data.get("duration") or "").strip()
    start_date_str = data.get("start_date")
    description = (data.get("description") or "").strip()
    skills_raw = (data.get("skills") or "").strip()
    category = (data.get("category") or "").strip().lower()
    future = (data.get("future_opportunities") or "").strip()

    if not name:
        errors["name"] = "Opportunity name is required"
    if not duration:
        errors["duration"] = "Duration is required"
    parsed_date = _parse_date(start_date_str)
    if not parsed_date:
        errors["start_date"] = "Valid start date is required (YYYY-MM-DD)"
    if not description:
        errors["description"] = "Description is required"
    if not skills_raw:
        errors["skills"] = "At least one skill is required"
    if not category or category not in CATEGORY_CHOICES:
        errors["category"] = "Category must be one of: " + ", ".join(CATEGORY_CHOICES)
    if not future:
        errors["future_opportunities"] = "Future opportunities text is required"

    max_applicants_raw = data.get("max_applicants")
    max_applicants = None
    if max_applicants_raw not in (None, ""):
        try:
            max_applicants = int(max_applicants_raw)
            if max_applicants < 0:
                errors["max_applicants"] = "Maximum applicants must be non-negative"
        except (ValueError, TypeError):
            errors["max_applicants"] = "Maximum applicants must be an integer"

    cleaned = {
        "name": name,
        "duration": duration,
        "start_date": parsed_date,
        "description": description,
        "skills": skills_raw,
        "category": category,
        "future_opportunities": future,
        "max_applicants": max_applicants,
    }
    return cleaned, errors


def _owned_or_404(opp_id):
    opp = Opportunity.query.filter_by(
        id=opp_id, admin_id=current_user.id
    ).first()
    return opp


@opp_bp.get("")
@login_required
def list_opportunities():
    rows = (
        Opportunity.query.filter_by(admin_id=current_user.id)
        .order_by(Opportunity.created_at.desc())
        .all()
    )
    return jsonify(opportunities=[r.to_dict() for r in rows]), 200


@opp_bp.post("")
@login_required
def create_opportunity():
    cleaned, errors = _validate_payload(_json())
    if errors:
        return jsonify(error="Validation failed", fields=errors), 400

    opp = Opportunity(admin_id=current_user.id, **cleaned)
    db.session.add(opp)
    db.session.commit()
    return jsonify(opportunity=opp.to_dict()), 201


@opp_bp.get("/<int:opp_id>")
@login_required
def get_opportunity(opp_id):
    opp = _owned_or_404(opp_id)
    if not opp:
        return _err("Opportunity not found", status=404)
    return jsonify(opportunity=opp.to_dict()), 200


@opp_bp.put("/<int:opp_id>")
@login_required
def update_opportunity(opp_id):
    opp = _owned_or_404(opp_id)
    if not opp:
        return _err("Opportunity not found", status=404)

    cleaned, errors = _validate_payload(_json())
    if errors:
        return jsonify(error="Validation failed", fields=errors), 400

    for k, v in cleaned.items():
        setattr(opp, k, v)
    db.session.commit()
    return jsonify(opportunity=opp.to_dict()), 200


@opp_bp.delete("/<int:opp_id>")
@login_required
def delete_opportunity(opp_id):
    opp = _owned_or_404(opp_id)
    if not opp:
        return _err("Opportunity not found", status=404)
    db.session.delete(opp)
    db.session.commit()
    return jsonify(ok=True), 200
