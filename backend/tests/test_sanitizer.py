"""Unit tests for log sanitization, secret redaction, and upload validation."""

import pytest

from app.services.sanitizer import sanitize_logs, validate_uploaded_log_file


def test_sanitize_logs_redacts_secrets_and_db_passwords():
    raw = (
        "ERROR Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.signature123456\n"
        "GROQ=gsk_supersecretkey1234567890\n"
        "HINDSIGHT=hsk_secret_token_9876543210\n"
        "DB=postgresql://admin:MyS3cr3tPass@db.internal:5432/prod\n"
        "password=topsecretvalue"
    )
    res = sanitize_logs(raw)
    assert "gsk_supersecretkey1234567890" not in res.sanitized_text
    assert "hsk_secret_token_9876543210" not in res.sanitized_text
    assert "MyS3cr3tPass" not in res.sanitized_text
    assert "topsecretvalue" not in res.sanitized_text
    assert "eyJhbGciOiJIUzI1NiJ9" not in res.sanitized_text
    assert res.redactions_count >= 5


def test_validate_uploaded_log_file_accepts_valid_log():
    content = b"2026-12-17 ERROR HikariPool connection timeout after 30000ms"
    decoded = validate_uploaded_log_file("incident.log", content, max_bytes=1024 * 1024)
    assert "HikariPool" in decoded


def test_validate_uploaded_log_file_rejects_bad_extension_or_oversize():
    with pytest.raises(ValueError, match="Unsupported file extension"):
        validate_uploaded_log_file("malware.exe", b"123456789012345", max_bytes=1024)

    with pytest.raises(ValueError, match="exceeds maximum allowed size"):
        validate_uploaded_log_file("big.log", b"A" * 2048, max_bytes=1024)

    with pytest.raises(ValueError, match="empty"):
        validate_uploaded_log_file("empty.txt", b"", max_bytes=1024)
