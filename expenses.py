#!/usr/bin/env python3
"""
expenses.py - data and logic for the Personal Expense Tracker
=============================================================

This module holds everything that deals with the expense data itself:
loading and saving the JSON file, adding / editing / removing expenses,
filtering, totals, budget checks and CSV export.

It does not ask the user anything and does not print reports. Typing and
menus live in main.py, printed reports live in reports.py, and general
helpers (money formatting, input questions) live in utils.py.

Data layout (stored in expenses.json)
-------------------------------------
    {
        "expenses": [
            {"id": 1, "amount": "250.00", "category": "Food",
             "date": "2026-12-12", "note": "Lunch"}
        ],
        "budget": "20000.00",      # or null when no budget is set
        "next_id": 2               # ID given to the next new expense
    }

Amounts are stored as text and handled with the Decimal type, so there are
no floating-point rounding errors (for example 0.1 + 0.2 is exactly 0.30).

Requires only the Python standard library (Python 3.6+).
"""

import csv
import json
import os
from datetime import date
from decimal import Decimal

from utils import MONTH_FORMAT

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Data files live in the same folder as this script, so the program works
# no matter which folder the terminal is in.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "expenses.json")
CSV_FILE = os.path.join(BASE_DIR, "expenses_export.csv")

# Categories offered when adding an expense. Users may also type their own.
DEFAULT_CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Health",
    "Entertainment",
    "Education",
    "Other",
]


# ---------------------------------------------------------------------------
# Data storage
# ---------------------------------------------------------------------------

def load_data():
    """
    Load expenses and settings from the JSON data file.

    If the file does not exist, an empty data set is returned. If the file
    is damaged or unreadable, a warning is printed and an empty data set is
    returned instead of crashing.

    Returns:
        dict: {"expenses": [...], "budget": str or None, "next_id": int}
    """
    empty = {"expenses": [], "budget": None, "next_id": 1}

    if not os.path.exists(DATA_FILE):
        return empty

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if isinstance(data, dict) and isinstance(data.get("expenses"), list):
            data.setdefault("budget", None)
            data.setdefault("next_id", len(data["expenses"]) + 1)
            return data
        print("Warning: data file has an unexpected format. Starting empty.")
    except (json.JSONDecodeError, OSError):
        print("Warning: could not read the data file. Starting empty.")
    return empty


def save_data(data):
    """
    Save all expenses and settings to the JSON data file.

    Args:
        data (dict): The data dictionary returned by load_data().

    Returns:
        bool: True if saved successfully, False otherwise (an error
        message is printed in that case).
    """
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        return True
    except OSError as error:
        print(f"Error: could not save data ({error}).")
        return False


# ---------------------------------------------------------------------------
# Adding, finding, editing and removing expenses
# ---------------------------------------------------------------------------

def month_of(expense):
    """
    Return the "YYYY-MM" part of an expense's date.

    Args:
        expense (dict): An expense record.

    Returns:
        str: For example "2026-12".
    """
    return expense["date"][:7]


def add_expense(data, amount, category, when, note=""):
    """
    Create a new expense and add it to the data.

    The caller is responsible for saving the data afterwards.

    Args:
        data (dict): The data dictionary (modified in place).
        amount (str): A valid amount, for example "250.00".
        category (str): The category name.
        when (str): The date as "YYYY-MM-DD".
        note (str): Optional note.

    Returns:
        dict: The newly created expense record.
    """
    expense = {
        "id": data["next_id"],
        "amount": amount,
        "category": category,
        "date": when,
        "note": note,
    }
    data["expenses"].append(expense)
    data["next_id"] += 1
    return expense


def find_expense(data, expense_id):
    """
    Look up an expense by its ID.

    Args:
        data (dict): The data dictionary.
        expense_id (int): The ID to look for.

    Returns:
        dict or None: The matching expense, or None if there is none.
    """
    for expense in data["expenses"]:
        if expense["id"] == expense_id:
            return expense
    return None


def update_expense(expense, amount, category, when, note):
    """
    Replace the details of an existing expense.

    The caller is responsible for saving the data afterwards.

    Args:
        expense (dict): The expense to change (modified in place).
        amount (str): The new amount.
        category (str): The new category.
        when (str): The new date as "YYYY-MM-DD".
        note (str): The new note.
    """
    expense["amount"] = amount
    expense["category"] = category
    expense["date"] = when
    expense["note"] = note


def remove_expense(data, expense):
    """
    Remove an expense from the data.

    The caller is responsible for saving the data afterwards.

    Args:
        data (dict): The data dictionary (modified in place).
        expense (dict): The expense to remove.
    """
    data["expenses"].remove(expense)


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

def filter_by_month(data, month):
    """
    Get all expenses from one month.

    Args:
        data (dict): The data dictionary.
        month (str): A month as "YYYY-MM".

    Returns:
        list[dict]: The matching expenses.
    """
    return [e for e in data["expenses"] if month_of(e) == month]


def filter_by_category(data, category):
    """
    Get all expenses in one category (upper/lower case is ignored).

    Args:
        data (dict): The data dictionary.
        category (str): The category name.

    Returns:
        list[dict]: The matching expenses.
    """
    wanted = category.strip().lower()
    return [e for e in data["expenses"] if e["category"].lower() == wanted]


# ---------------------------------------------------------------------------
# Totals and budget
# ---------------------------------------------------------------------------

def total_of(expense_list):
    """
    Add up the amounts of a list of expenses.

    Args:
        expense_list (list[dict]): The expenses to add up.

    Returns:
        Decimal: The total (zero for an empty list).
    """
    return sum((Decimal(e["amount"]) for e in expense_list), Decimal("0"))


def total_for_month(data, month):
    """
    Add up all expenses in one month.

    Args:
        data (dict): The data dictionary.
        month (str): A month as "YYYY-MM".

    Returns:
        Decimal: The total spent in that month.
    """
    return total_of(filter_by_month(data, month))


def totals_by_category(expense_list):
    """
    Add up spending for each category.

    Args:
        expense_list (list[dict]): The expenses to group.

    Returns:
        dict: Category name -> Decimal total.
    """
    totals = {}
    for e in expense_list:
        totals[e["category"]] = (
            totals.get(e["category"], Decimal("0")) + Decimal(e["amount"])
        )
    return totals


def totals_by_month(expense_list):
    """
    Add up spending for each month.

    Args:
        expense_list (list[dict]): The expenses to group.

    Returns:
        dict: Month ("YYYY-MM") -> Decimal total.
    """
    totals = {}
    for e in expense_list:
        totals[month_of(e)] = (
            totals.get(month_of(e), Decimal("0")) + Decimal(e["amount"])
        )
    return totals


def set_budget(data, value):
    """
    Set or clear the monthly budget.

    The caller is responsible for saving the data afterwards.

    Args:
        data (dict): The data dictionary (modified in place).
        value (Decimal or None): The new budget, or None to clear it.
    """
    data["budget"] = None if value is None else str(value)


def budget_status(data, today=None):
    """
    Work out how much of the current month's budget has been used.

    Args:
        data (dict): The data dictionary.
        today (datetime.date, optional): Date to treat as "today". Defaults
            to the real current date.

    Returns:
        dict or None: None if no budget is set. Otherwise a dictionary with
        the keys "month", "budget", "spent" and "left" ("left" is negative
        when the budget has been exceeded).
    """
    if not data["budget"]:
        return None

    month = (today or date.today()).strftime(MONTH_FORMAT)
    budget = Decimal(data["budget"])
    spent = total_for_month(data, month)
    return {
        "month": month,
        "budget": budget,
        "spent": spent,
        "left": budget - spent,
    }


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_csv(data, path=CSV_FILE):
    """
    Export all expenses to a CSV file, oldest first.

    Args:
        data (dict): The data dictionary.
        path (str): Where to write the file. Defaults to CSV_FILE.

    Returns:
        int: The number of expenses written.

    Raises:
        OSError: If the file cannot be written.
    """
    rows = sorted(data["expenses"], key=lambda e: (e["date"], e["id"]))

    # utf-8-sig lets Excel read non-English text correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Date", "Category", "Amount", "Note"])
        for e in rows:
            writer.writerow([e["id"], e["date"], e["category"],
                             e["amount"], e["note"]])
    return len(rows)