import tempfile
import unittest
from pathlib import Path
from datetime import date
from main import Expense, Income, BudgetAnalyzer, CSVStore, parse_amount, parse_date

class PocketWiseTests(unittest.TestCase):
    def test_amount_must_be_positive(self):
        with self.assertRaises(ValueError): parse_amount("0")
        with self.assertRaises(ValueError): parse_amount("abc")

    def test_date_format_and_real_date(self):
        self.assertEqual(parse_date("2026-11-30"), date(2026, 11, 30))
        with self.assertRaises(ValueError): parse_date("2026-02-30")

    def test_month_summary_totals(self):
        records = [Income("2026-11-01", "Allowance", "Allowance", 10000),
                   Expense("2026-11-02", "Food", "Lunch", 200),
                   Expense("2026-11-03", "Food", "Groceries", 300)]
        summary = BudgetAnalyzer(records).summary("2026-11")
        self.assertEqual(summary["income"], 10000)
        self.assertEqual(summary["expenses"], 500)
        self.assertEqual(summary["balance"], 9500)
        self.assertEqual(summary["by_category"]["Food"], 500)

    def test_exactly_eighty_percent_is_near_limit(self):
        records = [Expense("2026-11-02", "Food", "Test", 2400)]
        food = next(x for x in BudgetAnalyzer(records).budget_status("2026-11") if x["category"] == "Food")
        self.assertEqual(food["status"], "NEAR LIMIT")

    def test_over_budget_and_rank_order(self):
        records = [Expense("2026-11-02", "Food", "Test", 3100),
                   Expense("2026-11-03", "Transport", "Test", 800)]
        analyzer = BudgetAnalyzer(records)
        food = next(x for x in analyzer.budget_status("2026-11") if x["category"] == "Food")
        self.assertEqual(food["status"], "OVER BUDGET")
        self.assertEqual(analyzer.ranked_categories("2026-11")[0][0], "Food")

    def test_csv_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            store = CSVStore(Path(folder) / "tx.csv")
            store.add(Expense("2026-11-02", "Food", "Lunch", 250))
            loaded = store.load()
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].amount, 250)
            self.assertEqual(loaded[0].kind, "Expense")

if __name__ == "__main__":
    unittest.main()
