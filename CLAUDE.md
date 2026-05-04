# CLAUDE.md

Context for Claude Code working on this repo.

## What this is

CertifyMe full-stack intern assessment. Pre-built Admin UI (HTML/CSS/JS in `sky/`) + a Python/Flask backend (`backend/`) that we wrote, persisting to SQLite. The UI was originally a frontend-only prototype; we added a Flask API and minimal `fetch` wiring.

Original UI: `https://github.com/Neerajvs32/Test1`. The full assessment text lives in `CertifyMe_ Full Stack Intern Assessment.pdf` at the repo root.

The implementation plan is at `~/.claude/plans/certifyme-full-stack-intern-glimmering-sunbeam.md` (outside the repo, on the dev machine).

## Ground rules — DO NOT VIOLATE

1. **Never modify `sky/admin.html` or `sky/admin.css`.** The visual UI design is fixed.
2. `sky/admin.js` may be edited, but only for wiring (API calls, response handling). Function names called from `admin.html` (`showPage`, `showDashboard`, `handleLogout`, `openOpportunityModal`, `openOpportunityDetails`, etc.) MUST remain in scope and keep the same call signatures, or the inline `onclick="..."` handlers in the HTML break.
3. Backend stack is **Python + Flask + SQLite**. Don't introduce a different framework or database.

## How to run

```bash
python -m venv .venv
.venv/Scripts/activate     # Windows; use source .venv/bin/activate elsewhere
pip install -r backend/requirements.txt
python backend/app.py      # http://localhost:5000
```

`backend/app.py` is the entry point — it builds the app via `create_app()`, calls `db.create_all()` to materialize the SQLite schema, and serves `sky/admin.html` on `/`. Static assets (`admin.css`, `admin.js`) are served from `sky/` via `static_folder`.

## Architecture at a glance

- **`backend/app.py`** — Flask app factory. Sets `static_folder=../sky` and `static_url_path=""` so `/admin.css` and `/admin.js` resolve directly. Registers the two blueprints. `/healthz` for liveness checks.
- **`backend/config.py`** — `SECRET_KEY` from env (`.env`), `sqlite:///certify.db` URI, 30-day session/remember-cookie lifetime, 1-hour password reset TTL.
- **`backend/extensions.py`** — `db`, `bcrypt`, `login_manager` singletons. `login_manager.unauthorized_handler` returns `401 {"error":"Unauthorized"}` JSON instead of redirecting.
- **`backend/models.py`** — `Admin` (UserMixin), `Opportunity`, `PasswordResetToken`. Categories enum dict at top of file.
- **`backend/auth_routes.py`** — six routes under `/api/auth/*`. Generic `Invalid email or password` on login failure. Forgot password returns 200 either way and prints the reset URL via `current_app.logger.info`.
- **`backend/opportunity_routes.py`** — five routes under `/api/opportunities/*`. Every query filters by `current_user.id`. Helper `_owned_or_404` enforces ownership.
- **`sky/admin.js`** — wiring sits at well-marked sections (`// ===== LOGIN (API-WIRED) =====`, etc.). The `api()` helper at the top centralises `credentials: 'include'` and JSON handling. `loadOpportunities()` clears the hardcoded demo cards from `.opportunities-grid` before rendering API data. A bootstrap IIFE at the bottom calls `/api/auth/me` to auto-resume the session.

## Conventions

- Auth-protected routes use `@login_required` from Flask-Login; ownership is enforced in the route body, not via decorators.
- Errors: `{"error": "..."}` with appropriate status (400 validation, 401 auth, 404 not-found-or-not-owned, 409 conflict). Validation errors that name fields use `{"error": "Validation failed", "fields": {...}}`.
- Opportunity ownership: queries filter by `admin_id`. Other admins' rows return **404, not 403** — no existence leakage.
- Forgot/reset response: same `200 {"ok": true}` regardless of email existence (no enumeration).
- Frontend wiring is additive: keep all original UX (toasts, modal management, captcha generation, page transitions, theme toggle, etc.). Only the form submit handlers and `showDashboard` / `handleLogout` were rewritten.

## Things that are intentionally not done

- No CORS layer. Flask serves the UI and API on the same origin.
- No backend captcha validation — captcha is pure client-side anti-bot UX.
- No email sending. The reset URL is printed to the server log; the spec explicitly says no email sending is required.
- Other dashboard sections (learner, verifier, collaborator, reports) are out of scope per the assessment. Their existing demo content stays as-is.

## Useful curl recipes

```bash
# Sign up + login (cookie jar)
curl -s -c /tmp/c -H "Content-Type: application/json" -X POST \
  -d '{"full_name":"A","email":"a@x.com","password":"password123","confirm_password":"password123"}' \
  http://localhost:5000/api/auth/signup
curl -s -c /tmp/c -b /tmp/c -H "Content-Type: application/json" -X POST \
  -d '{"email":"a@x.com","password":"password123","remember_me":true}' \
  http://localhost:5000/api/auth/login

# List your opportunities
curl -s -b /tmp/c http://localhost:5000/api/opportunities
```

Reset DB during dev: `rm backend/instance/certify.db` and restart the server.
