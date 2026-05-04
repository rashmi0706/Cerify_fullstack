# CertifyMe — Full Stack Intern Assessment

Flask backend wired into the pre-built CertifyMe Admin UI. Implements admin authentication and per-admin opportunity management against a SQLite database.

The original UI ([Neerajvs32/Test1](https://github.com/Neerajvs32/Test1)) was frontend-only — `admin.html`, `admin.css`, and the bound state in `admin.js` made the prototype look interactive but nothing persisted. This project keeps the visual UI **byte-for-byte unchanged** (same HTML, same CSS) and replaces the in-memory state in `admin.js` with `fetch` calls to a Python/Flask API.

---

## Quick start

Requires Python 3.10+ (tested on 3.12).

```bash
git clone <this-repo-url> certifyme
cd certifyme

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r backend/requirements.txt
python backend/app.py
```

Open http://localhost:5000 — Flask serves the UI on `/` and the API under `/api/*` on the same origin (no CORS setup needed).

The SQLite database is created automatically at `backend/instance/certify.db` on first boot.

### Optional: custom secret

For non-dev use, drop a `.env` next to the project root:

```
SECRET_KEY=any-long-random-string
```

---

## Project layout

```
.
├── sky/                      # UI (cloned from Neerajvs32/Test1)
│   ├── admin.html            # UNCHANGED
│   ├── admin.css             # UNCHANGED
│   └── admin.js              # backend wiring added (fetch calls); no UI changes
├── backend/
│   ├── app.py                # Flask factory, static serving, DB init
│   ├── config.py             # config (SECRET_KEY, DB URI, session lifetime)
│   ├── extensions.py         # SQLAlchemy / bcrypt / Flask-Login singletons
│   ├── models.py             # Admin, Opportunity, PasswordResetToken
│   ├── auth_routes.py        # /api/auth/*
│   ├── opportunity_routes.py # /api/opportunities/*
│   ├── requirements.txt
│   └── instance/certify.db   # SQLite (gitignored)
├── README.md
├── CLAUDE.md                 # project context for Claude Code
└── .gitignore
```

---

## Tech stack

| Layer    | Choice                                  |
|----------|-----------------------------------------|
| Backend  | Python 3.12 + Flask 3                   |
| ORM      | Flask-SQLAlchemy                        |
| Auth     | Flask-Login (session cookie + remember) |
| Hashing  | Flask-Bcrypt                            |
| Database | SQLite                                  |
| Frontend | Pre-built static UI (HTML/CSS/JS)       |

Static UI and JSON API live on the same origin, so cookies just work without CORS configuration.

---

## API contract

All bodies are JSON. Authenticated routes return **401 `{"error": "Unauthorized"}`** if no valid session cookie is present.

### Authentication — `/api/auth`

| Method | Path                | Body                                                   | Success                       | Errors                         |
|--------|---------------------|--------------------------------------------------------|-------------------------------|--------------------------------|
| POST   | `/signup`           | `full_name, email, password, confirm_password`        | `201 {ok:true, admin:{...}}`  | `400` validation, `409` dup    |
| POST   | `/login`            | `email, password, remember_me`                         | `200 {ok:true, admin:{...}}`  | `401 {"error":"Invalid email or password"}` (generic) |
| POST   | `/logout`           | —                                                      | `200 {ok:true}`               | `401`                          |
| GET    | `/me`               | —                                                      | `200 {admin:{...}}`           | `401`                          |
| POST   | `/forgot-password`  | `email`                                                | `200 {ok:true}` always        | (none — same response whether email exists or not; reset URL printed to server log) |
| POST   | `/reset-password`   | `token, new_password`                                  | `200 {ok:true}`               | `400` invalid / expired / used |

**Validation rules** (matching the assessment spec):

- All signup fields mandatory; email regex; password length ≥ 8; passwords must match.
- Login failure always returns the same generic message — no distinction between "unknown email" and "wrong password".
- Forgot-password returns identical success response whether the email is registered or not (no enumeration).
- Reset tokens expire after 1 hour, are single-use, and are voided after a successful reset.

**Sessions**

- `remember_me=true` → session cookie + Flask-Login remember cookie, lifetime 30 days. Survives browser close.
- `remember_me=false` → browser-session cookie, expires when the browser closes.

### Opportunities — `/api/opportunities` (all routes require login)

| Method | Path        | Body / Behavior                                                |
|--------|-------------|----------------------------------------------------------------|
| GET    | ``          | Lists **only the logged-in admin's** opportunities.            |
| POST   | ``          | Creates an opportunity owned by the logged-in admin.           |
| GET    | `/<id>`     | Returns the opportunity if owned by the current admin, else 404. |
| PUT    | `/<id>`     | Same ownership rule + same validation as create.               |
| DELETE | `/<id>`     | Hard delete; ownership rule applies.                           |

**Required fields:** `name, duration, start_date (YYYY-MM-DD), description, skills (comma-separated string), category, future_opportunities`.
**Optional:** `max_applicants` (non-negative integer).
**Allowed categories:** `technology, business, design, marketing, data, other`.

**Data isolation:** every opportunity query filters by `admin_id == current_user.id`. A request for another admin's opportunity returns `404` (not `403`) so existence is not leaked.

---

## Where the assessment requirements are covered

### Task 1 — Authentication

| Story             | Where                                         |
|-------------------|------------------------------------------------|
| US-1.1 Sign up    | `auth_routes.signup` — validations, bcrypt hash, redirect to login |
| US-1.2 Login      | `auth_routes.login` — generic error, remember-me drives session lifetime |
| US-1.3 Forgot pwd | `auth_routes.forgot_password` + `reset_password` — same success response for any email; 1-hour single-use tokens; reset URL printed to the server log per the spec ("no email sending required") |

### Task 2 — Opportunity Management

| Story                       | Where                                                                  |
|-----------------------------|------------------------------------------------------------------------|
| US-2.1 View all opportunities | `GET /api/opportunities` (filtered by admin) + `loadOpportunities()` in `admin.js` clears the demo cards and renders API data, including an empty state |
| US-2.2 Add new opportunity   | `POST /api/opportunities` + the wired `opportunityForm` submit handler |
| US-2.3 Persist after login   | DB-backed; `/api/auth/me` boot check resumes session and reloads list   |
| US-2.4 View opportunity      | `openOpportunityDetails()` populated from the API row                  |
| US-2.5 Edit opportunity      | `PUT /api/opportunities/<id>` + `openEditOpportunity()` pre-fills modal |
| US-2.6 Delete opportunity    | `DELETE /api/opportunities/<id>` + browser confirm dialog + ownership check |

---

## Manual test plan

With the server running on http://localhost:5000:

**Authentication**
1. Sign up with mismatched passwords → toast / inline error.
2. Sign up with `password` length 7 → rejected.
3. Sign up twice with the same email → second attempt returns 409.
4. Successful sign up → redirected to login page.
5. Log in with wrong password → generic "Invalid email or password".
6. Log in with unknown email → identical message.
7. Log in successfully → dashboard, only this admin's opportunities visible.
8. Check Remember Me, close browser, reopen → still logged in.
9. Uncheck Remember Me, close browser, reopen → logged out.
10. Forgot password for known and unknown email → identical toast both times. Server log shows reset URL only for the known email.
11. Visit the reset URL twice → second attempt rejected (single-use). Wait > 1 hour → rejected (expired).

**Opportunities**
1. Fresh admin sees the empty state (no demo cards).
2. Create an opportunity → card appears immediately.
3. Refresh the page → card persists.
4. Log out, log back in → card still there.
5. Sign up a second admin in another browser → cannot see the first admin's data.
6. Open details modal → fields match what was saved.
7. Edit → form pre-filled, save updates the card in place.
8. Delete → confirmation dialog; on confirm the card disappears and the row is removed from the DB.
9. From a different admin, `curl -X DELETE` against another admin's opportunity ID → 404.

---

## Design notes

- **Same-origin static + API.** Flask serves `sky/` as static assets and the API on `/api/*`. Cookies just work — no CORS layer needed.
- **No client-side mutation of the visible UI.** The HTML and CSS files are unchanged. `admin.js` is the wiring layer; its public function names (`showPage`, `showDashboard`, `handleLogout`, `openOpportunityModal`, etc.) are preserved so the inline `onclick` handlers in `admin.html` continue to work.
- **Demo cards.** The HTML ships with five hardcoded `opportunity-card` elements. Per the spec we cannot edit the HTML, so the wiring clears `.opportunities-grid` in JS before rendering API data on dashboard load and on every refresh after create / edit / delete.
- **Edit / Delete buttons.** The hardcoded demo cards only had a "View Details" button; edit / delete are required by US-2.5 / US-2.6. They are added to **dynamically rendered** cards (in `renderOpportunityCard`) — this is wiring, not a UI change.
- **Captcha.** Pure client-side anti-bot, generated by `admin.js`. The backend doesn't validate captcha — that's correct behavior for a static-image-style captcha; the server has no way to verify it without storing per-session state.
- **Data isolation.** `404` (not `403`) on access to another admin's opportunity, so we don't leak existence.
