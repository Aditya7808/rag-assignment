"""PII detection and masking helpers to protect staff personal data."""

import re

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# Matches international (+91 ...) or 10-digit mobile numbers without matching 4-digit extensions.
PHONE_PATTERN = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{5}[\s.-]?\d{5}\b"
)


def mask_pii(text: str) -> str:
    """Mask email addresses and phone numbers before logging or calling an LLM."""
    masked = EMAIL_PATTERN.sub("[EMAIL]", text)
    masked = PHONE_PATTERN.sub("[PHONE]", masked)
    return masked


def contains_pii(text: str) -> bool:
    """Return True if raw email addresses or phone numbers appear in text."""
    return bool(EMAIL_PATTERN.search(text) or PHONE_PATTERN.search(text))
