# PenVia API

Backend for PenVia, a personal budgeting app. Users register, log in, set a monthly income, and track spending against an automatic budget split. When a budget is exceeded the API can email the user.

Built by Yusuf Muibi with Flask, PostgreSQL and JWT authentication.

## How the budget works

When a user sets a monthly income:

| Share | Meaning |
| :--- | :--- |
| 20% | Added to the user's savings balance |
| 80% | Spendable amount, split below |
| 40% of income (50% of the spendable part) | Essentials limit |
| 24% of income (30% of the spendable part) | Wants limit |
| 16% of income (the rest of the spendable part) | Carried over as the previous balance |

Income is recorded once per calendar month. Sending it again in the same month replaces the earlier amount, so a retry or a correction never counts savings twice.

Money is stored as `NUMERIC(14, 2)` and calculated with `Decimal`. Amounts with more than two decimal places are refused.

Spending is tracked per category (essentials or wants) per calendar month. A spend that would push a category over its limit is refused with a warning unless the request includes `"confirm": true`.

## Endpoints

Everything except `/register`, `/login` and `/health` needs the header `Authorization: Bearer <token>`.

| Method | Route | Purpose |
| :--- | :--- | :--- |
| POST | /register | Create an account (email, password, confirm_password, first_name, last_name) |
| POST | /login | Returns an access token |
| PUT | /update-profile | Change email, password, first name or last name |
| GET | /users | List users (admin only) |
| POST | /api/v1/income | Set this month's income and get the budget split |
| POST | /api/v1/spending | Record spending (category, spending, optional description and confirm) |
| GET | /api/v1/budget_limit | Limits, spending so far this month and whether each is exceeded |
| GET | /health | Health check |

Example:

```bash
curl -X POST http://localhost:5000/register -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"Str0ngPass99","confirm_password":"Str0ngPass99","first_name":"Ada","last_name":"Obi"}'

curl -X POST http://localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"Str0ngPass99"}'

curl -X POST http://localhost:5000/api/v1/income -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"income": 250000}'
```

Passwords must be at least 8 characters with an uppercase letter, a lowercase letter and a number, and must not be a common password or contain the user's name or email.

## Run with Docker

```bash
cp .env.example .env     # set JWT_SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```

The API starts on port 5000 and applies database migrations on startup.

## Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # set DATABASE_URL and JWT_SECRET_KEY
export FLASK_APP=wsgi.py
flask db upgrade
flask run
```

To create an admin user, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`, then run `flask create-admin`. If the email already exists, that user is promoted to admin.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests run against an in memory SQLite database and cover registration, login, password rules, profile updates, admin access and the full budget flow.

## Configuration

| Variable | Required | Purpose |
| :--- | :--- | :--- |
| DATABASE_URL | Yes | SQLAlchemy database URL |
| JWT_SECRET_KEY | Yes | Secret used to sign tokens |
| JWT_ACCESS_TOKEN_HOURS | No | Token lifetime in hours (default 1) |
| MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER | No | Enables budget alert emails |
| ADMIN_EMAIL, ADMIN_PASSWORD | No | Used by `flask create-admin` |

Never commit your `.env` file. It is listed in `.gitignore`.

## Project layout

```
app/
  __init__.py     application factory and error handlers
  config.py       environment based settings
  extensions.py   database, JWT, mail and password hashing
  models.py       User, Income, Category, Spending, Budget
  money.py        parsing and rounding of amounts
  auth.py         register, login, profile and user listing
  budget.py       income, spending and budget limit routes
  validators.py   email and password checks
  cli.py          flask create-admin
migrations/       Alembic migrations
tests/            pytest suite
wsgi.py           entry point for gunicorn
```

## Roadmap

Planned but not built yet: AI assisted expense categorisation, savings and debt goals, and bill reminders.
