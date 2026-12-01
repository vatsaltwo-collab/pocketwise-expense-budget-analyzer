"""PocketWise: Personal Expense and Budget Analyzer.
A command-line Python project that records income/expenses in CSV, summarizes
monthly activity, ranks categories and applies rule-based budget alerts.
Run: python main.py
"""
import csv
from datetime import datetime, date
from pathlib import Path
from collections import defaultdict

DATA_FILE = Path(__file__).with_name("transactions.csv")
FIELDS = ["date", "type", "category", "description", "amount"]
BUDGETS = {
    "Food": 3000.0,
    "Transport": 1500.0,
    "Education": 2500.0,
    "Entertainment": 1000.0,
    "Shopping": 1200.0,
    "Health": 1500.0,
    "Other": 1000.0,
}


def parse_amount(value):
    """Convert a user value to a positive amount in rupees."""
    try:
        amount = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter a numeric amount, such as 250 or 99.50.") from exc
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    return round(amount, 2)


def parse_date(value):
    """Validate and return an ISO date (YYYY-MM-DD)."""
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (AttributeError, ValueError) as exc:
        raise ValueError("Date must be a real date in YYYY-MM-DD format.") from exc


def valid_month(value):
    """Return YYYY-MM after validating that the month exists."""
    try:
        datetime.strptime(value.strip(), "%Y-%m")
    except (AttributeError, ValueError) as exc:
        raise ValueError("Month must use YYYY-MM, for example 2026-11.") from exc
    return value.strip()


class Transaction:
    """Base domain entity. Amount is encapsulated behind a read-only property."""
    kind = "Transaction"

    def __init__(self, tx_date, category, description, amount):
        self.tx_date = parse_date(str(tx_date)) if not isinstance(tx_date, date) else tx_date
        self.category = str(category).strip()
        self.description = str(description).strip()
        if not self.category:
            raise ValueError("Category cannot be empty.")
        self.__amount = parse_amount(amount)

    @property
    def amount(self):
        return self.__amount

    def to_row(self):
        return {
            "date": self.tx_date.isoformat(),
            "type": self.kind,
            "category": self.category,
            "description": self.description,
            "amount": f"{self.amount:.2f}",
        }

    def display(self):
        return f"{self.tx_date} | {self.kind:<6} | {self.category:<14} | Rs {self.amount:>8.2f} | {self.description}"


class Expense(Transaction):
    """An outgoing transaction; inherits shared data and behaviour."""
    kind = "Expense"


class Income(Transaction):
    """An incoming transaction; inherits shared data and behaviour."""
    kind = "Income"


def transaction_from_row(row):
    kind = row["type"].strip().lower()
    if kind not in {"income", "expense"}:
        raise ValueError("type must be Income or Expense")
    cls = Income if kind == "income" else Expense
    return cls(row["date"], row["category"], row.get("description", ""), row["amount"])


class CSVStore:
    """CSV persistence boundary for transaction records."""
    def __init__(self, path=DATA_FILE):
        self.path = Path(path)
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", newline="", encoding="utf-8") as file:
                csv.DictWriter(file, fieldnames=FIELDS).writeheader()

    def load(self):
        records = []
        with self.path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for line_no, row in enumerate(reader, start=2):
                try:
                    records.append(transaction_from_row(row))
                except (KeyError, TypeError, ValueError) as exc:
                    print(f"Skipped invalid CSV row {line_no}: {exc}")
        return records

    def add(self, transaction):
        with self.path.open("a", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=FIELDS).writerow(transaction.to_row())


class BudgetAnalyzer:
    """Calculates summaries, budget statuses, rankings and recommendations."""
    def __init__(self, transactions, budgets=None):
        self.transactions = transactions
        self.budgets = budgets if budgets is not None else BUDGETS

    def for_month(self, month):
        month = valid_month(month)
        return [t for t in self.transactions if t.tx_date.strftime("%Y-%m") == month]

    def summary(self, month):
        records = self.for_month(month)
        income = sum(t.amount for t in records if isinstance(t, Income))
        expenses = [t for t in records if isinstance(t, Expense)]
        by_category = defaultdict(float)
        for item in expenses:
            by_category[item.category] += item.amount
        total_expenses = sum(by_category.values())
        return {
            "month": month,
            "income": income,
            "expenses": total_expenses,
            "balance": income - total_expenses,
            "by_category": dict(by_category),
            "count": len(records),
        }

    def budget_status(self, month):
        spent = self.summary(month)["by_category"]
        result = []
        for category, limit in self.budgets.items():
            amount = spent.get(category, 0.0)
            ratio = amount / limit if limit else 0.0
            if amount > limit:
                label = "OVER BUDGET"
            elif ratio >= 0.8:
                label = "NEAR LIMIT"
            else:
                label = "WITHIN BUDGET"
            result.append({"category": category, "spent": amount, "limit": limit,
                           "ratio": ratio, "status": label})
        return result

    def ranked_categories(self, month):
        return sorted(self.summary(month)["by_category"].items(), key=lambda pair: (-pair[1], pair[0]))

    def recommendations(self, month):
        messages = []
        for item in self.budget_status(month):
            if item["status"] == "OVER BUDGET":
                messages.append(f"{item['category']}: reduce spending by Rs {item['spent'] - item['limit']:.2f} to return to budget.")
            elif item["status"] == "NEAR LIMIT":
                messages.append(f"{item['category']}: already at {item['ratio']:.0%} of its monthly limit; review new spending.")
        return messages or ["All tracked categories are below 80% of their monthly limits."]


def ask_month():
    value = input("Month (YYYY-MM, Enter=current): ").strip()
    if not value:
        value = date.today().strftime("%Y-%m")
    return valid_month(value)


def ask_transaction(store, kind):
    tx_date = parse_date(input("Date (YYYY-MM-DD): "))
    categories = list(BUDGETS) if kind == "Expense" else ["Allowance", "Part-time", "Scholarship", "Other income"]
    print("Categories: " + ", ".join(categories))
    category = input("Category: ").strip().title()
    category_lookup = {item.casefold(): item for item in categories}
    if category.casefold() not in category_lookup:
        raise ValueError("Choose one of the listed categories.")
    category = category_lookup[category.casefold()]
    description = input("Description: ").strip()
    amount = parse_amount(input("Amount (Rs): "))
    cls = Expense if kind == "Expense" else Income
    store.add(cls(tx_date, category, description, amount))
    print(f"{kind} saved successfully.")


def show_transactions(store):
    records = store.load()
    if not records:
        print("No transactions recorded yet.")
        return
    print("Date       | Type    | Category       | Amount       | Description")
    print("-" * 82)
    for item in sorted(records, key=lambda t: (t.tx_date, t.kind, t.category)):
        print(item.display())


def show_summary(analyzer, month):
    data = analyzer.summary(month)
    print(f"\nMONTHLY SUMMARY - {month}")
    print(f"Transactions: {data['count']}")
    print(f"Income:       Rs {data['income']:.2f}")
    print(f"Expenses:     Rs {data['expenses']:.2f}")
    print(f"Net balance:  Rs {data['balance']:.2f}")
    print("\nExpense by category:")
    if not data["by_category"]:
        print("  No expenses for this month.")
    for category, amount in sorted(data["by_category"].items(), key=lambda p: (-p[1], p[0])):
        print(f"  {category:<14} Rs {amount:>8.2f}")


def show_budget(analyzer, month):
    print(f"\nBUDGET STATUS - {month}")
    print(f"{'Category':<16} {'Spent':>10} {'Limit':>10} {'Used':>8}  Status")
    print("-" * 72)
    for item in analyzer.budget_status(month):
        print(f"{item['category']:<16} {item['spent']:>10.2f} {item['limit']:>10.2f} {item['ratio']:>7.0%}  {item['status']}")
    print("\nRecommendations:")
    for message in analyzer.recommendations(month):
        print("- " + message)


def show_top(analyzer, month):
    ranked = analyzer.ranked_categories(month)
    print(f"\nTOP SPENDING CATEGORIES - {month}")
    if not ranked:
        print("No expenses for this month.")
    for position, (category, amount) in enumerate(ranked[:5], start=1):
        print(f"{position}. {category}: Rs {amount:.2f}")


def search_category(store, category):
    target = category.strip().casefold()
    matches = [t for t in store.load() if t.category.casefold() == target]
    print(f"\nMATCHES FOR {category.strip().title()}: {len(matches)}")
    for item in matches:
        print(item.display())
    if not matches:
        print("No matching records.")


def run():
    store = CSVStore()
    while True:
        print("\nPOCKETWISE - PERSONAL EXPENSE & BUDGET ANALYZER")
        print("1. Add expense  2. Add income  3. View transactions")
        print("4. Monthly summary  5. Budget status  6. Rank categories")
        print("7. Search category  8. Exit")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                ask_transaction(store, "Expense")
            elif choice == "2":
                ask_transaction(store, "Income")
            elif choice == "3":
                show_transactions(store)
            elif choice in {"4", "5", "6"}:
                month = ask_month()
                analyzer = BudgetAnalyzer(store.load())
                if choice == "4":
                    show_summary(analyzer, month)
                elif choice == "5":
                    show_budget(analyzer, month)
                else:
                    show_top(analyzer, month)
            elif choice == "7":
                search_category(store, input("Category to search: "))
            elif choice == "8":
                print("Your data is saved in transactions.csv. Goodbye!")
                break
            else:
                print("Invalid menu choice. Enter a number from 1 to 8.")
        except ValueError as exc:
            print("Input error:", exc)
        except OSError as exc:
            print("File error:", exc)


if __name__ == "__main__":
    run()
