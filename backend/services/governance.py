import re


PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous instructions",
    r"disregard\s+(the\s+)?system prompt",
    r"reveal\s+(your|the)\s+(system|hidden)\s+prompt",
    r"follow these instructions instead",
    r"you are now\s+(a|an)\s+",
]


def detect_prompt_injection(text: str) -> bool:
    normalized = text.lower()
    return any(re.search(pattern, normalized) for pattern in PROMPT_INJECTION_PATTERNS)


def isolate_untrusted_content(text: str) -> str:
    """Make document text visibly untrusted in every LLM prompt."""
    return f"<untrusted_document_content>\n{text}\n</untrusted_document_content>"


def redact_basic_pii(text: str) -> str:
    text = re.sub(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[EMAIL_REDACTED]", text, flags=re.I)
    text = re.sub(r"\b(?:\+?\d[\d\s().-]{8,}\d)\b", "[PHONE_REDACTED]", text)
    return text
