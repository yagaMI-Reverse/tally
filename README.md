# Tally — Django REST analytics API

A backend that turns raw transactions into financial insight, built to show the
part clients actually ask about: **aggregations done in the database via the
Django ORM** (`annotate` / `aggregate` / `values` + conditional `SUM … FILTER`),
inside clean DRF viewsets, with token auth and per-tenant scoping.

**Stack:** Django 5 · Django REST Framework · Celery · PostgreSQL-ready (SQLite for the demo)

## Why it exists

Reporting endpoints that pull rows into Python and loop don't survive real data.
Tally computes every metric in one grouped query:

| Endpoint | What it demonstrates |
|---|---|
| `GET /api/accounts/` | balance **annotated** per account (`Coalesce(Sum(...))`) — never stored, can't drift |
| `GET /api/transactions/monthly/` | cash flow grouped by month: `TruncMonth` + conditional `Sum(..., filter=Q(...))` |
| `GET /api/transactions/by_category/` | spend breakdown: `values().annotate(Sum, Count)`, ordered |
| `GET /api/transactions/summary/` | dashboard in a single `aggregate()` round-trip + a savings-rate health score |

Every queryset is filtered to `request.user`, so one account can never read
another's data — the tenant boundary lives in the query, not the view logic.

A Celery task (`finance/tasks.py → recompute_health_scores`) shows the scheduled-
rollup pattern; `CELERY_TASK_ALWAYS_EAGER` lets it run inline with no broker for
the demo.

## Run it

```bash
python -m venv .venv && . .venv/Scripts/activate   # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed        # demo user + 6 months of transactions
python manage.py runserver
```

`seed` prints a ready API token. Then:

```bash
# get a token yourself
curl -X POST localhost:8000/api/token/ -d "username=demo&password=demopass123"

# call an aggregation endpoint
curl -H "Authorization: Token <token>" localhost:8000/api/transactions/summary/
# -> {"income": 29100.0, "expenses": -19800.0, "net": 9300.0,
#     "transactions": 54, "savings_rate": 0.32, "health_score": 32}
```

Browsable API at `/api/` (log in via `/api-auth/login/`), Django admin at `/admin/`.

## Deploy (Render — one-click blueprint)

Ships production-ready: env-driven config, `gunicorn`, WhiteNoise static, Postgres via `DATABASE_URL`, and a `render.yaml` blueprint that provisions a free web service **+** a free Postgres and wires them together.

1. Push this repo to GitHub (done: `github.com/yagaMI-Reverse/tally`).
2. Render → **New → Blueprint** → point at the repo → it reads `render.yaml`.
3. Render runs `build.sh` (install → collectstatic → migrate → seed) and starts `gunicorn tally.wsgi`.

The build seeds the demo user, so the deployed API answers immediately.
`Procfile` + `runtime.txt` make it portable to Railway/Heroku-style hosts too.

## Production notes

- **PostgreSQL:** enabled automatically when `DATABASE_URL` is set (`dj-database-url`); SQLite locally. All aggregations are ORM-level and portable; the `(account, occurred_on)` index is declared on the model.
- **Celery:** point `CELERY_BROKER_URL` at Redis, drop `CELERY_TASK_ALWAYS_EAGER`, run a worker + Beat for the nightly rollup.
- **Auth:** DRF TokenAuth here; JWT (`djangorestframework-simplejwt`) is a drop-in swap.
- **Security:** `DEBUG=false` turns on SSL redirect, secure cookies, and HSTS-friendly proxy header handling; `SECRET_KEY`/`ALLOWED_HOSTS` come from the environment.
