#!/usr/bin/env python3
"""
Personal Expense Tracker - main program
=======================================

A command-line application for recording and reviewing your daily spending.

This file contains the main menu and the actions behind each menu option.
The rest of the project is split into three helper files that must be in
the same folder:

    expenses.py   data and logic: saving, filtering, totals, budget, CSV
    reports.py    printed tables and reports
    utils.py      money formatting and keyboard input helpers

Features
--------
* Add expenses with an amount, category, date and optional note.
* View all expenses, newest first.
* Filter expenses by month or by category.
* Edit and delete expenses.
* Summary report: total spent, spending per category (with a simple bar
  chart) and a per-month breakdown.
* Optional monthly budget with a warning when you go over it.
* Export all expenses to a CSV file that opens in Excel or Google Sheets.
* Data is saved automatically to expenses.json next to this script, so
  it is still there the next time you run the program.

How to run
----------
    python main.py

Requires only the Python standard library (Python 3.6+).
"""

import expenses as ex
import reports
import utils

# ---------------------------------------------------------------------------
# Input helper that needs the expense data
# ---------------------------------------------------------------------------

def ask_expense(data, prompt):
    """
    Ask for an expense ID and look the expense up.

    Args:
        data (dict): The data dictionary.
        prompt (str): The question to display.

    Returns:
        dict or None: The matching expense, or None if the input was not a
        valid ID or no expense has that ID (a message is printed).
    """
    raw = input(prompt).strip()
    if not raw.isdigit():
        print("Please enter a valid ID number.")
        return None

    expense = ex.find_expense(data, int(raw))
    if expense is None:
        print("No expense found with that ID.")
    return expense


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------

def add_expense(data):
    """
    Ask for the details of a new expense and add it.

    Args:
        data (dict): The data dictionary (modified in place).
    """
    print("\n--- Add expense ---")
    amount = utils.ask_amount()
    category = utils.ask_category(ex.DEFAULT_CATEGORIES)
    when = utils.ask_date()
    note = utils.ask_note()

    ex.add_expense(data, amount, category, when, note)

    if ex.save_data(data):
        print(f"\nAdded: {utils.money(amount)} on {category} ({when}).")
        reports.show_budget_status(data)


def view_expenses(data):
    """
    Show all expenses, newest first.

    Args:
        data (dict): The data dictionary.
    """
    print("\n--- All expenses ---")
    if not data["expenses"]:
        print("No expenses recorded yet.")
        return
    reports.print_expense_table(data["expenses"])


def filter_expenses(data):
    """
    Show expenses filtered by month or by category.

    Args:
        data (dict): The data dictionary.
    """
    print("\n--- Filter expenses ---")
    if not data["expenses"]:
        print("No expenses recorded yet.")
        return

    print("  1. By month")
    print("  2. By category")
    choice = input("Choose 1 or 2: ").strip()

    if choice == "1":
        month = input("Month (YYYY-MM): ").strip()
        if not utils.is_valid_month(month):
            print("Invalid month. Use the format YYYY-MM, "
                  "for example 2026-12.")
            return
        matches = ex.filter_by_month(data, month)
    elif choice == "2":
        name = input("Category name: ").strip()
        if not name:
            print("Category cannot be empty.")
            return
        matches = ex.filter_by_category(data, name)
    else:
        print("Invalid choice.")
        return

    if not matches:
        print("No matching expenses found.")
        return
    reports.print_expense_table(matches)


def edit_expense(data):
    """
    Edit an existing expense. Press Enter to keep a value.

    Args:
        data (dict): The data dictionary (modified in place).
    """
    print("\n--- Edit expense ---")
    if not data["expenses"]:
        print("No expenses recorded yet.")
        return

    expense = ask_expense(data, "ID of the expense to edit: ")
    if expense is None:
        return

    print("\nPress Enter to keep a value. Type - to clear the note.\n")
    amount = utils.ask_amount(expense["amount"])
    category = utils.ask_category(ex.DEFAULT_CATEGORIES, expense["category"])
    when = utils.ask_date(expense["date"])
    note = utils.ask_note(expense["note"])

    ex.update_expense(expense, amount, category, when, note)
    if ex.save_data(data):
        print("Expense updated.")


def delete_expense(data):
    """
    Delete an expense after asking for confirmation.

    Args:
        data (dict): The data dictionary (modified in place).
    """
    print("\n--- Delete expense ---")
    if not data["expenses"]:
        print("No expenses recorded yet.")
        return

    expense = ask_expense(data, "ID of the expense to delete: ")
    if expense is None:
        return

    print(f"\n{expense['date']}  {expense['category']}  "
          f"{utils.money(expense['amount'])}  {expense['note']}")
    if utils.confirm("Delete this expense permanently?"):
        ex.remove_expense(data, expense)
        if ex.save_data(data):
            print("Expense deleted.")
    else:
        print("Deletion cancelled.")


def show_summary(data):
    """
    Show the summary report.

    Args:
        data (dict): The data dictionary.
    """
    reports.show_summary(data)


def set_budget(data):
    """
    Set or clear the monthly budget.

    Args:
        data (dict): The data dictionary (modified in place).
    """
    print("\n--- Monthly budget ---")
    if data["budget"]:
        print(f"Current budget: {utils.money(data['budget'])}")
    else:
        print("No budget is set.")

    raw = input("New monthly budget (Enter to keep, 0 to clear): ").strip()
    if raw == "":
        return
    if raw == "0":
        ex.set_budget(data, None)
        if ex.save_data(data):
            print("Budget cleared.")
        return

    value = utils.to_decimal(raw)
    if value is None:
        print("Please enter a positive number.")
        return

    ex.set_budget(data, value)
    if ex.save_data(data):
        print(f"Monthly budget set to {utils.money(value)}.")


def export_csv(data):
    """
    Export all expenses to a CSV file next to this script.

    Args:
        data (dict): The data dictionary.
    """
    print("\n--- Export to CSV ---")
    if not data["expenses"]:
        print("No expenses to export.")
        return

    try:
        count = ex.export_csv(data)
        print(f"Exported {count} expense(s) to:\n  {ex.CSV_FILE}")
    except OSError as error:
        print(f"Error: could not write the file ({error}).")


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------

def print_menu():
    """Print the main menu."""
    print("\n" + "=" * 44)
    print("         PERSONAL EXPENSE TRACKER")
    print("=" * 44)
    print("  1. Add expense")
    print("  2. View all expenses")
    print("  3. Filter expenses")
    print("  4. Edit expense")
    print("  5. Delete expense")
    print("  6. Summary report")
    print("  7. Set monthly budget")
    print("  8. Export to CSV")
    print("  9. Exit")


def main():
    """
    Run the main menu loop.

    Loads the saved data, then keeps showing the menu until the user
    chooses to exit. Ctrl+C or end-of-input also exits gracefully.
    """
    data = ex.load_data()

    # Menu choice -> function that handles it.
    actions = {
        "1": add_expense,
        "2": view_expenses,
        "3": filter_expenses,
        "4": edit_expense,
        "5": delete_expense,
        "6": show_summary,
        "7": set_budget,
        "8": export_csv,
    }

    try:
        while True:
            print_menu()
            choice = input("Choose an option (1-9): ").strip()

            if choice == "9":
                break
            action = actions.get(choice)
            if action:
                action(data)
            else:
                print("Invalid choice. Please enter a number from 1 to 9.")
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram interrupted.")

    print("\nGoodbye! Your expenses are saved.")


# Only run the program when executed directly, not when imported as a module.
if __name__ == "__main__":
    main()