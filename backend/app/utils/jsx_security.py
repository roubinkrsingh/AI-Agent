from __future__ import annotations

import re


BANNED_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("fetch() calls are not allowed.", re.compile(r"fetch\s*\(", re.IGNORECASE)),
    ("axios usage is not allowed.", re.compile(r"\baxios\b", re.IGNORECASE)),
    ("Event handlers are not allowed in generated JSX.", re.compile(r"\bon[A-Z][A-Za-z0-9_]*\s*=", re.IGNORECASE)),
    ("script tags are not allowed.", re.compile(r"<\s*script", re.IGNORECASE)),
    ("iframe usage is not allowed.", re.compile(r"<\s*iframe", re.IGNORECASE)),
    ("eval() is not allowed.", re.compile(r"\beval\s*\(", re.IGNORECASE)),
    ("Function() constructors are not allowed.", re.compile(r"\bFunction\s*\(", re.IGNORECASE)),
    ("dangerouslySetInnerHTML is not allowed.", re.compile(r"dangerouslySetInnerHTML", re.IGNORECASE)),
    ("Import statements are not allowed.", re.compile(r"\bimport\b", re.IGNORECASE)),
    ("Export statements are not allowed.", re.compile(r"\bexport\b", re.IGNORECASE)),
    ("Function declarations are not allowed.", re.compile(r"\bfunction\b", re.IGNORECASE)),
    ("Arrow functions are not allowed.", re.compile(r"=>")),
)


def scan_jsx_security(jsx: str) -> list[str]:
    issues: list[str] = []
    for message, pattern in BANNED_PATTERNS:
        if pattern.search(jsx):
            issues.append(message)
    return issues

