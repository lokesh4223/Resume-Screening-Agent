"""Unit tests for security helpers."""

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("SecurePass1")
    assert hashed != "SecurePass1"
    assert verify_password("SecurePass1", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_access_and_refresh():
    access = create_access_token("user-123", "recruiter")
    refresh = create_refresh_token("user-123", "recruiter")
    access_payload = decode_token(access, expected_type="access")
    refresh_payload = decode_token(refresh, expected_type="refresh")
    assert access_payload["sub"] == "user-123"
    assert refresh_payload["type"] == "refresh"
