import pytest
import jwt

from app.core.tokens import (
    ALGORITHM,
    create_access_token,
    verify_access_token,
)
from app.core.config import settings


def test_create_and_verify_token():
    token = create_access_token("agent-123", ["agents:read"])
    payload = verify_access_token(token)

    assert payload["sub"] == "agent-123"
    assert payload["scopes"] == ["agents:read"]


def test_token_rejects_unsupported_scope():
    with pytest.raises(ValueError):
        create_access_token("agent-123", ["admin:everything"])


def test_token_rejects_tampering():
    token = create_access_token("agent-123", ["agents:read"])
    tampered = token[:-5] + "abcde"

    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(tampered)


def test_token_rejects_wrong_secret():
    token = create_access_token("agent-123", ["agents:read"])

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(token, "x" * 64, algorithms=[ALGORITHM])


def test_token_rejects_unapproved_algorithm():
    token = create_access_token("agent-123", ["agents:read"])

    with pytest.raises(jwt.InvalidAlgorithmError):
        jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=["HS384"],
        )
