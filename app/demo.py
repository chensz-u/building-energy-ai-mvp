"""Explicit offline demo. The production application still requires PostgreSQL."""
from app.main import create_app
from app.sample_data import load_public_sample


app = create_app(rows=load_public_sample())
