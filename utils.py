#!/usr/bin/env python3
"""
utils.py - shared helpers for the Personal Expense Tracker
==========================================================

General-purpose helpers that do not depend on the expense data:

* Display settings (currency label, date and month formats).
* Converting and formatting values: money(), to_decimal(), parse_date(),
  is_valid_month().
* Keyboard input helpers that keep asking until the answer is valid:
  ask_amount(), ask_date(), ask_category(), ask_note() and confirm().

This module imports nothing from the other project files, so every other
file can safely import it.

Requires only the Python standard library (Python 3.6+).
"""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Currency label used when printing amounts. Plain text is used instead of
# a symbol so it displays correctly in every terminal.
CURRENCY = "Rs."

# Date format used for input and storage (for example 2026-12-12).
DATE_FORMAT = "%Y-%m-%d"

# Month format used for filtering and grouping (for example 2026-12).
MONTH_FORMAT = "%Y-%m"


# ---------------------------------------------------------------------------
# Conversion and formatting helpers
# ---------------------------------------------------------------------------

def money(amount):
    """
    Format an amount for display, for example "Rs. 1,250.00".

    Args:
        amount (Decimal or str): The amount to format.

    Returns:
        str: The formatted text.
    """
    return f"{CURRENCY} {Decimal(amount):,.2f}"


def to_decimal(text):
    """
    Convert text to a positive Decimal rounded to 2 decimal places.

    Commas are ignored, so "1,250.5" becomes Decimal("1250.50").

    Args:
        text (str): The text to convert.

    Returns:
        Decimal or None: The amount, or None if the text is not a valid
        positive number.
    """
    try:
        value = Decimal(text.replace(",", "").strip())
    except InvalidOperation:
        return None
    if not value.is_finite() or value <= 0:
        return None
    return value.quantize(Decimal("0.01"))


def parse_date(text):
    """
    Convert "YYYY-MM-DD" text to a date object.

    Args:
        text (str): The text to convert.

    Returns:
        datetime.date or None: The date, or None if the text is invalid.
    """
    try:
        return datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        return None


def is_valid_month(text):
    """
    Check that text is a month in "YYYY-MM" format.

    Args:
        text (str): The text to check.

    Returns:
        bool: True if the text is a valid month.
    """
    try:
        datetime.strptime(text, MONTH_FORMAT)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------

def confirm(question):
    """
    Ask a yes/no question.

    Args:
        question (str): The question to display.

    Returns:
        bool: True for yes, False for no.
    """
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer 'y' or 'n'.")


def ask_amount(current=None):
    """
    Ask for an amount and validate it.

    When editing, pressing Enter keeps the current value.

    Args:
        current (str, optional): Existing amount, if editing.

    Returns:
        str: A valid amount stored as text, for example "250.00".
    """
    suffix = f" [{current}]" if current else ""
    while True:
        raw = input(f"Amount{suffix}: ").strip()
        if raw == "" and current is not None:
            return current
        value = to_decimal(raw)
        if value is not None:
            return str(value)
        print("Please enter a positive number, for example 250 or 99.50.")


def ask_date(current=None):
    """
    Ask for a date in YYYY-MM-DD format.

    Pressing Enter uses today's date (or keeps the current date when
    editing). Future dates are not allowed.

    Args:
        current (str, optional): Existing date, if editing.

    Returns:
        str: A valid date as "YYYY-MM-DD".
    """
    default = current or date.today().strftime(DATE_FORMAT)
    while True:
        raw = input(f"Date (YYYY-MM-DD) [{default}]: ").strip()
        if raw == "":
            return default

        parsed = parse_date(raw)
        if parsed is None:
            print("Invalid date. Use the format YYYY-MM-DD, "
                  "for example 2026-12-12.")
            continue
        if parsed > date.today():
            print("The date cannot be in the future.")
            continue
        return parsed.strftime(DATE_FORMAT)


def ask_category(categories, current=None):
    """
    Let the user pick a category from a list, or type a new one.

    When editing, pressing Enter keeps the current category.

    Args:
        categories (list[str]): The categories to offer.
        current (str, optional): Existing category, if editing.

    Returns:
        str: The chosen category name.
    """
    print("\nCategories:")
    for number, name in enumerate(categories, start=1):
        print(f"  {number}. {name}")
    print("  (or type your own category name)")

    suffix = f" [{current}]" if current else ""
    while True:
        raw = input(f"Category{suffix}: ").strip()
        if raw == "" and current is not None:
            return current
        if raw.isdigit() and 1 <= int(raw) <= len(categories):
            return categories[int(raw) - 1]
        if raw and not raw.isdigit():
            return raw.title()
        print("Please choose a number from the list or type a name.")


def ask_note(current=None):
    """
    Ask for an optional note.

    When editing, pressing Enter keeps the current note and typing a
    single dash (-) clears it.

    Args:
        current (str, optional): Existing note, if editing.

    Returns:
        str: The note text, or an empty string.
    """
    suffix = f" [{current}]" if current else ""
    note = input(f"Note (optional){suffix}: ").strip()
    if note == "":
        return current if current is not None else ""
    if note == "-":
        return ""
    return note