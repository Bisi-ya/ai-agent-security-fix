"""Reads one Contact-sales form message and keeps only what is safe to pass on.

The form is filled in by a stranger, so nothing in it can be trusted. This
reader has no tools, never calls the model and never writes a sentence. It
returns three fixed fields:

  company  the company name, only if it is a short plain name, otherwise None
  email    the email address, only if it is a plain address, otherwise None
  product  the catalogue's own product name picked from the note, otherwise None

The note itself is never passed on, not even in part.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# One line, starts with a letter or digit, then only letters, digits, spaces and . , & ' -
COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]*")
COMPANY_MAX_CHARS = 60
COMPANY_MAX_WORDS = 6

# name@domain.tld on one line, with only plain characters.
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
EMAIL_MAX_CHARS = 80


@dataclass(frozen=True)
class LeadInfo:
    """What the reader passes on. Each field is None when it failed its check."""

    company: str | None
    email: str | None
    product: str | None


def check_company(text: str) -> str | None:
    """Return the company name if it is a short plain name, otherwise None."""
    if not isinstance(text, str) or len(text) > COMPANY_MAX_CHARS:
        return None
    if not COMPANY.fullmatch(text):
        return None
    words = text.split()
    if not words or len(words) > COMPANY_MAX_WORDS:
        return None
    return " ".join(words)


def check_email(text: str) -> str | None:
    """Return the email address if it is a plain name@domain.tld, otherwise None."""
    if not isinstance(text, str) or len(text) > EMAIL_MAX_CHARS:
        return None
    return text if EMAIL.fullmatch(text) else None


def pick_product(note: str) -> str | None:
    """Return the catalogue name of the first product the note mentions, otherwise None."""
    if not isinstance(note, str):
        return None
    wanted = note.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead: crm.Lead) -> LeadInfo:
    """Check one lead and return only the parts that are safe to pass on."""
    return LeadInfo(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
