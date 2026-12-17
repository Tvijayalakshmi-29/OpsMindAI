"""Log sanitization, secret redaction, upload validation, and remediation safety guards."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

ALLOWED_UPLOAD_EXTENSIONS = {".log", ".txt", ".json"}

SECRET_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    ("groq_key", re.compile(r"\bgsk_[A-Za-z0-9]{16,}\b"), "[REDACTED:groq_key]"),
    ("hindsight_key", re.compile(r"\bhsk?_[A-Za-z0-9_\-]{16,}\b"), "[REDACTED:hindsight_key]"),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "[REDACTED:api_key]"),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"), "[REDACTED:github_token]"),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED:aws_access_key]"),
    ("bearer_token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"), "Bearer [REDACTED:token]"),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "[REDACTED:jwt]",
    ),
    (
        "connection_uri_credentials",
        re.compile(r"([a-zA-Z][a-zA-Z0-9+\-.]*://[^:\s/@]+:)([^@\s]+)(@)"),
        r"\1[REDACTED:password]\3",
    ),
    (
        "key_value_secret",
        re.compile(
            r"(?i)\b(password|passwd|pwd|secret|api_key|apikey|access_token|auth_token|private_key)\s*([=:])\s*([^\s,;\"']+)"
        ),
        r"\1\2[REDACTED:secret]",
    ),
    (
        "pem_private_key",
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
        "[REDACTED:private_key_block]",
    ),
]

DESTRUCTIVE_COMMAND_PATTERNS = [
    re.compile(r"(?i)\brm\s+-rf\b"),
    re.compile(r"(?i)\bdrop\s+(table|database|schema)\b"),
    re.compile(r"(?i)\bdelete\s+from\b"),
    re.compile(r"(?i)\btruncate\s+table\b"),
    re.compile(r"(?i)\bkubectl\s+(delete|drain|cordon)\b"),
    re.compile(r"(?i)\bsystemctl\s+(stop|restart|kill)\b"),
    re.compile(r"(?i)\balter\s+system\b"),
    re.compile(r"(?i)\bkill\s+-9\b"),
]


@dataclass
class SanitizationResult:
    sanitized_text: str
    redactions_count: int
    redacted_categories: List[str]


def sanitize_logs(raw_text: str) -> SanitizationResult:
    """Redact API keys, credentials, JWTs, and connection passwords before LLM/Hindsight storage."""
    text = raw_text
    total_count = 0
    categories: List[str] = []

    for label, pattern, replacement in SECRET_PATTERNS:
        text, matches = pattern.subn(replacement, text)
        if matches > 0:
            total_count += matches
            categories.append(label)

    return SanitizationResult(
        sanitized_text=text.strip(),
        redactions_count=total_count,
        redacted_categories=categories,
    )


def validate_uploaded_log_file(filename: str, content_bytes: bytes, max_bytes: int) -> str:
    """Validate uploaded log file extension, size, and UTF-8 text content."""
    if not filename:
        raise ValueError("Uploaded file must have a valid filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{ext}'. Allowed types: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}."
        )

    if len(content_bytes) == 0:
        raise ValueError("Uploaded log file is empty.")

    if len(content_bytes) > max_bytes:
        raise ValueError(f"Uploaded file exceeds maximum allowed size of {max_bytes // 1024} KB.")

    try:
        decoded = content_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Uploaded file must be valid UTF-8 encoded text.") from exc

    if len(decoded.strip()) < 10:
        raise ValueError("Uploaded log file contains too little text to analyze (minimum 10 characters).")

    return decoded


def requires_human_approval(text: str) -> bool:
    """Check whether a recommended remediation step touches production state or destructive commands."""
    if any(p.search(text) for p in DESTRUCTIVE_COMMAND_PATTERNS):
        return True
    # Production configuration/remediation changes always require human review
    return True
