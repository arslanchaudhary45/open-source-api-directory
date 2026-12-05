"""Unit tests for the Open Source API Directory service layer.

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``api_directory.DATA_FILE`` is
pointed at ``tmp_path``), so they never touch the real ``apis.json``.
"""

from __future__ import annotations

import json

import pytest

import api_directory


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh empty temporary data file per test."""
    data_file = tmp_path / "apis.json"
    data_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(api_directory, "DATA_FILE", str(data_file))


def test_seed_entries_present_when_no_file(tmp_path, monkeypatch):
    """The directory ships with 10 real well-known public APIs."""
    monkeypatch.setattr(api_directory, "DATA_FILE", str(tmp_path / "missing.json"))
    entries = api_directory.load_entries()
    assert len(entries) == 10
    names = {e["name"] for e in entries}
    assert {"JSONPlaceholder", "OpenWeatherMap", "REST Countries",
            "GitHub REST API", "PokéAPI"} <= names


def test_add_entry_defaults():
    """A new entry gets an id and the given defaults."""
    entry = api_directory.add_entry(
        "Test API", "Development", "Does testing.",
        "https://example.com/api", "https://example.com/docs")
    assert entry["id"] == 1
    assert entry["auth"] == "none"
    assert entry["https"] is True
    assert entry["cors"] == "unknown"


def test_add_entry_rejects_blank_fields():
    """Blank name, category or description is refused."""
    with pytest.raises(api_directory.DirectoryError, match="Name is required"):
        api_directory.add_entry("  ", "C", "D", "https://a.com", "https://a.com/d")
    with pytest.raises(api_directory.DirectoryError, match="Category is required"):
        api_directory.add_entry("N", "  ", "D", "https://a.com", "https://a.com/d")
    with pytest.raises(api_directory.DirectoryError, match="Description is required"):
        api_directory.add_entry("N", "C", "  ", "https://a.com", "https://a.com/d")


def test_add_entry_rejects_bad_urls_and_auth():
    """Non-HTTP URLs, bad auth and bad CORS are refused."""
    with pytest.raises(api_directory.DirectoryError, match="Invalid API URL"):
        api_directory.add_entry("N", "C", "D", "ftp://a.com", "https://a.com/d")
    with pytest.raises(api_directory.DirectoryError, match="Invalid docs URL"):
        api_directory.add_entry("N", "C", "D", "https://a.com", "a.com/d")
    with pytest.raises(api_directory.DirectoryError, match="Invalid auth"):
        api_directory.add_entry("N", "C", "D", "https://a.com",
                                "https://a.com/d", auth="basic")
    with pytest.raises(api_directory.DirectoryError, match="Invalid CORS"):
        api_directory.add_entry("N", "C", "D", "https://a.com",
                                "https://a.com/d", cors="maybe")


def test_add_entry_rejects_duplicate_name():
    """Two entries cannot share a name (case-insensitive)."""
    api_directory.add_entry("Test API", "C", "D", "https://a.com", "https://a.com/d")
    with pytest.raises(api_directory.DirectoryError, match="already exists"):
        api_directory.add_entry("test api", "C", "D", "https://b.com", "https://b.com/d")


def test_list_entries_filters_and_search():
    """Category, auth and search filters all work, sorted by name."""
    api_directory.add_entry("Zebra API", "Animals", "Zebras.", "https://z.com", "https://z.com/d", auth="apiKey")
    api_directory.add_entry("Alpha API", "Animals", "Alphas.", "https://a.com", "https://a.com/d")
    api_directory.add_entry("Beta API", "Weather", "Weather.", "https://b.com", "https://b.com/d", auth="apiKey")
    assert [e["name"] for e in api_directory.list_entries()] == ["Alpha API", "Beta API", "Zebra API"]
    assert [e["name"] for e in api_directory.list_entries(category="animals")] == ["Alpha API", "Zebra API"]
    assert [e["name"] for e in api_directory.list_entries(auth="apiKey")] == ["Beta API", "Zebra API"]
    assert [e["name"] for e in api_directory.list_entries(search="zebra")] == ["Zebra API"]


def test_list_entries_rejects_bad_auth():
    """An unknown auth filter raises."""
    with pytest.raises(api_directory.DirectoryError, match="Invalid auth"):
        api_directory.list_entries(auth="basic")


def test_categories_lists_used_categories():
    """Categories are the sorted set of stored categories."""
    api_directory.add_entry("A", "Zebra", "D", "https://a.com", "https://a.com/d")
    api_directory.add_entry("B", "Apple", "D", "https://b.com", "https://b.com/d")
    assert api_directory.categories() == ["Apple", "Zebra"]


def test_directory_stats_counts():
    """Stats count entries, categories and no-auth APIs."""
    stats = api_directory.directory_stats()
    assert stats == {"total": 0, "categories": 0, "no_auth": 0, "by_category": {}}
    api_directory.add_entry("A", "Animals", "D", "https://a.com", "https://a.com/d")
    api_directory.add_entry("B", "Animals", "D", "https://b.com", "https://b.com/d", auth="apiKey")
    stats = api_directory.directory_stats()
    assert stats["total"] == 2
    assert stats["categories"] == 1
    assert stats["no_auth"] == 1
    assert stats["by_category"] == {"Animals": 2}


def test_delete_entry_removes_and_missing_raises():
    """Deleting removes the entry; a missing id is an error."""
    api_directory.add_entry("Gone", "C", "D", "https://a.com", "https://a.com/d")
    deleted = api_directory.delete_entry(1)
    assert deleted["name"] == "Gone"
    assert api_directory.load_entries() == []
    with pytest.raises(api_directory.DirectoryError, match="No API entry with id 1"):
        api_directory.delete_entry(1)


def test_load_entries_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted apis.json starts empty instead of crashing."""
    bad_file = tmp_path / "apis.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(api_directory, "DATA_FILE", str(bad_file))
    assert api_directory.load_entries() == []


def test_save_and_load_round_trip():
    """Saved entries load back exactly."""
    api_directory.add_entry("Round trip", "C", "D", "https://a.com", "https://a.com/d")
    stored = json.loads(open(api_directory.DATA_FILE, encoding="utf-8").read())
    assert stored[0]["name"] == "Round trip"
    assert api_directory.load_entries()[0]["name"] == "Round trip"
