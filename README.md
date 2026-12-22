# Safferon Falahati

A Persian (RTL) online store for saffron.

## Tech Stack

- Python 3 / Flask 3 with Blueprints
- Flask-SQLAlchemy with SQLite
- Flask-WTF for CSRF protection
- Plain HTML forms (no Flask-Form)
- Custom CSS with saffron / wine-red design tokens
- Bootstrap Icons (local copy in `static/bootstrap-icons/`)
- eggy.js for toast notifications
- AJAX cart and live product search

## Project Layout

```
app.py              app factory, filters and context processors
blueprints/         route modules: shop, account, admin
config.py           local configuration (values can also come from env vars)
config.example.py   sample configuration
constants.py        shared status labels, icons and limits
helpers.py          shared decorators and order/product helpers
extensions.py       shared db and csrf instances
func.py             helper functions (auth, discounts, parsing, Persian output)
models/             SQLAlchemy models, one file per domain
templates/          Jinja templates (public + admin)
static/             css, js, fonts, images, bootstrap-icons
wsgi.py             WSGI entry point
```

## Features

- Customer accounts: register, login (90-day persistent session), profile
- Product catalog with live search and a discount engine (quantity-based tiers)
- Cart with AJAX update/remove and a live navbar counter
- Checkout and a mock (test-only) payment flow
- Admin panel (no admin table; credentials live in config.py): products,
  discounts, coupons, orders with status changes, users, about-us and footer content
- Data stays consistent: orders are kept when a user is deleted, stock is
  restored when a paid order is cancelled, and coupon usage is synced with order status

## Setup

1. Install dependencies:

   ```
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Optionally copy `config.example.py` to `config.py` and change the values,
   or set them as environment variables:

   ```
   SECRET_KEY       a long random string
   DATABASE_URL     sqlite:///falahati_safferon.db  (the default)
   ADMIN_USERNAME   admin panel username
   ADMIN_PASSWORD   admin panel password
   ```

3. Run:

   ```
   python3 app.py
   ```

   The app creates the SQLite database (`instance/falahati_safferon.db`) and
   its tables on first start. Open http://127.0.0.1:5000.
   The admin panel is at /admin (no public link by design).

   For development, set `FLASK_DEBUG=1` to enable the debugger. `HOST` and
   `PORT` can change the bind address; the default is `127.0.0.1:5000`.

## Notes

- Passwords are stored with Werkzeug hashing (scrypt). Old SHA-256 hashes are
  still accepted at login.
- User passwords and admin credentials are compared in constant time.
- About-us HTML is sanitized with a tag/attribute allowlist before saving.
- Uploaded product images are limited to 5 MB and to png/jpg/jpeg/webp/gif.
