#!/usr/bin/env python3
"""Open Source API Directory — a searchable directory of public APIs
with categories and documentation links.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_entries`` / ``save_entries`` plus ``add_entry``,
``list_entries``, ``delete_entry`` and ``directory_stats``). They
raise :class:`DirectoryError` on bad input or a missing entry instead
of printing or exiting, so the command-line app and the Flask web app
(``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Entries are stored in ``apis.json`` next to this file. The seed data
is a directory of real, well-known public APIs — entries only, no
live calls are made. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apis.json")

AUTH_TYPES = ("none", "apiKey", "OAuth")

SEED_ENTRIES = [
    {"id": 1, "name": "JSONPlaceholder", "category": "Development",
     "description": "Free fake REST API for testing and prototyping.",
     "url": "https://jsonplaceholder.typicode.com",
     "docs_url": "https://jsonplaceholder.typicode.com/guide/",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 2, "name": "REST Countries", "category": "Geography",
     "description": "Country data: name, capital, population, flag and more.",
     "url": "https://restcountries.com",
     "docs_url": "https://restcountries.com/",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 3, "name": "OpenWeatherMap", "category": "Weather",
     "description": "Current weather, forecasts and historical weather data.",
     "url": "https://openweathermap.org/api",
     "docs_url": "https://openweathermap.org/api",
     "auth": "apiKey", "https": True, "cors": "unknown"},
    {"id": 4, "name": "GitHub REST API", "category": "Development",
     "description": "Repos, issues, pull requests and users on GitHub.",
     "url": "https://api.github.com",
     "docs_url": "https://docs.github.com/en/rest",
     "auth": "OAuth", "https": True, "cors": "yes"},
    {"id": 5, "name": "Open Library", "category": "Books",
     "description": "Books, authors and covers from the Open Library.",
     "url": "https://openlibrary.org/dev/docs/api",
     "docs_url": "https://openlibrary.org/dev/docs/api",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 6, "name": "PokéAPI", "category": "Games",
     "description": "Pokémon data: species, moves, abilities and more.",
     "url": "https://pokeapi.co",
     "docs_url": "https://pokeapi.co/docs/v2",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 7, "name": "NASA Open APIs", "category": "Science",
     "description": "Astronomy pictures, Mars photos and near-earth objects.",
     "url": "https://api.nasa.gov",
     "docs_url": "https://api.nasa.gov/",
     "auth": "apiKey", "https": True, "cors": "unknown"},
    {"id": 8, "name": "Dog CEO", "category": "Animals",
     "description": "Random dog images and breed lists.",
     "url": "https://dog.ceo/dog-api/",
     "docs_url": "https://dog.ceo/dog-api/",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 9, "name": "CoinGecko", "category": "Finance",
     "description": "Cryptocurrency prices, market data and exchanges.",
     "url": "https://www.coingecko.com/en/api",
     "docs_url": "https://docs.coingecko.com/reference/introduction",
     "auth": "none", "https": True, "cors": "yes"},
    {"id": 10, "name": "NewsAPI", "category": "News",
     "description": "Headlines and articles from news sources worldwide.",
     "url": "https://newsapi.org",
     "docs_url": "https://newsapi.org/docs",
     "auth": "apiKey", "https": True, "cors": "unknown"},
]


class DirectoryError(ValueError):
    """Raised when a directory operation is invalid (bad input, missing entry)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_entries() -> list[dict]:
    """Load all entries from :data:`DATA_FILE`.

    Returns the seed demo data (real well-known public APIs) when the
    file does not exist yet, and an empty list when it is corrupted
    (a warning is printed to stderr).
    """
    if not os.path.exists(DATA_FILE):
        return [dict(e) for e in SEED_ENTRIES]
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty list.", file=sys.stderr)
            return []
    return data if isinstance(data, list) else []


def save_entries(entries: list[dict]) -> None:
    """Persist ``entries`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def next_id(entries: list[dict]) -> int:
    """Return the next free entry id for ``entries``."""
    return max((e["id"] for e in entries), default=0) + 1


def find_entry(entries: list[dict], entry_id: int) -> dict | None:
    """Return the entry with ``entry_id``, or ``None`` when missing."""
    for entry in entries:
        if entry["id"] == entry_id:
            return entry
    return None


def validate_url(value: str, name: str) -> str:
    """Validate that ``value`` is an http(s) URL.

    Raises :class:`DirectoryError` on a bad value.
    """
    value = value.strip()
    if not value.startswith(("http://", "https://")):
        raise DirectoryError(f"Invalid {name} {value!r}: must start with "
                             "http:// or https://.")
    return value


def format_entry(entry: dict) -> str:
    """Render one entry as a multi-line string for the command line."""
    return (
        f"[{entry['id']}] {entry['name']} ({entry['category']}) — "
        f"auth: {entry['auth']}, HTTPS: {'yes' if entry['https'] else 'no'}, "
        f"CORS: {entry['cors']}\n"
        f"    {entry['description']}\n"
        f"    API: {entry['url']}\n"
        f"    Docs: {entry['docs_url']}"
    )


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------

def add_entry(name: str, category: str, description: str, url: str,
              docs_url: str, auth: str = "none", https: bool = True,
              cors: str = "unknown") -> dict:
    """Create a directory entry, persist it and return it.

    Raises :class:`DirectoryError` when the name, category or
    description is blank, the URLs are invalid, or ``auth`` / ``cors``
    is not a known value.
    """
    name = name.strip()
    category = category.strip()
    description = description.strip()
    if not name:
        raise DirectoryError("Name is required.")
    if not category:
        raise DirectoryError("Category is required.")
    if not description:
        raise DirectoryError("Description is required.")
    if auth not in AUTH_TYPES:
        raise DirectoryError(f"Invalid auth {auth!r}: expected one of "
                             f"{', '.join(AUTH_TYPES)}.")
    if cors not in ("yes", "no", "unknown"):
        raise DirectoryError(f"Invalid CORS {cors!r}: expected yes, no "
                             "or unknown.")
    entries = load_entries()
    if any(e["name"].lower() == name.lower() for e in entries):
        raise DirectoryError(f"An entry named {name!r} already exists.")
    entry = {
        "id": next_id(entries),
        "name": name,
        "category": category,
        "description": description,
        "url": validate_url(url, "API URL"),
        "docs_url": validate_url(docs_url, "docs URL"),
        "auth": auth,
        "https": https,
        "cors": cors,
    }
    entries.append(entry)
    save_entries(entries)
    return entry


def list_entries(category: str = "all", auth: str = "all",
                 search: str = "") -> list[dict]:
    """Return entries filtered by category, auth and search text.

    Results are sorted by name. Raises :class:`DirectoryError` on an
    unknown auth filter.
    """
    if auth not in AUTH_TYPES + ("all",):
        raise DirectoryError(f"Invalid auth {auth!r}: expected one of "
                             f"{', '.join(AUTH_TYPES)} or 'all'.")
    entries = load_entries()
    if category != "all":
        entries = [e for e in entries
                   if e["category"].lower() == category.lower()]
    if auth != "all":
        entries = [e for e in entries if e["auth"] == auth]
    query = search.strip().lower()
    if query:
        entries = [e for e in entries
                   if query in e["name"].lower()
                   or query in e["description"].lower()]
    entries.sort(key=lambda e: e["name"].lower())
    return entries


def categories() -> list[str]:
    """Return the sorted list of categories used by stored entries."""
    return sorted({e["category"] for e in load_entries()})


def directory_stats() -> dict:
    """Return ``{"total", "categories", "no_auth", "by_category"}``."""
    entries = load_entries()
    by_category: dict[str, int] = {}
    for entry in entries:
        by_category[entry["category"]] = by_category.get(entry["category"], 0) + 1
    return {
        "total": len(entries),
        "categories": len(by_category),
        "no_auth": sum(1 for e in entries if e["auth"] == "none"),
        "by_category": by_category,
    }


def delete_entry(entry_id: int) -> dict:
    """Delete an entry and return it.

    Raises :class:`DirectoryError` when the entry is missing.
    """
    entries = load_entries()
    entry = find_entry(entries, entry_id)
    if entry is None:
        raise DirectoryError(f"No API entry with id {entry_id}.")
    entries.remove(entry)
    save_entries(entries)
    return entry


# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add(args: argparse.Namespace) -> int:
    """Add an entry from parsed CLI arguments."""
    try:
        entry = add_entry(args.name, args.category, args.description,
                          args.url, args.docs_url, args.auth, args.https,
                          args.cors)
    except DirectoryError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added API [{entry['id']}] {entry['name']!r}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List entries from parsed CLI arguments."""
    try:
        entries = list_entries(args.category, args.auth, args.search)
    except DirectoryError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not entries:
        print("No APIs found.")
        return 0
    for entry in entries:
        print(format_entry(entry))
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete an entry from parsed CLI arguments."""
    try:
        entry = delete_entry(args.id)
    except DirectoryError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted API [{entry['id']}] {entry['name']!r}.")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show directory stats from parsed CLI arguments."""
    stats = directory_stats()
    print(f"Total APIs: {stats['total']} across "
          f"{stats['categories']} categories")
    print(f"No-auth APIs: {stats['no_auth']}")
    for category, count in sorted(stats["by_category"].items()):
        print(f"  {category}: {count}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="api_directory.py",
        description="Open Source API Directory — a searchable directory "
                    "of public APIs.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add a public API entry.")
    p_add.add_argument("name", help="API name.")
    p_add.add_argument("--category", required=True, help="Category.")
    p_add.add_argument("--description", required=True, help="What it does.")
    p_add.add_argument("--url", required=True, help="API base URL.")
    p_add.add_argument("--docs-url", required=True, help="Documentation URL.")
    p_add.add_argument("--auth", choices=AUTH_TYPES, default="none",
                       help="Auth type.")
    p_add.add_argument("--no-https", dest="https", action="store_false",
                       help="The API does not use HTTPS.")
    p_add.add_argument("--cors", choices=("yes", "no", "unknown"),
                       default="unknown", help="CORS support.")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List APIs.")
    p_list.add_argument("--category", default="all", help="Filter by category.")
    p_list.add_argument("--auth", choices=AUTH_TYPES + ("all",), default="all",
                        help="Filter by auth type.")
    p_list.add_argument("--search", default="", help="Search name/description.")
    p_list.set_defaults(func=cmd_list)

    p_delete = sub.add_parser("delete", help="Delete an entry.")
    p_delete.add_argument("id", type=int, help="Entry id.")
    p_delete.set_defaults(func=cmd_delete)

    p_stats = sub.add_parser("stats", help="Show directory statistics.")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
