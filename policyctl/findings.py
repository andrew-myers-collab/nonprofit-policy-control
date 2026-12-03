"""Finding record and the error type that maps to exit code 2."""
from collections import namedtuple

Finding = namedtuple("Finding", "path line id severity message")


class InputError(Exception):
    """A file or option the user gave is unreadable or invalid."""


def sort_key(f):
    return (f.path, f.line or 0, f.id)


def counts(findings):
    return {
        "ERROR": sum(f.severity == "ERROR" for f in findings),
        "WARN": sum(f.severity == "WARN" for f in findings),
    }


def days_text(n):
    return "1 day" if n == 1 else f"{n} days"
