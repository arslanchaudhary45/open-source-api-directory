#!/usr/bin/env python3
"""Open Source API Directory — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`api_directory`, then renders a
page or redirects. All rules (validation, ids, filtering, stats)
live in ``api_directory.py``; nothing about APIs is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before:
python3 api_directory.py --help
"""

from __future__ import annotations

import os
import sys

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import api_directory

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Open Source API Directory"
APP_TAGLINE = "Searchable public APIs with categories and documentation links"

AUTH_BADGE = {"none": "green", "apiKey": "amber", "OAuth": "indigo"}


def with_badges(entry: dict) -> dict:
    """Return a copy of ``entry`` decorated with a badge class."""
    return {**entry, "auth_badge": AUTH_BADGE.get(entry["auth"], "gray")}


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, add form and the searchable directory."""
    category = request.args.get("category", "all")
    auth = request.args.get("auth", "all")
    search = request.args.get("search", "")
    try:
        entries = api_directory.list_entries(category, auth, search)
        stats = api_directory.directory_stats()
        cats = api_directory.categories()
    except api_directory.DirectoryError as exc:
        flash(str(exc), "error")
        entries, stats, cats = [], {"total": 0, "categories": 0,
                                    "no_auth": 0, "by_category": {}}, []
    rows = [with_badges(e) for e in entries]
    return render_template("index.html", entries=rows, stats=stats,
                           categories=cats, category=category, auth=auth,
                           search=search,
                           auth_types=api_directory.AUTH_TYPES)


@app.route("/add", methods=["POST"])
def add() -> str:
    """Add an entry from the dashboard form, then go back."""
    try:
        entry = api_directory.add_entry(
            request.form.get("name", ""),
            request.form.get("category", ""),
            request.form.get("description", ""),
            request.form.get("url", ""),
            request.form.get("docs_url", ""),
            request.form.get("auth", "none"),
            request.form.get("https") == "on",
            request.form.get("cors", "unknown"))
    except api_directory.DirectoryError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added API [{entry['id']}] {entry['name']!r}.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:entry_id>", methods=["POST"])
def delete(entry_id: int) -> str:
    """Delete an entry, then go back to the list."""
    try:
        entry = api_directory.delete_entry(entry_id)
    except api_directory.DirectoryError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted API [{entry['id']}] {entry['name']!r}.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
