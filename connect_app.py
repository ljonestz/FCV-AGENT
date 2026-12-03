"""Posit Connect WSGI entry point.

Unlike ``wsgi.py`` (Render), this does not apply gevent monkey patching:
Connect runs the app under its own server. The app is served under a path
prefix (/fcv-screener/), so the frontend uses relative URLs only.
"""
from app import app

application = app

__all__ = ["app", "application"]
