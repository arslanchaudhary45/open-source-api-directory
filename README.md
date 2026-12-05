# Open Source API Directory

Create a searchable directory of public APIs with categories and
documentation links — browse by category or auth type, search by
name, and add new APIs to the directory.

The seed directory lists real, well-known public APIs
(JSONPlaceholder, OpenWeatherMap, REST Countries, GitHub REST API,
Open Library, PokéAPI, NASA Open APIs, Dog CEO, CoinGecko, NewsAPI)
as directory entries with categories and doc links. Entries only —
no live calls are made to those APIs.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Web app

```bash
python app.py
# open http://127.0.0.1:5000 (or set PORT=5001 python app.py)
```

The dashboard shows stat cards, a form to add an API, and the
searchable, filterable directory table with API and Docs links per
entry.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Architecture

- `api_directory.py` — service layer: entries in `apis.json`,
  validation (URLs, auth, CORS), filtering/search and stats; thin
  `cmd_*` CLI wrappers on top.
- `app.py` — Flask app: thin routes that call the service functions.
- `templates/` — Jinja templates (`base.html`, `index.html`).
- `static/` — shared `style.css` and `app.js`.
- `tests/test_api_directory.py` — pytest unit tests for the service layer.

## CLI

```bash
python3 api_directory.py --help
python3 api_directory.py add "My API" --category Development --description "Does things." --url https://api.example.com --docs-url https://docs.example.com --auth none --cors yes
python3 api_directory.py list
python3 api_directory.py list --category Weather --auth none --search weather
python3 api_directory.py delete 1
python3 api_directory.py stats
```
