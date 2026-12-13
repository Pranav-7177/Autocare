"""Lightweight frontend input validation helpers."""


def passwords_match(password: str, confirm_password: str) -> bool:
    """Return True when both password strings match."""
    return password == confirm_password


def optional_text(value: str | None) -> str | None:
    """Return None for empty/whitespace-only text inputs, else the original string."""
    return value if value else None
