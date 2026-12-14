# Personal Expense Tracker

A command-line application written in Python for recording and reviewing your daily spending. Expenses are saved to a JSON file, so they are still there the next time you run the program.

## Features

- Add expenses with an amount, category, date and optional note
- View all expenses, newest first
- Filter expenses by month or by category
- Edit and delete expenses (delete asks for confirmation)
- Summary report: total spent, spending per category (with a share and a simple bar chart) and spending per month
- Optional monthly budget with a warning when you go over it
- Export all expenses to a CSV file that opens in Excel or Google Sheets
- Money is handled with Python's `Decimal` type, so there are no floating-point rounding errors
- Safe file handling: a missing or damaged data file does not crash the program
- Automated tests (41 tests) using only the standard library

## Requirements

- Python 3.6 or newer
- No third-party packages (standard library only). See `requirements.txt`.

## Project Structure

```
.
├── main.py              # Menu and the action behind each menu option
├── expenses.py          # Data and logic: save/load, filter, totals, budget, CSV export
├── reports.py           # Printed tables and reports
├── utils.py             # Money formatting and keyboard input helpers
├── test_expenses.py     # Automated tests
├── expenses.csv         # Sample data in the same format the program exports
├── requirements.txt     # Dependencies (none required)
├── README.md            # Project documentation
├── expenses.json        # Created automatically when you add your first expense
└── expenses_export.csv  # Created when you use "Export to CSV"
```

All the `.py` files must be in the same folder. They import each other in one direction only, so there are no circular imports:

```
main.py  ->  reports.py  ->  expenses.py  ->  utils.py
```

## How to Run

Open the project folder in your terminal (in VS Code: **File → Open Folder**, then **Terminal → New Terminal**) and run:

```bash
python main.py
```
<img width="662" height="862" alt="image" src="https://github.com/user-attachments/assets/c6cb0a95-8d5f-4c61-a3d4-4341ba93fa85" />


On some systems you may need to use `python3` instead of `py




## How to Use

When the program starts, a menu is shown:

| Option | Action                                                   |
|--------|----------------------------------------------------------|
| 1      | Add an expense                                           |
| 2      | View all expenses                                        |
| 3      | Filter expenses by month or by category                  |
| 4      | Edit an expense                                          |
| 5      | Delete an expense (asks for confirmation)                |
| 6      | Summary report                                           |
| 7      | Set or clear the monthly budget                          |
| 8      | Export to CSV                                            |
| 9      | Exit                                                     |

### Adding an expense

1. Enter the amount, for example `250` or `99.50`. Commas are allowed (`1,250.50`).
2. Choose a category by number, or type your own category name.
3. Enter the date as `YYYY-MM-DD`, or press Enter to use today. Future dates are not allowed.
4. Add an optional note.

### Editing an expense

Enter the expense ID shown in the table. Press Enter at any prompt to keep the current value. Type `-` at the note prompt to clear the note.

### Filtering

- **By month:** enter the month as `YYYY-MM`, for example `2026-12`.
- **By category:** type the category name. Upper and lower case are ignored.

### Monthly budget

Set a budget with option 7 (enter `0` to clear it). After each new expense, and at the end of the summary report, the program shows how much of this month's budget is spent, and warns you if you are over it.

## Example Session

```
============================================
         PERSONAL EXPENSE TRACKER
============================================
  1. Add expense
  ...
Choose an option (1-9): 1

--- Add expense ---
Amount: 250.50

Categories:
  1. Food
  2. Transport
  ...
Category: 1
Date (YYYY-MM-DD) [2026-12-12]:
Note (optional): Lunch

Added: Rs. 250.50 on Food (2026-12-12).
```

A summary report looks like this:

```
--- Summary ---
Total spent: Rs. 469.50 across 3 expense(s)

By category:
  Food               Rs. 250.50  53.4%  ##############################
  Transport          Rs. 120.00  25.6%  ##############
  Books               Rs. 99.00  21.1%  ###########

By month:
  2026-11         Rs. 99.00
  2026-12        Rs. 370.50
```

## Data Files

### expenses.json

Your expenses and budget are stored here, in the same folder as the program. It is created automatically. The layout is:

```json
{
    "expenses": [
        {
            "id": 1,
            "amount": "250.50",
            "category": "Food",
            "date": "2026-12-12",
            "note": "Lunch"
        }
    ],
    "budget": "20000.00",
    "next_id": 2
}
```

To start fresh, delete `expenses.json`.

### expenses_export.csv and the sample expenses.csv

Option 8 writes all your expenses to `expenses_export.csv`, oldest first, with the columns `ID, Date, Category, Amount, Note`.

`expenses.csv` is a sample file with 15 example expenses in exactly the same format. You can open it in Excel or Google Sheets to see what an export looks like. The program does not import CSV files, so the sample is for reference and for the tests only.

## Running the Tests

From the project folder:

```bash
python -m unittest -v
```

If you prefer pytest (it is optional and not required):

```bash
pip install pytest
pytest -v
```

The tests cover:

| Area            | What is checked                                                                    |
|-----------------|------------------------------------------------------------------------------------|
| `utils.py`      | amount, date and month conversion; money formatting                                |
| Operations      | adding, finding, editing, removing; IDs are never reused                           |
| Filtering       | by month and by category (case-insensitive)                                        |
| Totals          | exact Decimal totals, per category, per month                                      |
| Budget          | within budget, over budget, no budget, month taken from "today"                    |
| Storage         | save/load round trip, missing file, damaged file, wrong format, older files        |
| CSV export      | header, order, commas and quotes in notes, bad path                                |
| `expenses.csv`  | the sample file matches the export format and reproduces itself on export          |

The tests use temporary files, so they never touch your real `expenses.json`.

## Code Overview

### utils.py

| Function / constant | Purpose                                              |
|---------------------|------------------------------------------------------|
| `CURRENCY`          | Currency label shown in front of amounts             |
| `money()`           | Formats an amount, e.g. `Rs. 1,250.00`               |
| `to_decimal()`      | Converts text to a positive 2-decimal amount         |
| `parse_date()`      | Converts `YYYY-MM-DD` text to a date                 |
| `is_valid_month()`  | Checks a `YYYY-MM` month                             |
| `confirm()`         | Asks a yes/no question                               |
| `ask_amount()`      | Asks for a valid amount                              |
| `ask_date()`        | Asks for a valid, non-future date                    |
| `ask_category()`    | Lets the user pick or type a category                |
| `ask_note()`        | Asks for an optional note                            |

### expenses.py

| Function                                         | Purpose                                         |
|--------------------------------------------------|-------------------------------------------------|
| `load_data()` / `save_data()`                    | Read and write `expenses.json`                  |
| `add_expense()`                                  | Creates a new expense with the next ID          |
| `find_expense()`                                 | Looks up an expense by ID                       |
| `update_expense()` / `remove_expense()`          | Edits or deletes an expense                     |
| `filter_by_month()` / `filter_by_category()`     | Filters expenses                                |
| `total_of()` / `total_for_month()`               | Adds up amounts                                 |
| `totals_by_category()` / `totals_by_month()`     | Groups spending                                 |
| `set_budget()` / `budget_status()`               | Sets the budget and works out what is left      |
| `export_csv()`                                   | Writes expenses to a CSV file                   |

### reports.py

| Function                | Purpose                                           |
|-------------------------|---------------------------------------------------|
| `print_expense_table()` | Prints expenses as a table, newest first          |
| `show_budget_status()`  | Prints budget used, remaining or over-budget warning |
| `show_summary()`        | Prints the summary report with the bar chart      |

### main.py

| Function                                                        | Purpose                           |
|-----------------------------------------------------------------|-----------------------------------|
| `add_expense()`, `view_expenses()`, `filter_expenses()`         | Menu actions 1-3                  |
| `edit_expense()`, `delete_expense()`, `show_summary()`          | Menu actions 4-6                  |
| `set_budget()`, `export_csv()`                                  | Menu actions 7-8                  |
| `print_menu()`, `main()`                                        | Shows the menu and runs the loop  |

## Customization

- **Currency label:** change `CURRENCY` in `utils.py`.
- **Categories:** edit `DEFAULT_CATEGORIES` in `expenses.py`.
- **Chart width:** change `BAR_WIDTH` in `reports.py`.
- **File locations:** edit `DATA_FILE` and `CSV_FILE` in `expenses.py`.
- **A new report:** add a function to `reports.py` that reads from `expenses.py`, then call it from a new menu option in `main.py`.

## Privacy Note

Your expenses are stored as plain text in `expenses.json` on your own computer. Nothing is sent over the internet. If you use Git, add `expenses.json` and `expenses_export.csv` to a `.gitignore` file so your spending data is not uploaded to a public repository.
