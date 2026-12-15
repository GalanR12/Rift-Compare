from pathlib import Path

import pytest

from config import settings


def test_database_defaults_to_sqlite(monkeypatch, tmp_path):
    sqlite_path = tmp_path / "test.sqlite3"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("SQLITE_PATH", str(sqlite_path))

    database = settings.build_database_config()

    assert database == {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": sqlite_path,
    }


def test_database_defaults_to_repository_sqlite_path(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SQLITE_PATH", raising=False)

    database = settings.build_database_config()

    assert database["NAME"] == Path(settings.BASE_DIR) / "db.sqlite3"


def test_database_parses_azure_postgresql_url(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://rift_admin:p%40ssword@db.example.com:5432/rift_compare?sslmode=require",
    )

    database = settings.build_database_config()

    assert database["ENGINE"] == "django.db.backends.postgresql"
    assert database["NAME"] == "rift_compare"
    assert database["USER"] == "rift_admin"
    assert database["PASSWORD"] == "p@ssword"
    assert database["HOST"] == "db.example.com"
    assert database["PORT"] == 5432
    assert database["OPTIONS"] == {"sslmode": "require"}
    assert database["CONN_MAX_AGE"] == settings.DATABASE_CONN_MAX_AGE_SECONDS
    assert database["CONN_HEALTH_CHECKS"] is True


def test_postgres_url_uses_default_port_and_supports_short_scheme(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://rift_admin:secret@db.example.com/rift_compare")

    database = settings.build_database_config()

    assert database["PORT"] == 5432
    assert database["OPTIONS"] == {}


@pytest.mark.parametrize(
    "database_url",
    [
        "sqlite:///tmp/test.sqlite3",
        "postgresql:///rift_compare",
        "postgresql://rift_admin:secret@db.example.com/",
    ],
)
def test_database_rejects_invalid_database_urls(monkeypatch, database_url):
    monkeypatch.setenv("DATABASE_URL", database_url)

    with pytest.raises(ValueError):
        settings.build_database_config()


def test_env_list_ignores_empty_entries(monkeypatch):
    monkeypatch.setenv("TEST_ORIGINS", "https://one.example, ,https://two.example")

    assert settings.env_list("TEST_ORIGINS", "http://localhost:5173") == [
        "https://one.example",
        "https://two.example",
    ]


def test_csrf_trusted_origins_can_differ_from_cors_origins(monkeypatch):
    monkeypatch.setenv(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "https://frontend.example, https://admin.example",
    )

    origins = settings.build_csrf_trusted_origins(["http://localhost:5173"])

    assert origins == ["https://frontend.example", "https://admin.example"]


def test_csrf_trusted_origins_fall_back_to_cors_origins(monkeypatch):
    monkeypatch.delenv("DJANGO_CSRF_TRUSTED_ORIGINS", raising=False)

    origins = settings.build_csrf_trusted_origins(["https://frontend.example"])

    assert origins == ["https://frontend.example"]
