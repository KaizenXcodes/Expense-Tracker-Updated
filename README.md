# Expense Tracker - Python Mobile App

A user-friendly mobile expense tracking application built with Flet (Google's Flutter for Python). Track daily expenses, organize by categories, and view monthly summaries with beautiful, responsive UI.

## Features

- **Daily Expense Input**: Add expenses with date, category, amount, and description
- **Category Management**: Pre-defined categories with ability to add custom ones
- **Monthly Summary**: Visual breakdown of expenses by category with pie charts
- **Expense History**: Browse and delete past expenses by month
- **Persistent Storage**: SQLite database for local data storage
- **Responsive UI**: Clean and intuitive mobile-first interface

## Project Structure

```
expense_tracker/
├── main.py                 # Application entry point
├── models/
│   └── database.py        # SQLite database operations
├── ui/
│   └── screens.py         # Kivy UI screens and components
├── utils/
│   └── helpers.py         # Utility functions
└── __init__.py
```

## Installation

1. **Navigate to the project directory**
   ```bash
   cd "c:\Users\shehzan\Desktop\EXPENSE TRACKER"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   
   **Windows Quick Start:** Double-click `run.bat`
   
   **Or from terminal:**
   ```bash
   python -m expense_tracker.main
   ```
   
   **Mac/Linux:**
   ```bash
   python3 -m expense_tracker.main
   ```

## Dependencies

- **Flet 0.23.1**: Cross-platform Python UI framework (Flutter for Python)
- **matplotlib 3.8.2**: For generating summary charts

## Usage

### Home Screen
- View monthly expense total
- Quick access to all features
- Monthly summary at a glance

### Add Expense
- Input date (defaults to today)
- Select category from dropdown
- Enter amount and optional description
- Save or clear the form

### History
- Browse expenses by month
- Navigate between months
- Delete individual expenses
- View category and date for each expense

### Summary
- Pie chart showing expense breakdown by category
- Percentage distribution
- Monthly total

### Categories
- View all available categories
- Add custom categories
- Manage expense classifications

## Database

Data is stored locally in SQLite at `~/.expense_tracker/expenses.db`

Default categories:
- Food & Dining
- Transportation
- Shopping
- Entertainment
- Utilities
- Health
- Education
- Other

## Future Enhancements

- Export to CSV/PDF
- Budget limits and alerts
- Recurring expenses
- Multi-month comparisons
- Data backup and restore
- Dark mode
- Multiple currencies

## Notes

- Built with Flet for cross-platform compatibility (Windows, macOS, Linux, iOS, Android)
- Window size set to 400x600 for optimal mobile preview
- All dates use YYYY-MM-DD format
- Amounts stored as floating-point decimals
- SQLite database for reliable local data storage
- No internet connection required

---

Built with Flet framework - run on any platform with Python!
