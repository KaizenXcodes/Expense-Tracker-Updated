from expense_tracker.models.database import ExpenseDatabase
from expense_tracker.utils.helpers import CURRENCIES
from datetime import datetime

DB = ExpenseDatabase()
marker = f"__test_currency_{datetime.now().strftime('%Y%m%d%H%M%S')}__"

print('Starting currency flow test...')

# Snapshot existing totals
before_all = DB.get_all_expenses_by_currency()
print('Totals before:', before_all)

# Add mixed-currency sample expenses (will use current app currency for new ones if not specified)
now = datetime.now()
start_date = now.strftime('%Y-%m-%d')

samples = [
    (start_date, 'Test - INR', 100.0, f'{marker} INR', 'INR'),
    (start_date, 'Test - SAR', 250.0, f'{marker} SAR', 'SAR'),
    (start_date, 'Test - USD', 50.5, f'{marker} USD', 'USD')
]

added_ids = []
for date, category, amount, desc, curr in samples:
    DB.add_expense(date, category, amount, desc, currency=curr)

# Report totals grouped by currency for current month
month = now.month
year = now.year
monthly = DB.get_total_expenses_by_currency(month, year)
all_totals = DB.get_all_expenses_by_currency()

print(f'Monthly totals by currency for {year}-{month:02d}:', monthly)
print('All totals by currency:', all_totals)

# Cleanup: remove added test rows
conn = None
import sqlite3
from pathlib import Path
conn = sqlite3.connect(str(DB.db_path))
c = conn.cursor()
c.execute("DELETE FROM expenses WHERE description LIKE ?", (f'{marker} %',))
deleted = conn.total_changes
conn.commit()
conn.close()

print('Deleted test rows count (approx):', deleted)
print('Currency flow test completed.')
