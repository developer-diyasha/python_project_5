#!/usr/bin/env python3
"""
reports.py - printed reports for the Personal Expense Tracker
=============================================================

Everything that prints a table or a report on screen:

* print_expense_table(): a list of expenses as a table, newest first.
* show_budget_status(): how much of this month's budget has been used.
* show_summary(): total spent, spending per category (with a bar chart)
  and spending per month.

These functions only read the data and print. They never change it.

Requires only the Python standard library (Python 3.6+).
"""

import expenses as ex
from utils import money

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Width (in characters) of the longest bar in the category chart.
BAR_WIDTH = 30


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

def print_expense_table(expense_list):
    """
    Print expenses as a table, newest first, followed by their total.

    Args:
        expense_list (list[dict]): The expenses to display.
    """
    rows = sorted(expense_list, key=lambda e: (e["date"], e["id"]),
                  reverse=True)

    print(f"\n{'ID':>4}  {'Date':<10}  {'Category':<14}  "
          f"{'Amount':>14}  Note")
    print("-" * 66)
    for e in rows:
        print(f"{e['id']:>4}  {e['date']:<10}  {e['category'][:14]:<14}  "
              f"{money(e['amount']):>14}  {e['note']}")
    print("-" * 66)
    print(f"{len(rows)} expense(s), total {money(ex.total_of(rows))}")


def show_budget_status(data):
    """
    Show how much of this month's budget has been used.

    Prints nothing if no budget has been set. Prints a warning when the
    budget has been exceeded.

    Args:
        data (dict): The data dictionary.
    """
    status = ex.budget_status(data)
    if status is None:
        return

    print(f"\nBudget for {status['month']}: {money(status['budget'])} | "
          f"Spent: {money(status['spent'])}")
    if status["left"] >= 0:
        print(f"Remaining: {money(status['left'])}")
    else:
        print(f"WARNING: You are over budget by "
              f"{money(-status['left'])}!")


def show_summary(data):
    """
    Show a spending summary: total, per category and per month.

    The category list is sorted from the highest to the lowest spending and
    includes each category's share and a simple bar chart. The budget
    status is shown at the end if a budget has been set.

    Args:
        data (dict): The data dictionary.
    """
    print("\n--- Summary ---")
    expense_list = data["expenses"]
    if not expense_list:
        print("No expenses recorded yet.")
        return

    grand_total = ex.total_of(expense_list)
    print(f"Total spent: {money(grand_total)} "
          f"across {len(expense_list)} expense(s)")

    # --- Spending per category, largest first, with a bar chart. ---
    per_category = ex.totals_by_category(expense_list)
    biggest = max(per_category.values())

    print("\nBy category:")
    for name, amount in sorted(per_category.items(),
                               key=lambda item: item[1], reverse=True):
        bar = "#" * max(1, int(amount / biggest * BAR_WIDTH))
        share = amount / grand_total * 100
        print(f"  {name[:14]:<14} {money(amount):>14} "
              f"{share:5.1f}%  {bar}")

    # --- Spending per month, oldest first. ---
    per_month = ex.totals_by_month(expense_list)

    print("\nBy month:")
    for month in sorted(per_month):
        print(f"  {month}  {money(per_month[month]):>14}")

    show_budget_status(data)