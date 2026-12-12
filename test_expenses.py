#!/usr/bin/env python3
"""
test_expenses.py - automated tests for the Personal Expense Tracker
===================================================================

Tests the logic in utils.py and expenses.py using only the standard
library's unittest module. Nothing here touches your real expenses.json:
every test that saves or exports a file uses a temporary folder.

What is tested
--------------
* utils.py     : to_decimal(), money(), parse_date(), is_valid_month()
* expenses.py  : add / find / update / remove, filtering, totals (including
                 exact Decimal arithmetic), budget status, load/save of the
                 JSON file (including missing and damaged files) and CSV
                 export
* expenses.csv : the sample file is checked to be in the same format that
                 the program exports

How to run (from the project folder)
------------------------------------
    python -m unittest -v

or, if you have pytest installed:
    pytest -v
"""

import contextlib
import csv
import io
import os
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from unittest import mock

# Make sure the project files can be imported no matter where the tests are
# started from.
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import expenses as ex  # noqa: E402
import utils  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def empty_data():
    """Return a fresh, empty data dictionary like load_data() would."""
    return {"expenses": [], "budget": None, "next_id": 1}


def sample_data():
    """
    Return a small data set used by several tests.

    Contains three expenses in December 2026 and one in November 2026.
    """
    data = empty_data()
    ex.add_expense(data, "250.50", "Food", "2026-12-01", "Lunch")
    ex.add_expense(data, "120.00", "Transport", "2026-12-05", "Taxi")
    ex.add_expense(data, "99.00", "Food", "2026-12-10", "")
    ex.add_expense(data, "500.00", "Bills", "2026-11-20", "Internet")
    return data


def quiet():
    """Return a context manager that hides anything printed inside it."""
    return contextlib.redirect_stdout(io.StringIO())


# ---------------------------------------------------------------------------
# utils.py
# ---------------------------------------------------------------------------

class UtilsTests(unittest.TestCase):
    """Tests for the conversion and formatting helpers in utils.py."""

    def test_to_decimal_accepts_valid_amounts(self):
        self.assertEqual(utils.to_decimal("250"), Decimal("250.00"))
        self.assertEqual(utils.to_decimal("99.5"), Decimal("99.50"))
        self.assertEqual(utils.to_decimal(" 12.345 "), Decimal("12.34"))

    def test_to_decimal_ignores_commas(self):
        self.assertEqual(utils.to_decimal("1,250.5"), Decimal("1250.50"))

    def test_to_decimal_rejects_invalid_amounts(self):
        for bad in ("", "abc", "0", "-5", "nan", "inf", "12abc"):
            with self.subTest(text=bad):
                self.assertIsNone(utils.to_decimal(bad))

    def test_money_formats_with_currency_and_commas(self):
        self.assertEqual(utils.money(Decimal("1250")), "Rs. 1,250.00")
        self.assertEqual(utils.money("99.5"), "Rs. 99.50")
        self.assertEqual(utils.money("1234567.891"), "Rs. 1,234,567.89")

    def test_parse_date(self):
        self.assertEqual(utils.parse_date("2026-12-12"), date(2026, 12, 12))
        for bad in ("2026-13-01", "12-12-2026", "2026-02-30", "", "hello"):
            with self.subTest(text=bad):
                self.assertIsNone(utils.parse_date(bad))

    def test_is_valid_month(self):
        self.assertTrue(utils.is_valid_month("2026-12"))
        for bad in ("2026-13", "2026", "12-2026", "", "abc"):
            with self.subTest(text=bad):
                self.assertFalse(utils.is_valid_month(bad))


# ---------------------------------------------------------------------------
# expenses.py - adding, finding, editing, removing
# ---------------------------------------------------------------------------

class ExpenseOperationsTests(unittest.TestCase):
    """Tests for add_expense, find_expense, update_expense, remove_expense."""

    def test_add_expense_assigns_increasing_ids(self):
        data = empty_data()
        first = ex.add_expense(data, "10.00", "Food", "2026-12-01")
        second = ex.add_expense(data, "20.00", "Food", "2026-12-02")
        self.assertEqual((first["id"], second["id"]), (1, 2))
        self.assertEqual(data["next_id"], 3)
        self.assertEqual(len(data["expenses"]), 2)

    def test_add_expense_stores_all_fields(self):
        data = empty_data()
        expense = ex.add_expense(data, "99.50", "Books", "2026-12-12", "Novel")
        self.assertEqual(expense, {
            "id": 1, "amount": "99.50", "category": "Books",
            "date": "2026-12-12", "note": "Novel",
        })

    def test_add_expense_note_defaults_to_empty(self):
        data = empty_data()
        expense = ex.add_expense(data, "10.00", "Food", "2026-12-01")
        self.assertEqual(expense["note"], "")

    def test_ids_are_not_reused_after_removal(self):
        data = empty_data()
        first = ex.add_expense(data, "10.00", "Food", "2026-12-01")
        ex.remove_expense(data, first)
        second = ex.add_expense(data, "20.00", "Food", "2026-12-02")
        self.assertEqual(second["id"], 2)

    def test_find_expense(self):
        data = sample_data()
        self.assertEqual(ex.find_expense(data, 2)["category"], "Transport")
        self.assertIsNone(ex.find_expense(data, 999))

    def test_update_expense_changes_all_fields(self):
        data = sample_data()
        expense = ex.find_expense(data, 1)
        ex.update_expense(expense, "300.00", "Shopping", "2026-12-02", "Shirt")
        self.assertEqual(ex.find_expense(data, 1), {
            "id": 1, "amount": "300.00", "category": "Shopping",
            "date": "2026-12-02", "note": "Shirt",
        })

    def test_remove_expense(self):
        data = sample_data()
        expense = ex.find_expense(data, 2)
        ex.remove_expense(data, expense)
        self.assertIsNone(ex.find_expense(data, 2))
        self.assertEqual(len(data["expenses"]), 3)

    def test_month_of(self):
        self.assertEqual(ex.month_of({"date": "2026-12-12"}), "2026-12")


# ---------------------------------------------------------------------------
# expenses.py - filtering
# ---------------------------------------------------------------------------

class FilterTests(unittest.TestCase):
    """Tests for filter_by_month and filter_by_category."""

    def test_filter_by_month(self):
        data = sample_data()
        self.assertEqual(len(ex.filter_by_month(data, "2026-12")), 3)
        self.assertEqual(len(ex.filter_by_month(data, "2026-11")), 1)
        self.assertEqual(ex.filter_by_month(data, "2026-01"), [])

    def test_filter_by_category_ignores_case_and_spaces(self):
        data = sample_data()
        self.assertEqual(len(ex.filter_by_category(data, "food")), 2)
        self.assertEqual(len(ex.filter_by_category(data, "  FOOD ")), 2)

    def test_filter_by_category_no_match(self):
        self.assertEqual(ex.filter_by_category(sample_data(), "Health"), [])


# ---------------------------------------------------------------------------
# expenses.py - totals and budget
# ---------------------------------------------------------------------------

class TotalsAndBudgetTests(unittest.TestCase):
    """Tests for the totals, grouping and budget functions."""

    def test_total_of_empty_list_is_zero(self):
        self.assertEqual(ex.total_of([]), Decimal("0"))

    def test_total_of_is_exact(self):
        # With floats, 0.1 + 0.2 is 0.30000000000000004. Decimal is exact.
        data = empty_data()
        ex.add_expense(data, "0.10", "Other", "2026-12-01")
        ex.add_expense(data, "0.20", "Other", "2026-12-01")
        self.assertEqual(ex.total_of(data["expenses"]), Decimal("0.30"))

    def test_total_for_month(self):
        data = sample_data()
        self.assertEqual(ex.total_for_month(data, "2026-12"),
                         Decimal("469.50"))
        self.assertEqual(ex.total_for_month(data, "2026-11"),
                         Decimal("500.00"))
        self.assertEqual(ex.total_for_month(data, "2026-01"), Decimal("0"))

    def test_totals_by_category(self):
        totals = ex.totals_by_category(sample_data()["expenses"])
        self.assertEqual(totals, {
            "Food": Decimal("349.50"),
            "Transport": Decimal("120.00"),
            "Bills": Decimal("500.00"),
        })

    def test_totals_by_month(self):
        totals = ex.totals_by_month(sample_data()["expenses"])
        self.assertEqual(totals, {
            "2026-12": Decimal("469.50"),
            "2026-11": Decimal("500.00"),
        })

    def test_set_budget_and_clear(self):
        data = empty_data()
        ex.set_budget(data, Decimal("20000.00"))
        self.assertEqual(data["budget"], "20000.00")
        ex.set_budget(data, None)
        self.assertIsNone(data["budget"])

    def test_budget_status_is_none_without_budget(self):
        self.assertIsNone(ex.budget_status(sample_data(), date(2026, 12, 15)))

    def test_budget_status_within_budget(self):
        data = sample_data()
        ex.set_budget(data, Decimal("1000.00"))
        status = ex.budget_status(data, date(2026, 12, 15))
        self.assertEqual(status["month"], "2026-12")
        self.assertEqual(status["budget"], Decimal("1000.00"))
        # Only December expenses count; the November one is ignored.
        self.assertEqual(status["spent"], Decimal("469.50"))
        self.assertEqual(status["left"], Decimal("530.50"))

    def test_budget_status_over_budget_is_negative(self):
        data = sample_data()
        ex.set_budget(data, Decimal("300.00"))
        status = ex.budget_status(data, date(2026, 12, 15))
        self.assertEqual(status["left"], Decimal("-169.50"))

    def test_budget_status_uses_the_month_of_today(self):
        data = sample_data()
        ex.set_budget(data, Decimal("1000.00"))
        status = ex.budget_status(data, date(2026, 11, 30))
        self.assertEqual(status["month"], "2026-11")
        self.assertEqual(status["spent"], Decimal("500.00"))


# ---------------------------------------------------------------------------
# expenses.py - saving and loading
# ---------------------------------------------------------------------------

class StorageTests(unittest.TestCase):
    """Tests for load_data and save_data using a temporary JSON file."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "expenses.json")

        # Point the module at the temporary file for the duration of a test.
        patcher = mock.patch.object(ex, "DATA_FILE", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_raw(self, text):
        """Write text straight into the temporary data file."""
        with open(self.path, "w", encoding="utf-8") as file:
            file.write(text)

    def test_load_missing_file_returns_empty_data(self):
        self.assertEqual(ex.load_data(), empty_data())

    def test_save_then_load_round_trip(self):
        data = sample_data()
        ex.set_budget(data, Decimal("5000.00"))
        self.assertTrue(ex.save_data(data))
        self.assertEqual(ex.load_data(), data)

    def test_load_damaged_file_returns_empty_data_with_warning(self):
        self.write_raw("{ this is not valid json")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            data = ex.load_data()
        self.assertEqual(data, empty_data())
        self.assertIn("Warning", output.getvalue())

    def test_load_wrong_format_returns_empty_data(self):
        self.write_raw("[1, 2, 3]")
        with quiet():
            data = ex.load_data()
        self.assertEqual(data, empty_data())

    def test_load_fills_in_missing_settings(self):
        self.write_raw('{"expenses": [{"id": 1, "amount": "10.00", '
                       '"category": "Food", "date": "2026-12-01", '
                       '"note": ""}]}')
        data = ex.load_data()
        self.assertIsNone(data["budget"])
        self.assertEqual(data["next_id"], 2)

    def test_save_reports_failure_when_folder_is_missing(self):
        bad_path = os.path.join(self.tmp.name, "missing_folder", "x.json")
        with mock.patch.object(ex, "DATA_FILE", bad_path):
            with quiet():
                self.assertFalse(ex.save_data(empty_data()))


# ---------------------------------------------------------------------------
# expenses.py - CSV export
# ---------------------------------------------------------------------------

def read_csv_rows(path):
    """Read a CSV file and return its rows as a list of lists."""
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.reader(file))


class ExportTests(unittest.TestCase):
    """Tests for export_csv."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "out.csv")

    def test_export_writes_header_and_rows_oldest_first(self):
        count = ex.export_csv(sample_data(), self.path)
        rows = read_csv_rows(self.path)

        self.assertEqual(count, 4)
        self.assertEqual(rows[0], ["ID", "Date", "Category", "Amount", "Note"])
        self.assertEqual(len(rows), 5)
        dates = [row[1] for row in rows[1:]]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(rows[1], ["4", "2026-11-20", "Bills", "500.00",
                                   "Internet"])

    def test_export_of_empty_data_has_only_the_header(self):
        self.assertEqual(ex.export_csv(empty_data(), self.path), 0)
        self.assertEqual(len(read_csv_rows(self.path)), 1)

    def test_export_keeps_commas_and_quotes_in_notes(self):
        data = empty_data()
        ex.add_expense(data, "10.00", "Food", "2026-12-01",
                       'Lunch, with "friends"')
        ex.export_csv(data, self.path)
        self.assertEqual(read_csv_rows(self.path)[1][4],
                         'Lunch, with "friends"')

    def test_export_raises_oserror_for_bad_path(self):
        bad_path = os.path.join(self.tmp.name, "missing_folder", "out.csv")
        with self.assertRaises(OSError):
            ex.export_csv(sample_data(), bad_path)


# ---------------------------------------------------------------------------
# The sample expenses.csv file
# ---------------------------------------------------------------------------

SAMPLE_CSV = os.path.join(HERE, "expenses.csv")


@unittest.skipUnless(os.path.exists(SAMPLE_CSV),
                     "expenses.csv is not in the project folder")
class SampleCsvTests(unittest.TestCase):
    """Checks that the sample expenses.csv matches the export format."""

    def setUp(self):
        self.rows = read_csv_rows(SAMPLE_CSV)

    def test_header(self):
        self.assertEqual(self.rows[0],
                         ["ID", "Date", "Category", "Amount", "Note"])

    def test_every_row_is_valid(self):
        ids = set()
        for row in self.rows[1:]:
            with self.subTest(row=row):
                self.assertEqual(len(row), 5)
                self.assertTrue(row[0].isdigit())
                self.assertIsNotNone(utils.parse_date(row[1]))
                self.assertTrue(row[2].strip())
                self.assertEqual(utils.to_decimal(row[3]), Decimal(row[3]))
                ids.add(row[0])
        self.assertEqual(len(ids), len(self.rows) - 1, "IDs must be unique")

    def test_rows_are_sorted_like_the_export(self):
        keys = [(row[1], int(row[0])) for row in self.rows[1:]]
        self.assertEqual(keys, sorted(keys))

    def test_export_reproduces_the_sample_file(self):
        """Loading the sample rows and exporting them gives the same rows."""
        data = empty_data()
        for row in self.rows[1:]:
            data["expenses"].append({
                "id": int(row[0]), "date": row[1], "category": row[2],
                "amount": row[3], "note": row[4],
            })

        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "out.csv")
            ex.export_csv(data, out)
            self.assertEqual(read_csv_rows(out), self.rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)