"""Make code names searchable as words.

Postgres full-text search splits `ensure_text_type` at the underscores, but keeps
`RegistryError` as one word ("registryerror"), so a search for "registry error" would miss it.
We add the word parts of mixed-case names to the text before Postgres indexes it, and run every
query through the same function so both sides are split the same way.
"""

import re

IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# One word part: "HTTP" in HTTPServer, "Server", "error", "2" ...
WORD_PART = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")


def split_name(name: str) -> list[str]:
    """`RegistryError` -> ["registry", "error"]; `ensure_text_type` -> ["ensure", "text", "type"]."""
    return [part.lower() for part in WORD_PART.findall(name)]


def searchable(text: str) -> str:
    """The text plus the word parts of every mixed-case name in it (each name once)."""
    extra = []
    seen = set()
    for name in IDENTIFIER.findall(text):
        has_upper = any(ch.isupper() for ch in name)
        has_lower = any(ch.islower() for ch in name)
        if has_upper and has_lower and name not in seen:  # CamelCase / mixedCase only
            seen.add(name)
            extra.extend(split_name(name))
    if not extra:
        return text
    return text + "\n" + " ".join(extra)
