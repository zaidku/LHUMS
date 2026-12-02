"""Vercel entry point: the whole UMS as one serverless Flask app.

Vercel runs this file for every request (see vercel.json). The tables are created on the first start against
DATABASE_URL (Postgres), so a new database needs no separate setup step.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db  # noqa: E402
from app import models  # noqa: E402,F401  (registers every table)

app = create_app(os.getenv('FLASK_ENV', 'production'))

with app.app_context():
    try:
        db.create_all()
    except Exception as exc:  # the database may be waking up; the next start tries again
        app.logger.warning('create_all skipped: %s', exc)
