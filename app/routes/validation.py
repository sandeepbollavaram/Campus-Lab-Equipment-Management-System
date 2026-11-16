"""
Server-side validation helpers.

The browser form fields also have HTML 'required' / 'min' attributes, but
those can be bypassed, so every value is validated again here before it is
sent to MySQL. Business rules that involve stock (e.g. "cannot borrow more
than available") are enforced by the database triggers.
"""

import re
from datetime import date

DEPARTMENTS = ["CSE", "ECE", "EEE", "IT", "MECH", "CIVIL"]
EQUIPMENT_STATUSES = ["Active", "Under Maintenance", "Retired"]
MAINTENANCE_STATUSES = ["Scheduled", "In Progress", "Completed"]
LOAN_PERIODS = [1, 3, 7, 14, 30]

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9]{10}$")
ROLL_RE = re.compile(r"^[0-9]{2}[A-Z]{2,5}[0-9]{3}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,99}$")


class ValidationError(Exception):
    """Raised when a submitted form value is invalid."""


def text(form, field: str, label: str, max_len: int = 100, pattern=None, hint: str = "",
         upper: bool = False) -> str:
    value = (form.get(field) or "").strip()
    if upper:
        value = value.upper()  # normalise before validating, e.g. roll numbers
    if not value:
        raise ValidationError(f"{label} is required.")
    if len(value) > max_len:
        raise ValidationError(f"{label} must be at most {max_len} characters.")
    if pattern is not None and not pattern.match(value):
        raise ValidationError(f"{label} is not valid. {hint}".strip())
    return value


def choice(form, field: str, label: str, options) -> str:
    value = (form.get(field) or "").strip()
    if value not in options:
        raise ValidationError(f"Please choose a valid {label}.")
    return value


def integer(form, field: str, label: str, minimum: int | None = None, maximum: int | None = None) -> int:
    raw = (form.get(field) or "").strip()
    try:
        value = int(raw)
    except ValueError:
        raise ValidationError(f"{label} must be a whole number.") from None
    if minimum is not None and value < minimum:
        raise ValidationError(f"{label} must be at least {minimum}.")
    if maximum is not None and value > maximum:
        raise ValidationError(f"{label} must be at most {maximum}.")
    return value


def date_value(form, field: str, label: str) -> date:
    raw = (form.get(field) or "").strip()
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError(f"{label} must be a valid date.") from None
