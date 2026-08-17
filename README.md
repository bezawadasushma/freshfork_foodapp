# FreshFork — Online Food Ordering System

Flask + SQLite backend, HTML/CSS/JS frontend.

## Features
- Browse menu by category, search dishes
- Add to cart (AJAX, no page reload) with live cart badge
- Cart page: increase/decrease quantity, remove items
- Checkout with delivery details + payment method
- Order confirmation page with order number
- Simple `/admin/orders` page to view and update order status
- SQLite database, auto-created and seeded with sample dishes on first run

## Project structure
```
foodapp/
├── app.py                 # Flask app (routes, DB, cart/session logic)
├── requirements.txt
├── foodapp.db              # created automatically on first run
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── cart.html
│   ├── checkout.html
│   ├── order_success.html
│   └── admin_orders.html
└── static/
    ├── css/style.css
    └── js/script.js
```

## Run locally
```bash
cd foodapp
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open **http://127.0.0.1:5000**

The database (`foodapp.db`) and sample menu items are created automatically the first time you run the app.

## Deploying to the cloud

**Option A — Render.com (free tier, easiest)**
1. Push this folder to a GitHub repo.
2. On Render: New → Web Service → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
   (add `gunicorn` to `requirements.txt` first: `pip install gunicorn` then freeze it)
5. Deploy — Render gives you a public URL.

**Option B — PythonAnywhere**
1. Upload the project files (or clone from GitHub) in a Bash console.
2. Create a virtualenv and `pip install -r requirements.txt`.
3. In the Web tab, create a new Flask web app pointing to `app.py`, set the working directory, and reload.

**Option C — Railway / Fly.io / Heroku**
Same idea: add a `Procfile` with:
```
web: gunicorn app:app
```
and a `runtime.txt` if you need to pin the Python version, then deploy via their CLI/GitHub integration.

**Important before going to production**
- Replace `app.secret_key` in `app.py` with a real random secret (e.g. `os.environ["SECRET_KEY"]`).
- Switch from SQLite to Postgres/MySQL for multi-user production traffic.
- Add authentication to `/admin/orders` (it's open to anyone right now — fine for a demo, not for production).
- Turn `debug=True` off in production (Gunicorn/production servers ignore it anyway, but don't run `python app.py` directly in prod).

## Extending it
- Add item images: drop files into `static/img/` and set `image` in `menu_items`, then reference `url_for('static', filename='img/' + item['image'])` in `index.html`.
- Add user accounts/login with Flask-Login for order history per user.
- Add an "edit menu" admin form (insert/update `menu_items`) the same way `admin_orders.html` works.
