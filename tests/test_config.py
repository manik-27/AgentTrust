import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_sqlite():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DATABASE_URL="sqlite:///./agenttrust.db",
            SECRET_KEY="s" * 40,
            ADMIN_API_KEY="a" * 40,
        )


def test_production_rejects_short_secret_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DATABASE_URL="postgresql://user:pass@localhost/db",
            SECRET_KEY="short",
            ADMIN_API_KEY="a" * 40,
        )


def test_production_rejects_short_admin_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DATABASE_URL="postgresql://user:pass@localhost/db",
            SECRET_KEY="s" * 40,
            ADMIN_API_KEY="short",
        )


def test_production_accepts_valid_settings():
    config = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        DATABASE_URL="postgresql://user:pass@localhost/db",
        SECRET_KEY="s" * 40,
        ADMIN_API_KEY="a" * 40,
    )

    assert config.ENVIRONMENT == "production"
