# PocketWise - Personal Expense and Budget Analyzer

**Student:** Shashwat Singh  
**Enrollment:** S26CSEU0628  
**Course:** Computational Thinking and Programming (2026CSAE100)

PocketWise is a menu-driven Python program for recording income and expenses, saving records in a CSV file, summarizing a selected month, ranking spending categories, and warning when category spending reaches 80% of or exceeds its monthly budget.

## Run it

1. Install Python 3.10 or later.
2. Keep `main.py` and `transactions.csv` in the same folder.
3. Run `python main.py` (Windows may use `py main.py`).
4. Choose a menu option. The sample file contains November 2026 demonstration records. New records append to `transactions.csv`.

The program uses only the Python standard library. Amounts are in Indian rupees. The monthly limits are editable near the top of `main.py` in `BUDGETS`.

## Project files

- `main.py` - application, input validation, CSV storage, analysis and menus.
- `transactions.csv` - editable sample transactions.
- `test_project.py` - standard-library unit tests (`python -m unittest -v`).
- `sample_run.txt` - captured program output for the included sample records.
- `assets/` - report and presentation diagrams, chart and console evidence.
- `PocketWise_Report.docx` and `.pdf` - project documentation.
- `PocketWise_Presentation.pptx` - presentation slides.

## Data format

`date,type,category,description,amount`  
Dates use `YYYY-MM-DD`; type is `Income` or `Expense`; amounts must be positive.

## Design

`Transaction` encapsulates a positive amount. `Expense` and `Income` inherit from it. `CSVStore` manages persistence. `BudgetAnalyzer` computes summaries, category rankings, budget states and rule-based recommendations. Invalid dates, amounts, menu choices and CSV rows are handled with validation and exceptions.

## Sample data note

The included rows are illustrative test data for November 2026, not personal financial records. The report's calculations use this same file.
