from expense_tracker.models.database import ExpenseDatabase
from expense_tracker.utils.pdf_generator import generate_expense_pdf
from expense_tracker.utils.helpers import CURRENCIES


def generate_sample():
    db = ExpenseDatabase()
    # Fetch this month's expenses as sample
    from datetime import datetime
    now = datetime.now()
    start = f"{now.year:04d}-{now.month:02d}-01"
    from calendar import monthrange
    last_day = monthrange(now.year, now.month)[1]
    end = f"{now.year:04d}-{now.month:02d}-{last_day:02d}"

    expenses = db.get_expenses_between(start, end)
    currency = db.get_currency()
    symbol = CURRENCIES.get(currency, {}).get('symbol', '')

    if not expenses:
        # create a few sample expenses
        curr = db.get_currency()
        db.add_expense(start, 'Food & Dining', 250.0, 'Lunch', currency=curr)
        db.add_expense(start, 'Transportation', 120.5, 'Uber', currency=curr)
        db.add_expense(end, 'Shopping', 999.99, 'New shoes', currency=curr)
        expenses = db.get_expenses_between(start, end)

    path = generate_expense_pdf(expenses, symbol, f"Sample Expense Report {start} to {end}")
    print('Generated PDF at:', path)


if __name__ == '__main__':
    generate_sample()
