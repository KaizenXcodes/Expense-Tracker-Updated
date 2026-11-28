import flet as ft
from expense_tracker.ui.screens import ExpenseTrackerUI
from expense_tracker.models.database import ExpenseDatabase
import os


def main(page: ft.Page):
    page.title = "Expense Tracker"
    page.window.width = 400
    page.window.height = 600
    page.padding = 0
    
    # Set window icon if it exists
    icon_path = os.path.join(os.path.dirname(__file__), 'icon.png')
    if os.path.exists(icon_path):
        try:
            page.window.icon = icon_path
        except Exception:
            pass  # Icon not supported on this platform
    
    # Initialize database
    db = ExpenseDatabase()
    
    # Create and add UI
    app = ExpenseTrackerUI(page, db)
    page.add(app.build())


if __name__ == '__main__':
    ft.run(main)
