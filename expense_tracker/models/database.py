import sqlite3
import os
from datetime import datetime
from pathlib import Path


class ExpenseDatabase:
    def __init__(self):
        # Create database in user's app data directory
        app_data = Path.home() / '.expense_tracker'
        app_data.mkdir(exist_ok=True)
        self.db_path = app_data / 'expenses.db'
        self.init_db()

    def init_db(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Create expenses table
        c.execute('''CREATE TABLE IF NOT EXISTS expenses
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     date TEXT NOT NULL,
                     category TEXT NOT NULL,
                     amount REAL NOT NULL,
                     description TEXT,
                     currency TEXT DEFAULT 'INR',
                     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Create categories table
        c.execute('''CREATE TABLE IF NOT EXISTS categories
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     name TEXT UNIQUE NOT NULL)''')
        
        # Create settings table
        c.execute('''CREATE TABLE IF NOT EXISTS settings
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     key TEXT UNIQUE NOT NULL,
                     value TEXT)''')
        
        conn.commit()
        
        # Add default categories if empty
        c.execute('SELECT COUNT(*) FROM categories')
        if c.fetchone()[0] == 0:
            default_categories = [
                'Food & Dining',
                'Transportation',
                'Shopping',
                'Entertainment',
                'Utilities',
                'Health',
                'Education',
                'Other'
            ]
            for cat in default_categories:
                c.execute('INSERT INTO categories (name) VALUES (?)', (cat,))
            conn.commit()
        
        # Set default currency if not set
        c.execute('SELECT COUNT(*) FROM settings WHERE key = ?', ('currency',))
        if c.fetchone()[0] == 0:
            c.execute('INSERT INTO settings (key, value) VALUES (?, ?)', ('currency', 'INR'))
            conn.commit()
        # Set default theme if not set
        c.execute('SELECT COUNT(*) FROM settings WHERE key = ?', ('theme',))
        if c.fetchone()[0] == 0:
            c.execute('INSERT INTO settings (key, value) VALUES (?, ?)', ('theme', 'light'))
            conn.commit()
        
        # Migrate existing expenses table to add currency column if missing
        try:
            c.execute('PRAGMA table_info(expenses)')
            columns = [row[1] for row in c.fetchall()]
            if 'currency' not in columns:
                c.execute('ALTER TABLE expenses ADD COLUMN currency TEXT DEFAULT "INR"')
                conn.commit()
        except Exception:
            pass
        
        conn.close()

    def add_expense(self, date, category, amount, description='', currency=None):
        """Add a new expense"""
        if currency is None:
            currency = self.get_currency()
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('INSERT INTO expenses (date, category, amount, description, currency) VALUES (?, ?, ?, ?, ?)',
                  (date, category, amount, description, currency))
        conn.commit()
        conn.close()

    def get_expenses(self, month=None, year=None):
        """Get expenses for a specific month and year"""
        if month is None or year is None:
            now = datetime.now()
            month = now.month
            year = now.year
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Format: YYYY-MM-DD
        date_prefix = f"{year:04d}-{month:02d}"
        c.execute('SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC',
                  (f"{date_prefix}%",))
        expenses = c.fetchall()
        conn.close()
        
        return expenses

    def get_daily_expenses(self, date):
        """Get expenses for a specific day"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM expenses WHERE date = ? ORDER BY id DESC', (date,))
        expenses = c.fetchall()
        conn.close()
        
        return expenses

    def get_expenses_between(self, start_date, end_date):
        """Get expenses between two dates (inclusive). Dates in YYYY-MM-DD"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM expenses WHERE date >= ? AND date <= ? ORDER BY date ASC', (start_date, end_date))
        expenses = c.fetchall()
        conn.close()
        return expenses

    def get_all_expenses(self):
        """Return all expenses ordered by date desc"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT * FROM expenses ORDER BY date DESC')
        rows = c.fetchall()
        conn.close()
        return rows

    def delete_category(self, name):
        """Delete a category and migrate existing expenses to 'Other'"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        # Ensure 'Other' exists
        c.execute('SELECT COUNT(*) FROM categories WHERE name = ?', ('Other',))
        if c.fetchone()[0] == 0:
            c.execute('INSERT INTO categories (name) VALUES (?)', ('Other',))
        # Update expenses that used this category
        c.execute('UPDATE expenses SET category = ? WHERE category = ?', ('Other', name))
        # Delete category
        c.execute('DELETE FROM categories WHERE name = ?', (name,))
        conn.commit()
        conn.close()

    def rename_category(self, old_name, new_name):
        """Rename a category and update expenses"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        try:
            c.execute('UPDATE categories SET name = ? WHERE name = ?', (new_name, old_name))
        except sqlite3.IntegrityError:
            conn.close()
            return False
        c.execute('UPDATE expenses SET category = ? WHERE category = ?', (new_name, old_name))
        conn.commit()
        conn.close()
        return True

    def get_categories(self):
        """Get all categories"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT name FROM categories ORDER BY name')
        categories = [row[0] for row in c.fetchall()]
        conn.close()
        
        return categories

    def add_category(self, name):
        """Add a new category"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        try:
            c.execute('INSERT INTO categories (name) VALUES (?)', (name,))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def delete_expense(self, expense_id):
        """Delete an expense"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('DELETE FROM expenses WHERE id = ?', (expense_id,))
        conn.commit()
        conn.close()

    def update_expense(self, expense_id, date, category, amount, description='', currency=None):
        """Update an existing expense"""
        if currency is None:
            currency = self.get_currency()
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''UPDATE expenses SET date = ?, category = ?, amount = ?, description = ?, currency = ?
                     WHERE id = ?''', (date, category, amount, description, currency, expense_id))
        conn.commit()
        conn.close()

    def get_monthly_summary(self, month=None, year=None):
        """Get summary of expenses by category for a month"""
        if month is None or year is None:
            now = datetime.now()
            month = now.month
            year = now.year
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        date_prefix = f"{year:04d}-{month:02d}"
        c.execute('''SELECT category, SUM(amount) as total 
                    FROM expenses 
                    WHERE date LIKE ?
                    GROUP BY category
                    ORDER BY total DESC''',
                  (f"{date_prefix}%",))
        summary = c.fetchall()
        conn.close()
        
        return summary

    def get_total_expenses(self, month=None, year=None):
        """Get total expenses for a month"""
        summary = self.get_monthly_summary(month, year)
        return sum(amount for _, amount in summary)

    def get_total_expenses_by_currency(self, month=None, year=None):
        """Get total expenses grouped by currency for a month"""
        if month is None or year is None:
            now = datetime.now()
            month = now.month
            year = now.year
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        date_prefix = f"{year:04d}-{month:02d}"
        c.execute('''SELECT currency, SUM(amount) as total 
                    FROM expenses 
                    WHERE date LIKE ?
                    GROUP BY currency
                    ORDER BY currency''',
                  (f"{date_prefix}%",))
        summary = c.fetchall()
        conn.close()
        
        return summary  # Returns list of tuples: (currency_code, total_amount)

    def set_currency(self, currency_code):
        """Set the currency preference"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('UPDATE settings SET value = ? WHERE key = ?', (currency_code, 'currency'))
        conn.commit()
        conn.close()

    def set_theme(self, theme_mode):
        """Set theme preference ('light' or 'dark')"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('UPDATE settings SET value = ? WHERE key = ?', (theme_mode, 'theme'))
        conn.commit()
        conn.close()

    def get_currency(self):
        """Get the saved currency preference"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT value FROM settings WHERE key = ?', ('currency',))
        result = c.fetchone()
        conn.close()
        return result[0] if result else 'INR'

    def get_theme(self):
        """Get saved theme preference ('light' or 'dark')"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('SELECT value FROM settings WHERE key = ?', ('theme',))
        result = c.fetchone()
        conn.close()
        return result[0] if result else 'light'

    def get_all_expenses_by_currency(self):
        """Get all expenses grouped by currency"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''SELECT currency, SUM(amount) as total 
                    FROM expenses 
                    GROUP BY currency
                    ORDER BY currency''')
        summary = c.fetchall()
        conn.close()
        
        return summary  # Returns list of tuples: (currency_code, total_amount)
