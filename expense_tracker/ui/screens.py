import flet as ft
from datetime import datetime, timedelta
import calendar
import os
from pathlib import Path
from functools import partial
from expense_tracker.models.database import ExpenseDatabase
from expense_tracker.utils.helpers import format_currency, get_current_date, get_month_year_string, CURRENCIES
from expense_tracker.utils.pdf_generator import generate_expense_pdf
from expense_tracker.utils.excel_generator import generate_expense_excel


class ExpenseTrackerUI:
    def __init__(self, page: ft.Page, db: ExpenseDatabase):
        self.page = page
        self.db = db
        self.current_month = datetime.now().month
        self.current_year = datetime.now().year
        self.currency = self.db.get_currency()
        # theme stored in DB: 'light' or 'dark'
        self.theme = self.db.get_theme()
        try:
            self.page.theme_mode = ft.ThemeMode.DARK if self.theme == 'dark' else ft.ThemeMode.LIGHT
        except Exception:
            # fallback to string mode if ThemeMode unavailable
            try:
                self.page.theme_mode = 'dark' if self.theme == 'dark' else 'light'
            except Exception:
                pass
        self.selected_date = get_current_date()
        self.main_content = ft.Container(expand=True)
        self.active_screen = 'home'
        self._cached_home = None
        self._cached_summary = None
        # initialize theme-aware colors
        self._update_style()
        self.update_screen("home")

    def _update_style(self):
        """Set color tokens based on current theme"""
        try:
            self.theme = self.db.get_theme()
        except Exception:
            self.theme = getattr(self, 'theme', 'light')

        if self.theme == 'dark':
            self.text_default = '#ffffff'
            self.text_muted = '#cfcfcf'
            self.card_bg = '#2b2b2b'
            self.surface_bg = '#1e1e1e'
            self.white_bg = '#1e1e1e'
            self.border_color = '#444444'
        else:
            self.text_default = '#000000'
            self.text_muted = '#666666'
            self.card_bg = '#f9f9f9'
            self.surface_bg = '#f5f5f5'
            self.white_bg = '#ffffff'
            self.border_color = '#dddddd'

    def _delete_dialog(self, expense_id):
        """Show delete confirmation dialog"""
        def do_delete():
            try:
                print(f"Deleting {expense_id}")
                self.db.delete_expense(expense_id)
                self.update_screen("my_expenses")
                self.refresh_background_screens()
                self.page.snack_bar = ft.SnackBar(ft.Text('✓ Deleted'))
                self.page.snack_bar.open = True
                self.page.update()
            except Exception as ex:
                print(f"Delete error: {ex}")
                self.page.snack_bar = ft.SnackBar(ft.Text(f'❌ {str(ex)[:40]}'))
                self.page.snack_bar.open = True
                self.page.update()

        def cancel():
            dlg.open = False
            self.page.dialog = None
            self.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Container(ft.Icon(ft.Icons.DELETE_OUTLINE, color="#ffffff"), bgcolor="#d32f2f", border_radius=20, padding=8),
                ft.Text("Delete Expense", size=18, weight="bold"),
            ], spacing=10),
            bgcolor=self.white_bg,
            content=ft.Container(ft.Text("Are you sure you want to delete this expense?"), padding=10),
            actions=[
                ft.TextButton("Keep expense", on_click=cancel),
                ft.ElevatedButton("Delete", icon=ft.Icons.DELETE, bgcolor="#d32f2f", color="#ffffff", on_click=do_delete),
            ],
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _edit_dialog(self, expense_id, date_val, category_val, amount_val, desc_val, currency_val):
        """Show edit expense dialog"""
        try:
            categories = self.db.get_categories()
            
            # Parse date
            try:
                yy, mm, dd = date_val.split('-')
            except:
                yy, mm, dd = '', '', ''

            day_input = ft.TextField(label='DD', value=(dd or '').zfill(2), width=80, max_length=2)
            month_input = ft.TextField(label='MM', value=(mm or '').zfill(2), width=80, max_length=2)
            year_input = ft.TextField(label='YYYY', value=(yy or ''), width=120, max_length=4)
            
            day_input.on_change = lambda e: month_input.focus() if len(day_input.value or '') >= 2 else None
            month_input.on_change = lambda e: year_input.focus() if len(month_input.value or '') >= 2 else None
            
            category_dropdown = ft.Dropdown(label='Category', options=[ft.dropdown.Option(c) for c in categories], value=category_val, width=300)
            new_cat_input = ft.TextField(label='New Category (optional)', width=200)
            amount_input = ft.TextField(label='Amount', value=str(amount_val), width=200)
            description_input = ft.TextField(label='Description', value=desc_val or '', multiline=True, min_lines=2, width=400)
            
            status_msg = ft.Text('', size=12, color='red')
            cat_status = ft.Text('', size=12, color='orange')
            
            def add_category():
                name = new_cat_input.value.strip()
                if not name:
                    cat_status.value = '❌ Enter name'
                    self.page.update()
                    return
                if self.db.add_category(name):
                    category_dropdown.options.append(ft.dropdown.Option(name))
                    category_dropdown.value = name
                    new_cat_input.value = ''
                    cat_status.value = f'✓ Added'
                else:
                    cat_status.value = '❌ Exists'
                self.page.update()
            
            add_btn = ft.IconButton(ft.Icons.ADD, on_click=lambda e: add_category(), icon_color='#1976d2')
            
            def do_save():
                try:
                    d = (day_input.value or '').zfill(2)
                    m = (month_input.value or '').zfill(2)
                    y = (year_input.value or '')
                    if len(y) == 2:
                        y = '20' + y
                    new_date = f"{y}-{m}-{d}"
                    
                    new_cat = category_dropdown.value
                    new_amt = float(amount_input.value) if amount_input.value else 0
                    new_desc = description_input.value.strip()
                    
                    if not new_date or len(new_date.split('-')[0]) != 4:
                        status_msg.value = '❌ Bad date'
                        self.page.update()
                        return
                    if not new_cat:
                        status_msg.value = '❌ Pick cat'
                        self.page.update()
                        return
                    if new_amt <= 0:
                        status_msg.value = '❌ Amt > 0'
                        self.page.update()
                        return
                    
                    self.db.update_expense(expense_id, new_date, new_cat, new_amt, new_desc, currency=currency_val)
                    dlg.open = False
                    self.page.dialog = None
                    self.update_screen("my_expenses")
                    self.refresh_background_screens()
                    self.page.snack_bar = ft.SnackBar(ft.Text('✓ Saved'))
                    self.page.snack_bar.open = True
                    self.page.update()
                except Exception as ex:
                    print(f"Save error: {ex}")
                    status_msg.value = f'❌ {str(ex)[:30]}'
                    self.page.update()
            
            def cancel():
                dlg.open = False
                self.page.dialog = None
                self.page.update()
            
            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Row([
                    ft.Container(ft.Icon(ft.Icons.EDIT_NOTE, color="#ffffff"), bgcolor="#1976d2", border_radius=20, padding=8),
                    ft.Text("Edit Expense", size=18, weight="bold"),
                ], spacing=10),
                bgcolor=self.white_bg,
                content_padding=18,
                actions_padding=12,
                content=ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text("Date", weight="bold", size=12),
                            ft.Row(controls=[day_input, ft.Text("-", size=18), month_input, ft.Text("-", size=18), year_input], spacing=6),
                            ft.Divider(height=1),
                            ft.Text("Category", weight="bold", size=12),
                            ft.Row(controls=[category_dropdown, new_cat_input, ft.IconButton(ft.Icons.ADD, on_click=add_category, icon_color="#1976d2")], spacing=6, wrap=True),
                            cat_status,
                            ft.Divider(height=1),
                            ft.Text("Amount", weight="bold", size=12),
                            amount_input,
                            ft.Text("Description", weight="bold", size=12),
                            description_input,
                            status_msg,
                        ],
                        spacing=8,
                        scroll="auto",
                    ),
                    width=460,
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=cancel),
                    ft.ElevatedButton("Save", icon=ft.Icons.SAVE, bgcolor="#1976d2", color="#ffffff", on_click=do_save),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            
            self.page.dialog = dlg
            dlg.open = True
            self.page.update()
        except Exception as ex:
            import traceback
            print(f"Error: {traceback.format_exc()}")
            self.page.snack_bar = ft.SnackBar(ft.Text(f'❌ {str(ex)[:40]}'))
            self.page.snack_bar.open = True
            self.page.update()

    def update_screen(self, screen_name):
        """Switch to a different screen"""
        # track active screen so refreshes can avoid redirecting
        self.active_screen = screen_name
        self.currency = self.db.get_currency()  # Refresh currency
        if screen_name == "home":
            self.main_content.content = self.build_home_screen()
        elif screen_name == "add_expense":
            self.main_content.content = self.build_add_expense_screen()
        elif screen_name == "history":
            self.main_content.content = self.build_history_screen()
        elif screen_name == "summary":
            self.main_content.content = self.build_summary_screen()
        elif screen_name == "categories":
            self.main_content.content = self.build_categories_screen()
        elif screen_name == "my_expenses":
            self.main_content.content = self.build_my_expenses_screen()
        elif screen_name == "settings":
            self.main_content.content = self.build_settings_screen()
        self.page.update()

    def refresh_background_screens(self):
        """Rebuild non-visible screens so their data is up-to-date without changing current view."""
        try:
            # Rebuild and cache home/summary content (does not change displayed screen)
            self._cached_home = self.build_home_screen()
        except Exception:
            self._cached_home = None
        try:
            self._cached_summary = self.build_summary_screen()
        except Exception:
            self._cached_summary = None

    def build_home_screen(self):
        """Build the home screen"""
        now = datetime.now()
        month_year = get_month_year_string(now.month, now.year)
        
        def go_to(screen):
            self.update_screen(screen)
        
        # Get totals grouped by currency for this month
        currency_totals = self.db.get_total_expenses_by_currency(now.month, now.year)
        
        # Build currency summary display
        currency_summary_controls = []
        if currency_totals:
            for currency_code, total in currency_totals:
                symbol = CURRENCIES.get(currency_code, {}).get('symbol', '₹')
                currency_summary_controls.append(
                    ft.Text(f"{symbol}{total:.2f}", size=16, weight="bold")
                )
                currency_summary_controls.append(ft.Text(f"({currency_code})", size=11, color=self.text_muted))
        else:
            currency_summary_controls.append(ft.Text("₹0.00", size=16, weight="bold"))
        
        content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("Expense Tracker", size=28, weight="bold", expand=True),
                        ft.IconButton(ft.Icons.SETTINGS, on_click=lambda e: go_to("settings"))
                    ]
                ),
                ft.Text(f"Date: {now.strftime('%d-%m-%Y')}", size=14),
                ft.Text(f"Currency: {self.currency}", size=12, color=self.text_muted),
                ft.Text("Note: Existing expenses retain their original currency; new expenses use the selected currency.", size=11, color=self.text_muted),
                ft.Divider(),
                ft.Text("Monthly Summary", weight="bold", size=14),
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(month_year, size=12),
                            ft.Row(controls=currency_summary_controls, spacing=15)
                        ],
                        spacing=10
                    ),
                    padding=10,
                    bgcolor=self.surface_bg,
                    border_radius=8
                ),
                ft.Row(
                    controls=[
                        ft.ElevatedButton("Add Expense", on_click=lambda e: go_to("add_expense"), expand=True),
                        ft.ElevatedButton("History", on_click=lambda e: go_to("history"), expand=True)
                    ],
                    spacing=10
                ),
                ft.Row(
                    controls=[
                        ft.ElevatedButton("Summary", on_click=lambda e: go_to("summary"), expand=True),
                        ft.ElevatedButton("Categories", on_click=lambda e: go_to("categories"), expand=True),
                        ft.ElevatedButton("My Expenses", on_click=lambda e: go_to("my_expenses"), expand=True)
                    ],
                    spacing=10
                )
            ],
            spacing=15,
            scroll="auto"
        )
        
        return ft.Container(content=content, padding=15)

    def build_my_expenses_screen(self):
        """List all saved expenses with edit/delete capability"""
        expenses_list = ft.Column(spacing=6)

        # Search, filter, sort controls
        search_input = ft.TextField(label='Search by name', width=300)
        categories = ['All'] + self.db.get_categories()
        category_filter = ft.Dropdown(label='Category', options=[ft.dropdown.Option(c) for c in categories], value='All', width=150)
        sort_options = [ft.dropdown.Option('date_desc', 'Date ↓'), ft.dropdown.Option('date_asc', 'Date ↑'), ft.dropdown.Option('amount_desc', 'Amount ↓'), ft.dropdown.Option('amount_asc', 'Amount ↑')]
        sort_dropdown = ft.Dropdown(label='Sort', options=sort_options, value='date_desc', width=140)

        def load_all(search_only=False):
            expenses_list.controls.clear()
            rows = self.db.get_all_expenses()

            q = (search_input.value or '').strip().lower()
            cat = category_filter.value
            sort = sort_dropdown.value

            # filter
            if q:
                rows = [r for r in rows if q in (r[4] or '').lower() or q in r[1]]
            if not search_only and cat and cat != 'All':
                rows = [r for r in rows if r[2] == cat]

            # sort
            if not search_only:
                if sort == 'date_asc':
                    rows.sort(key=lambda r: r[1])
                elif sort == 'date_desc':
                    rows.sort(key=lambda r: r[1], reverse=True)
                elif sort == 'amount_asc':
                    rows.sort(key=lambda r: float(r[3]))
                elif sort == 'amount_desc':
                    rows.sort(key=lambda r: float(r[3]), reverse=True)

            # group by month
            grouped = {}
            for r in rows:
                # Row schema: id, date, category, amount, description, currency, created_at
                _, date, _, _, _, _, _ = r
                key = date[:7] if date and len(date) >= 7 else 'Unknown'
                grouped.setdefault(key, []).append(r)

            if not rows:
                expenses_list.controls.append(ft.Text('No expenses match'))
            else:
                for month_key in sorted(grouped.keys(), reverse=True):
                    yy, mm = month_key.split('-') if '-' in month_key else (month_key, '')
                    try:
                        header = get_month_year_string(int(mm), int(yy)) if mm else month_key
                    except Exception:
                        header = month_key
                    expenses_list.controls.append(ft.Text(header, weight='bold', size=14))
                    
                    # Add header row for this month
                    expenses_list.controls.append(ft.Row(
                        controls=[
                            ft.Text('No.', weight='bold', size=12, width=50),
                            ft.Text('Description', weight='bold', size=12, expand=True),
                            ft.Text('Amount', weight='bold', size=12, width=110),
                            ft.Text('Date', weight='bold', size=12, width=100),
                            ft.Text('Category', weight='bold', size=12, width=130),
                            ft.Text('', width=100)  # for action buttons
                        ],
                        spacing=10
                    ))
                    
                    month_expenses = grouped[month_key]
                    for idx, exp in enumerate(month_expenses, 1):
                        # Row schema: id, date, category, amount, description, created_at, currency
                        exp_id, date, category, amount, description, created_at, currency = exp

                        # format date
                        try:
                            disp_date = datetime.strptime(date, '%Y-%m-%d').strftime('%d-%m-%Y')
                        except Exception:
                            disp_date = date

                        item = ft.Row(
                            controls=[
                                ft.Text(str(idx), size=13, weight='bold', width=40),
                                ft.Text(description or 'No desc', size=12, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(format_currency(amount, currency), size=12, weight='bold', width=100),
                                ft.Text(disp_date, size=12, width=90),
                                ft.Text(category, size=12, width=120, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Row(
                                    controls=[
                                        ft.IconButton(
                                            ft.Icons.EDIT, 
                                            on_click=lambda e, eid=exp_id, edate=date, ecat=category, eamt=amount, edesc=description, ecurr=currency: self._open_expense_edit(eid, edate, ecat, eamt, edesc, ecurr),
                                            icon_color="orange", 
                                            icon_size=20
                                        ),
                                        ft.IconButton(
                                            ft.Icons.DELETE, 
                                            on_click=lambda e, eid=exp_id: self._confirm_delete_expense(eid),
                                            icon_color="red", 
                                            icon_size=20
                                        )
                                    ],
                                    spacing=2,
                                    width=80
                                )
                            ],
                            spacing=10
                        )

                        item_container = ft.Container(
                            content=item,
                            padding=8,
                            border_radius=6,
                            bgcolor=self.card_bg,
                            border=ft.border.all(1, self.border_color)
                        )
                        expenses_list.controls.append(item_container)
            self.page.update()

        # top controls - search separate from filter/sort
        search_btn = ft.ElevatedButton('Search', on_click=lambda e: load_all(search_only=True), width=100)
        apply_btn = ft.ElevatedButton('Apply', on_click=lambda e: load_all(search_only=False), width=100)

        def refresh_all(e):
            try:
                search_input.value = ''
                category_filter.value = 'All'
                sort_dropdown.value = 'date_desc'
            except Exception:
                pass
            load_all()
            self.page.update()

        refresh_btn = ft.ElevatedButton('Refresh', on_click=refresh_all, width=100)

        controls_row = ft.Row(controls=[search_input, search_btn, refresh_btn, ft.VerticalDivider(), category_filter, sort_dropdown, apply_btn], spacing=10)
        load_all()

        content = ft.Column(controls=[
            ft.Row(controls=[ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen('home')), ft.Text('My Expenses', size=20, weight='bold')]),
            ft.Divider(),
            controls_row,
            ft.Divider(),
            expenses_list
        ], spacing=10, scroll='auto')

        return ft.Container(content=content, padding=10, expand=True)

    def build_add_expense_screen(self):
        """Build the add expense screen with improved layout"""
        # Date inputs split into DD - MM - YYYY with auto-advance
        today = datetime.now()
        day_input = ft.TextField(label='DD', value=str(today.day).zfill(2), width=80, max_length=2)
        month_input = ft.TextField(label='MM', value=str(today.month).zfill(2), width=80, max_length=2)
        year_input = ft.TextField(label='YYYY', value=str(today.year), width=120, max_length=4)

        def adv_day(e):
            if len(day_input.value or '') >= 2:
                month_input.focus()

        def adv_month(e):
            if len(month_input.value or '') >= 2:
                year_input.focus()

        day_input.on_change = adv_day
        month_input.on_change = adv_month

        def combined_date():
            d = (day_input.value or '').zfill(2)
            m = (month_input.value or '').zfill(2)
            y = (year_input.value or '')
            if len(y) == 2:
                y = '20' + y
            return f"{d}-{m}-{y}"

        categories = self.db.get_categories()
        category_dropdown = ft.Dropdown(
            label="Select Category",
            options=[ft.dropdown.Option(cat) for cat in categories],
            value=categories[0] if categories else "Other",
            width=400
        )

        # Get current currency symbol
        currency_symbol = CURRENCIES.get(self.currency, {}).get('symbol', '₹')
        currency_label = ft.Text(f"Enter Amount ({self.currency} {currency_symbol})", weight="bold", size=12)
        
        # Allow free typing for amount, validate on save
        amount_input = ft.TextField(label="Enter Amount", width=400)
        # Description with max 50 words
        description_input = ft.TextField(label="Type Description", multiline=True, min_lines=3, width=400)

        def on_description_change(e):
            # limit to 50 words
            words = (description_input.value or '').split()
            if len(words) > 50:
                description_input.value = ' '.join(words[:50])
                desc_status.value = '✎ Description trimmed to 50 words'
                self.page.update()

        description_input.on_change = on_description_change
        desc_status = ft.Text('', size=11, color='#666')
        
        status_message = ft.Text("", color="red", size=12)
        
        def save_expense(e):
            try:
                # build date from parts and convert to YYYY-MM-DD for storage
                dd = (day_input.value or '').zfill(2)
                mm = (month_input.value or '').zfill(2)
                yyyy = (year_input.value or '')
                if len(yyyy) == 2:
                    yyyy = '20' + yyyy
                if not (dd.isdigit() and mm.isdigit() and yyyy.isdigit() and len(yyyy) == 4):
                    status_message.value = "❌ Please enter a valid date (DD-MM-YYYY)"
                    status_message.color = "red"
                    self.page.update()
                    return
                date = f"{yyyy}-{mm}-{dd}"
                category = category_dropdown.value
                amount = float(amount_input.value) if amount_input.value else 0
                description = (description_input.value or '').strip()

                if amount <= 0:
                    status_message.value = "❌ Amount must be greater than 0"
                    status_message.color = "red"
                    self.page.update()
                    return

                # Save using current selected app currency
                self.db.add_expense(date, category, amount, description, currency=self.currency)
                status_message.value = "✓ Expense added successfully!"
                status_message.color = "green"
                # reset inputs to today
                now = datetime.now()
                day_input.value = str(now.day).zfill(2)
                month_input.value = str(now.month).zfill(2)
                year_input.value = str(now.year)
                amount_input.value = ""
                description_input.value = ""
                category_dropdown.value = categories[0] if categories else "Other"
                desc_status.value = ''
                # refresh cached screens in background so totals update
                self.refresh_background_screens()
                # small confirmation toast
                self.page.snack_bar = ft.SnackBar(ft.Text('Expense saved'))
                self.page.snack_bar.open = True
                self.page.update()
            except ValueError:
                status_message.value = "❌ Please enter valid numeric amount"
                status_message.color = "red"
                self.page.update()
        
        content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen("home")),
                        ft.Text("Add Expense", size=20, weight="bold")
                    ]
                ),
                ft.Divider(),
                ft.Text("Enter Date", weight="bold", size=12),
                ft.Row(controls=[day_input, ft.Text('-', size=18), month_input, ft.Text('-', size=18), year_input], spacing=6),
                ft.Text("Select Category", weight="bold", size=12),
                category_dropdown,
                currency_label,
                amount_input,
                ft.Text("Type Description", weight="bold", size=12),
                description_input,
                desc_status,
                ft.Row(
                    controls=[
                        ft.ElevatedButton("Save Expense", on_click=save_expense, expand=True),
                    ],
                    spacing=10
                ),
                status_message
            ],
            spacing=12,
            scroll="auto"
        )
        
        return ft.Container(content=content, padding=15)

    def build_history_screen(self):
        """Modern History screen with custom date, month, and year selection."""
        now = datetime.now()
        selected = {'date': self.selected_date}

        month_dropdown = ft.Dropdown(
            label="Month",
            options=[ft.dropdown.Option(str(i), get_month_year_string(i, now.year).split()[0]) for i in range(1, 13)],
            value=str(int(selected['date'][5:7])),
            width=140,
        )
        year_dropdown = ft.Dropdown(
            label="Year",
            options=[ft.dropdown.Option(str(y)) for y in range(now.year - 10, now.year + 11)],
            value=selected['date'][:4],
            width=110,
        )
        day_dropdown = ft.Dropdown(label="Day", width=90)
        month_year_label = ft.Text(weight="bold", size=14)
        selected_date_label = ft.Text(size=13, weight="bold")
        calendar_column = ft.Column(spacing=4)
        expenses_list = ft.Column(spacing=6)

        def update_day_options():
            try:
                y = int(year_dropdown.value)
                m = int(month_dropdown.value)
                max_day = calendar.monthrange(y, m)[1]
                day_dropdown.options = [ft.dropdown.Option(str(d), str(d).zfill(2)) for d in range(1, max_day + 1)]
                current_day = int(selected['date'][8:10]) if selected['date'][:7] == f"{y:04d}-{m:02d}" else 1
                day_dropdown.value = str(min(current_day, max_day))
            except Exception:
                day_dropdown.options = []

        def refresh_calendar_and_expenses():
            try:
                y = int(year_dropdown.value)
                m = int(month_dropdown.value)
                d = int(day_dropdown.value)
                selected['date'] = f"{y:04d}-{m:02d}-{d:02d}"
                self.selected_date = selected['date']
            except Exception:
                return

            month_year_label.value = get_month_year_string(m, y)
            selected_date_label.value = f"Selected Date: {selected['date']}"

            calendar_column.controls.clear()
            names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            calendar_column.controls.append(ft.Row([ft.Container(ft.Text(n, size=10, weight="bold", text_align=ft.TextAlign.CENTER), width=48) for n in names], spacing=5))
            for week in calendar.monthcalendar(y, m):
                row = []
                for day_number in week:
                    if day_number == 0:
                        row.append(ft.Container(width=48, height=48))
                        continue
                    date_value = f"{y:04d}-{m:02d}-{day_number:02d}"
                    is_selected = date_value == selected['date']
                    row.append(ft.Container(
                        content=ft.Text(str(day_number), size=12, weight="bold" if is_selected else None, text_align=ft.TextAlign.CENTER),
                        width=48,
                        height=48,
                        alignment=ft.Alignment.CENTER,
                        bgcolor="#1976d2" if is_selected else self.surface_bg,
                        border_radius=6,
                        border=ft.border.all(2 if is_selected else 1, "#1976d2" if is_selected else self.border_color),
                        on_click=lambda e, dv=date_value: select_date(dv),
                    ))
                calendar_column.controls.append(ft.Row(row, spacing=5))

            expenses_list.controls.clear()
            expenses = self.db.get_daily_expenses(selected['date'])
            if not expenses:
                expenses_list.controls.append(ft.Text("No expenses on this date", color=self.text_muted))
            else:
                totals = {}
                for exp in expenses:
                    currency = exp[6] if len(exp) > 6 else self.currency
                    totals[currency] = totals.get(currency, 0) + float(exp[3])
                expenses_list.controls.append(ft.Text("Daily Total: " + " / ".join(format_currency(value, curr) for curr, value in totals.items()), weight="bold"))
                for exp in expenses:
                    exp_id, date_value, category, amount, description, created_at, currency = exp
                    expenses_list.controls.append(ft.Container(
                        content=ft.Row([
                            ft.Column([
                                ft.Text(description or "No description", weight="bold", size=12),
                                ft.Text(category, size=10, color=self.text_muted),
                            ], expand=True),
                            ft.Text(format_currency(amount, currency), weight="bold", size=14),
                            ft.IconButton(ft.Icons.EDIT, icon_color="orange", on_click=lambda e, eid=exp_id, dv=date_value, cv=category, av=amount, desc=description, cur=currency: self._open_expense_edit(eid, dv, cv, av, desc, cur)),
                            ft.IconButton(ft.Icons.DELETE, icon_color="red", on_click=lambda e, eid=exp_id: self._confirm_delete_expense(eid)),
                        ]),
                        padding=10,
                        border_radius=8,
                        bgcolor=self.card_bg,
                        border=ft.border.all(1, self.border_color),
                    ))
            self.page.update()

        def select_date(date_value):
            selected['date'] = date_value
            month_dropdown.value = date_value[5:7]
            year_dropdown.value = date_value[:4]
            update_day_options()
            day_dropdown.value = date_value[8:10]
            refresh_calendar_and_expenses()

        def month_or_year_changed(e):
            update_day_options()
            month_year_label.value = get_month_year_string(int(month_dropdown.value), int(year_dropdown.value))
            selected_date_label.value = "Choose a day, then click Select date"
            self.page.update()

        def day_changed(e):
            try:
                y = int(year_dropdown.value)
                m = int(month_dropdown.value)
                d = int(day_dropdown.value)
                selected_date_label.value = f"Preferred Date: {y:04d}-{m:02d}-{d:02d}"
            except Exception:
                selected_date_label.value = "Choose a complete date"
            self.page.update()

        def select_preferred_date(e):
            try:
                y = int(year_dropdown.value)
                m = int(month_dropdown.value)
                d = int(day_dropdown.value)
                date_value = f"{y:04d}-{m:02d}-{d:02d}"
                datetime(y, m, d)
            except Exception:
                selected_date_label.value = "Please choose a valid date"
                self.page.update()
                return
            select_date(date_value)

        month_dropdown.on_change = month_or_year_changed
        year_dropdown.on_change = month_or_year_changed
        day_dropdown.on_change = day_changed

        update_day_options()

        def previous_month(e):
            y = int(year_dropdown.value)
            m = int(month_dropdown.value)
            if m == 1:
                y, m = y - 1, 12
            else:
                m -= 1
            year_dropdown.value = str(y)
            month_dropdown.value = str(m)
            update_day_options()
            refresh_calendar_and_expenses()

        def next_month(e):
            y = int(year_dropdown.value)
            m = int(month_dropdown.value)
            if m == 12:
                y, m = y + 1, 1
            else:
                m += 1
            year_dropdown.value = str(y)
            month_dropdown.value = str(m)
            update_day_options()
            refresh_calendar_and_expenses()

        refresh_calendar_and_expenses()

        return ft.Container(
            content=ft.Column([
                ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen("home")), ft.Text("Expense History", size=20, weight="bold")]),
                ft.Divider(),
                ft.Row([ft.IconButton(ft.Icons.ARROW_LEFT, on_click=previous_month), month_year_label, ft.IconButton(ft.Icons.ARROW_RIGHT, on_click=next_month)], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([month_dropdown, year_dropdown, day_dropdown, ft.ElevatedButton("Select date", icon=ft.Icons.CALENDAR_MONTH, on_click=select_preferred_date)], spacing=8, wrap=True),
                ft.Text("Click a calendar date or use the Month, Year and Day selectors:", size=12, color=self.text_muted),
                calendar_column,
                ft.Divider(),
                selected_date_label,
                ft.Text("Expenses on this date:", weight="bold", size=12),
                expenses_list,
            ], spacing=10, scroll="auto"),
            padding=15,
        )

    def build_summary_screen(self):
        """Build the summary screen with detailed analytics"""
        summary_list = ft.Column(spacing=10)
        status_message = ft.Text('', size=12)
        show_button = ft.ElevatedButton('Show in folder', visible=False)
        exported_path = { 'path': None }

        def open_folder(path):
            try:
                if not path:
                    return
                p = Path(path)
                folder = p.parent if p.is_file() else p
                if os.name == 'nt':
                    os.startfile(str(folder))
                elif os.name == 'posix':
                    # mac/linux
                    try:
                        os.system(f'xdg-open "{folder}"')
                    except Exception:
                        os.system(f'open "{folder}"')
                else:
                    pass
            except Exception:
                pass

        show_button.on_click = lambda e: open_folder(exported_path.get('path'))
        
        def load_summary():
            summary_list.controls.clear()
            
            # Calculate total expenses across all months grouped by currency
            import sqlite3
            conn = sqlite3.connect(str(self.db.db_path))
            c = conn.cursor()
            
            # Get all expenses grouped by currency
            c.execute('SELECT currency, SUM(amount) as total FROM expenses GROUP BY currency ORDER BY currency')
            currency_totals = c.fetchall()
            
            # Get current month total grouped by currency
            now = datetime.now()
            c.execute('''SELECT currency, SUM(amount) as total 
                        FROM expenses 
                        WHERE strftime('%Y-%m', date) = ?
                        GROUP BY currency
                        ORDER BY currency''',
                     (f"{now.year:04d}-{now.month:02d}",))
            monthly_currency_totals = c.fetchall()
            
            # Get monthly breakdown
            c.execute('''SELECT strftime('%Y-%m', date) as month, currency, SUM(amount) as total 
                        FROM expenses 
                        GROUP BY month, currency
                        ORDER BY month DESC, currency''')
            monthly_data = c.fetchall()
            
            # Get category breakdown (for pie chart)
            c.execute('''SELECT category, currency, SUM(amount) as total 
                        FROM expenses 
                        GROUP BY category, currency
                        ORDER BY currency, total DESC''')
            category_data = c.fetchall()
            conn.close()
            
            # Total expenses by currency
            summary_list.controls.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text("Total Expenses (All Time)", weight="bold", size=14),
                            ft.Row(controls=[
                                    ft.Column(
                                        controls=[
                                            ft.Text(f"{CURRENCIES.get(curr, {}).get('symbol', '₹')}{total:.2f}", size=16, weight="bold"),
                                            ft.Text(f"({curr})", size=10, color=self.text_muted)
                                        ],
                                        spacing=2
                                    )
                                    for curr, total in currency_totals
                                ],
                                spacing=20)
                        ],
                        spacing=10
                    ),
                    padding=15,
                    bgcolor=self.surface_bg,
                    border_radius=8
                )
            )
            
            # Monthly breakdown by currency
            summary_list.controls.append(ft.Text("Monthly Breakdown", weight="bold", size=14))
            if monthly_data:
                # Group by month first
                months_dict = {}
                for month_str, curr, amount in monthly_data:
                    if month_str not in months_dict:
                        months_dict[month_str] = []
                    months_dict[month_str].append((curr, amount))
                
                for month_str in sorted(months_dict.keys(), reverse=True):
                    month_date = datetime.strptime(month_str, '%Y-%m')
                    month_label = get_month_year_string(month_date.month, month_date.year)
                    
                    # Build currency totals for this month
                    currency_texts = [
                        ft.Text(f"{CURRENCIES.get(curr, {}).get('symbol', '₹')}{amount:.2f}", weight="bold", size=12)
                        for curr, amount in months_dict[month_str]
                    ]
                    
                    item = ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(month_label, weight="bold"),
                                ft.Row(controls=currency_texts, spacing=15)
                            ],
                            spacing=5
                        ),
                        padding=10,
                        bgcolor=self.surface_bg,
                        border_radius=5
                    )
                    summary_list.controls.append(item)
            
            # Category breakdown with currency info
            summary_list.controls.append(ft.Divider())
            summary_list.controls.append(ft.Text("Category Breakdown", weight="bold", size=14))
            
            if category_data:
                # Group by currency first
                currency_categories = {}
                for category, curr, amount in category_data:
                    if curr not in currency_categories:
                        currency_categories[curr] = []
                    currency_categories[curr].append((category, amount))
                
                # Get total for each currency for percentage calculation
                total_by_currency = {}
                for curr in currency_categories:
                    total_by_currency[curr] = sum(amount for _, amount in currency_categories[curr])
                
                # Display for each currency
                for curr in sorted(currency_categories.keys()):
                    summary_list.controls.append(
                        ft.Text(f"Distribution - {curr} ({CURRENCIES.get(curr, {}).get('symbol', '₹')})", 
                               weight="bold", size=12, color=self.text_muted)
                    )
                    
                    total_curr = total_by_currency[curr]
                    for category, amount in currency_categories[curr]:
                        percentage = (amount / total_curr * 100) if total_curr > 0 else 0
                        
                        item = ft.Container(
                            content=ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            ft.Text(category, weight="bold", expand=True),
                                            ft.Text(f"{CURRENCIES.get(curr, {}).get('symbol', '₹')}{amount:.2f}")
                                        ]
                                    ),
                                    ft.ProgressBar(
                                        value=percentage/100,
                                        color="#2196F3",
                                        height=8
                                    ),
                                    ft.Text(f"{percentage:.1f}% of {curr}", size=10, color=self.text_muted)
                                ],
                                spacing=5
                            ),
                            padding=10,
                            border_radius=8,
                            bgcolor=self.card_bg
                        )
                        summary_list.controls.append(item)
            else:
                summary_list.controls.append(ft.Text("No expenses recorded yet", color=self.text_muted))
            
            self.page.update()
        
        load_summary()
        # Export controls
        range_options = [
            ft.dropdown.Option('this_month', 'This Month'),
            ft.dropdown.Option('last_3', 'Last 3 Months'),
            ft.dropdown.Option('last_6', 'Last 6 Months'),
            ft.dropdown.Option('last_12', 'Last 12 Months'),
            ft.dropdown.Option('specific', 'Specific Month')
        ]

        range_dropdown = ft.Dropdown(label='Select Range', options=range_options, value='this_month', width=300)

        month_names = [
            ('01', 'January'), ('02', 'February'), ('03', 'March'), ('04', 'April'), ('05', 'May'), ('06', 'June'),
            ('07', 'July'), ('08', 'August'), ('09', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
        ]
        month_dropdown = ft.Dropdown(label='Month', options=[ft.dropdown.Option(m[0], m[1]) for m in month_names], value=str(datetime.now().month).zfill(2), width=180)
        current_year = datetime.now().year
        years = [str(y) for y in range(current_year-5, current_year+1)]
        year_dropdown = ft.Dropdown(label='Year', options=[ft.dropdown.Option(y) for y in years], value=str(current_year), width=120)

        def compute_range(selection):
            now = datetime.now()
            if selection == 'this_month':
                start = datetime(now.year, now.month, 1)
                last_day = calendar.monthrange(now.year, now.month)[1]
                end = datetime(now.year, now.month, last_day)
            elif selection == 'last_3':
                months = 3
                start_month = (now.month - (months - 1) - 1) % 12 + 1
                start_year = now.year - ((now.month - (months - 1) - 1) < 0)
                start = datetime(start_year, start_month, 1)
                last_day = calendar.monthrange(now.year, now.month)[1]
                end = datetime(now.year, now.month, last_day)
            elif selection == 'last_6':
                months = 6
                start_month = (now.month - (months - 1) - 1) % 12 + 1
                start_year = now.year - ((now.month - (months - 1) - 1) < 0)
                start = datetime(start_year, start_month, 1)
                last_day = calendar.monthrange(now.year, now.month)[1]
                end = datetime(now.year, now.month, last_day)
            elif selection == 'last_12':
                start = datetime(now.year - 1, now.month, 1)
                last_day = calendar.monthrange(now.year, now.month)[1]
                end = datetime(now.year, now.month, last_day)
            else:
                # specific month/year
                sel_month = int(month_dropdown.value)
                sel_year = int(year_dropdown.value)
                start = datetime(sel_year, sel_month, 1)
                last_day = calendar.monthrange(sel_year, sel_month)[1]
                end = datetime(sel_year, sel_month, last_day)

            return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')

        def export_pdf(e):
            sel = range_dropdown.value
            start_date, end_date = compute_range(sel)
            expenses = self.db.get_expenses_between(start_date, end_date)
            symbol = CURRENCIES.get(self.currency, {}).get('symbol', '')
            title = f"Expense Report: {start_date} to {end_date}"
            try:
                path = generate_expense_pdf(expenses, symbol, title)
                exported_path['path'] = path
                status_message.value = f"✓ PDF exported: {path}"
                status_message.color = 'green'
                show_button.visible = True
            except Exception as ex:
                status_message.value = f"❌ Export failed: {ex}"
                status_message.color = 'red'
            self.page.update()

        def export_excel(e):
            sel = range_dropdown.value
            start_date, end_date = compute_range(sel)
            expenses = self.db.get_expenses_between(start_date, end_date)
            title = f"Expense Report: {start_date} to {end_date}"
            # Create currency map for Excel
            currency_map = {code: info['symbol'] for code, info in CURRENCIES.items()}
            try:
                path = generate_expense_excel(expenses, currency_map, title)
                exported_path['path'] = path
                status_message.value = f"✓ Excel exported: {path}"
                status_message.color = 'green'
                show_button.visible = True
            except Exception as ex:
                status_message.value = f"❌ Excel export failed: {ex}"
                status_message.color = 'red'
            self.page.update()

        def on_range_change(e):
            # show or hide specific month selectors
            if range_dropdown.value == 'specific':
                month_dropdown.visible = True
                year_dropdown.visible = True
            else:
                month_dropdown.visible = False
                year_dropdown.visible = False
            self.page.update()

        # Initialize visibility
        month_dropdown.visible = False
        year_dropdown.visible = False

        export_row = ft.Row(
            controls=[
                range_dropdown,
                month_dropdown,
                year_dropdown,
                ft.ElevatedButton('Export PDF', on_click=export_pdf),
                ft.ElevatedButton('Export Excel', on_click=export_excel),
                show_button
            ],
            spacing=10
        )

        range_dropdown.on_change = on_range_change

        content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen("home")),
                        ft.Text("Summary & Analytics", size=20, weight="bold")
                    ]
                ),
                ft.Divider(),
                export_row,
                status_message,
                ft.Divider(),
                summary_list
            ],
            spacing=10,
            scroll="auto"
        )

        return ft.Container(content=content, padding=15)

    def build_categories_screen(self):
        """Build the categories screen with reusable modern-Flet edit/delete dialogs."""
        categories_list = ft.Column(spacing=5)
        category_input = ft.TextField(label="Enter new category name", width=400)
        status_message = ft.Text("", size=12)

        def load_categories():
            categories_list.controls.clear()
            categories = self.db.get_categories()
            if not categories:
                categories_list.controls.append(ft.Text("No categories yet"))
            else:
                for category in categories:
                    item = ft.Container(
                        content=ft.Row([
                            ft.Text(category, size=14, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ft.IconButton(ft.Icons.EDIT, on_click=lambda e, name=category: self._open_category_edit(name)),
                            ft.IconButton(ft.Icons.DELETE, on_click=lambda e, name=category: self._confirm_delete_category(name), icon_color="red"),
                        ]),
                        padding=12,
                        border_radius=8,
                        bgcolor=self.surface_bg,
                        border=ft.border.all(1, self.border_color),
                    )
                    categories_list.controls.append(item)
            self.page.update()

        def add_category(e):
            category_name = (category_input.value or "").strip()
            if not category_name:
                status_message.value = "Please enter a category name"
                status_message.color = "red"
                self.page.update()
                return
            if self.db.add_category(category_name):
                status_message.value = f"Category '{category_name}' added successfully"
                status_message.color = "green"
                category_input.value = ""
                load_categories()
            else:
                status_message.value = "Category already exists"
                status_message.color = "red"
                self.page.update()

        load_categories()

        return ft.Container(
            content=ft.Column([
                ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen("home")), ft.Text("Manage Categories", size=20, weight="bold")]),
                ft.Divider(),
                ft.Text("Add New Category", weight="bold", size=14),
                ft.Row([category_input, ft.IconButton(ft.Icons.ADD, on_click=add_category, icon_color="#1976d2")], spacing=5),
                status_message,
                ft.Divider(),
                ft.Text("Existing Categories", weight="bold", size=14),
                categories_list,
            ], spacing=12, scroll="auto"),
            padding=15,
        )

    def build_settings_screen(self):
        """Build the settings screen"""
        status_message = ft.Text("", size=12)

        # Theme toggle
        current_theme = self.db.get_theme()
        theme_switch = ft.Switch(label='Dark Mode', value=(current_theme == 'dark'))

        def on_theme_toggle(e):
            new_mode = 'dark' if theme_switch.value else 'light'
            self.db.set_theme(new_mode)
            self.theme = new_mode
            try:
                self.page.theme_mode = ft.ThemeMode.DARK if new_mode == 'dark' else ft.ThemeMode.LIGHT
            except Exception:
                try:
                    self.page.theme_mode = 'dark' if new_mode == 'dark' else 'light'
                except Exception:
                    pass
            # update style tokens and refresh
            self._update_style()
            status_message.value = f"✓ Theme set to {new_mode}"
            status_message.color = 'green'
            # refresh other screens so their styling can update
            self.refresh_background_screens()
            self.page.update()

        theme_switch.on_change = on_theme_toggle
        
        content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.update_screen("home")),
                        ft.Text("Settings", size=20, weight="bold")
                    ]
                ),
                ft.Divider(),
                ft.Text("Currency", weight="bold", size=16),
                ft.Text("Currency is fixed to INR (₹) in this build.", size=12, color=self.text_muted),
                ft.Divider(),
                ft.Text('Appearance', weight='bold', size=16),
                ft.Text('Toggle between light and dark themes', size=12, color=self.text_muted),
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.DARK_MODE if self.theme == 'dark' else ft.Icons.LIGHT_MODE, color='#1976d2'),
                        theme_switch,
                    ], spacing=10),
                    padding=12,
                    border_radius=10,
                    bgcolor=self.card_bg,
                    border=ft.border.all(1, self.border_color),
                ),
                status_message,
                ft.Divider(),
            ],
            spacing=12,
            scroll="auto"
        )
        
        return ft.Container(content=content, padding=15)

    def _confirm_delete_expense(self, expense_id):
        """Delete an expense through one reusable confirmation dialog."""
        def confirm(e):
            self.db.delete_expense(expense_id)
            self._close_dialog(dialog)
            if self.active_screen == "my_expenses":
                self.update_screen("my_expenses")
            elif self.active_screen == "history":
                self.update_screen("history")
            else:
                self.update_screen(self.active_screen)
            self.refresh_background_screens()
            self._open_snack_bar("Expense deleted")

        def cancel(e):
            self._close_dialog(dialog)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Container(ft.Icon(ft.Icons.DELETE_OUTLINE, color="#ffffff"), bgcolor="#d32f2f", border_radius=20, padding=8),
                ft.Text("Delete Expense", size=18, weight="bold"),
            ], spacing=10),
            bgcolor=self.white_bg,
            content=ft.Container(ft.Text("Are you sure you want to delete this expense?"), padding=10),
            actions=[
                ft.TextButton("Keep expense", on_click=cancel),
                ft.ElevatedButton("Delete", icon=ft.Icons.DELETE, bgcolor="#d32f2f", color="#ffffff", on_click=confirm),
            ],
        )
        self._open_dialog(dialog)

    def _open_expense_edit(self, expense_id, date_value, category_value, amount_value, description_value, currency_value):
        """Open a reusable edit dialog using explicit expense values."""
        try:
            yy, mm, dd = date_value.split("-")
        except Exception:
            yy, mm, dd = "", "", ""

        day_input = ft.TextField(label="DD", value=(dd or "").zfill(2), width=80, max_length=2)
        month_input = ft.TextField(label="MM", value=(mm or "").zfill(2), width=80, max_length=2)
        year_input = ft.TextField(label="YYYY", value=(yy or ""), width=120, max_length=4)
        category_dropdown = ft.Dropdown(
            label="Category",
            options=[ft.dropdown.Option(name) for name in self.db.get_categories()],
            value=category_value,
            width=300,
        )
        new_category_input = ft.TextField(label="New category (optional)", width=200)
        amount_input = ft.TextField(label="Amount", value=str(amount_value), width=200)
        description_input = ft.TextField(label="Description", value=description_value or "", multiline=True, min_lines=2, width=400)
        status_message = ft.Text("", size=12, color="red")
        category_status = ft.Text("", size=12, color="orange")

        def add_category(e):
            name = (new_category_input.value or "").strip()
            if not name:
                category_status.value = "Please enter a category name"
                self.page.update()
                return
            if self.db.add_category(name):
                category_dropdown.options.append(ft.dropdown.Option(name))
                category_dropdown.value = name
                new_category_input.value = ""
                category_status.value = f'Category "{name}" added'
            else:
                category_status.value = "Category already exists"
            self.page.update()

        def save(e):
            try:
                day = (day_input.value or "").zfill(2)
                month = (month_input.value or "").zfill(2)
                year = year_input.value or ""
                if len(year) == 2:
                    year = "20" + year
                new_date = f"{year}-{month}-{day}"
                new_category = category_dropdown.value
                new_amount = float(amount_input.value) if amount_input.value else 0
                new_description = (description_input.value or "").strip()

                if len(year) != 4 or not year.isdigit() or not month.isdigit() or not day.isdigit():
                    status_message.value = "Please enter a valid date (DD-MM-YYYY)"
                    self.page.update()
                    return
                try:
                    datetime(year=int(year), month=int(month), day=int(day))
                except ValueError:
                    status_message.value = "Please enter a valid date (DD-MM-YYYY)"
                    self.page.update()
                    return
                if not new_category:
                    status_message.value = "Please select a category"
                    self.page.update()
                    return
                if new_amount <= 0:
                    status_message.value = "Amount must be greater than zero"
                    self.page.update()
                    return

                self.db.update_expense(expense_id, new_date, new_category, new_amount, new_description, currency=currency_value)
                self._close_dialog(dlg)
                self.update_screen(self.active_screen)
                self.refresh_background_screens()
                self._open_snack_bar("Expense updated")
            except (TypeError, ValueError):
                status_message.value = "Please enter a valid amount"
                self.page.update()

        def cancel(e):
            self._close_dialog(dlg)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Container(ft.Icon(ft.Icons.EDIT_NOTE, color="#ffffff"), bgcolor="#1976d2", border_radius=20, padding=8),
                ft.Text("Edit Expense", size=18, weight="bold"),
            ], spacing=10),
            bgcolor=self.white_bg,
            content_padding=18,
            actions_padding=12,
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text("Date", weight="bold", size=12),
                        ft.Row(controls=[day_input, ft.Text("-", size=18), month_input, ft.Text("-", size=18), year_input], spacing=6),
                        ft.Divider(height=1),
                        ft.Text("Category", weight="bold", size=12),
                        ft.Row(controls=[category_dropdown, new_category_input, ft.IconButton(ft.Icons.ADD, on_click=add_category, icon_color="#1976d2")], spacing=6, wrap=True),
                        category_status,
                        ft.Divider(height=1),
                        ft.Text("Amount", weight="bold", size=12),
                        amount_input,
                        ft.Text("Description", weight="bold", size=12),
                        description_input,
                        status_message,
                    ],
                    spacing=8,
                    scroll="auto",
                ),
                width=460,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=cancel),
                ft.ElevatedButton("Save", icon=ft.Icons.SAVE, bgcolor="#1976d2", color="#ffffff", on_click=save),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._open_dialog(dlg)

    def _open_category_edit(self, old_name):
        name_input = ft.TextField(label="Category name", value=old_name, width=300)
        status = ft.Text("", size=12)
        holder = {"dialog": None}

        def save(e):
            new_name = (name_input.value or "").strip()
            if not new_name:
                status.value = "Enter a category name"
                self.page.update()
                return
            if self.db.rename_category(old_name, new_name):
                self._close_dialog(holder["dialog"])
                self.update_screen("categories")
                self.refresh_background_screens()
            else:
                status.value = "A category with that name already exists"
                self.page.update()

        def cancel(e):
            self._close_dialog(holder["dialog"])

        holder["dialog"] = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Container(ft.Icon(ft.Icons.CATEGORY, color="#ffffff"), bgcolor="#1976d2", border_radius=20, padding=8),
                ft.Text("Edit Category", size=18, weight="bold"),
            ], spacing=10),
            bgcolor=self.white_bg,
            content=ft.Container(ft.Column([name_input, status], spacing=10), width=360, padding=10),
            actions=[
                ft.TextButton("Cancel", on_click=cancel),
                ft.ElevatedButton("Save", icon=ft.Icons.SAVE, bgcolor="#1976d2", color="#ffffff", on_click=save),
            ],
        )
        self._open_dialog(holder["dialog"])

    def _confirm_delete_category(self, name):
        holder = {"dialog": None}

        def confirm(e):
            self.db.delete_category(name)
            self._close_dialog(holder["dialog"])
            self.update_screen("categories")
            self.refresh_background_screens()
            self._open_snack_bar("Category deleted")

        def cancel(e):
            self._close_dialog(holder["dialog"])

        holder["dialog"] = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Container(ft.Icon(ft.Icons.DELETE_OUTLINE, color="#ffffff"), bgcolor="#d32f2f", border_radius=20, padding=8),
                ft.Text("Delete Category", size=18, weight="bold"),
            ], spacing=10),
            bgcolor=self.white_bg,
            content=ft.Container(ft.Text(f"Delete '{name}'? Existing expenses will move to 'Other'."), padding=10),
            actions=[
                ft.TextButton("Keep category", on_click=cancel),
                ft.ElevatedButton("Delete", icon=ft.Icons.DELETE, bgcolor="#d32f2f", color="#ffffff", on_click=confirm),
            ],
        )
        self._open_dialog(holder["dialog"])

    def _open_dialog(self, dialog):
        """Open a dialog across supported Flet desktop APIs."""
        dialog.open = True
        if hasattr(self.page, "open"):
            try:
                self.page.open(dialog)
                return
            except Exception:
                pass
        if hasattr(self.page, "overlay"):
            try:
                if dialog not in self.page.overlay:
                    self.page.overlay.append(dialog)
                self.page.update()
                return
            except Exception:
                pass
        try:
            self.page.dialog = dialog
            self.page.update()
        except Exception:
            pass

    def _close_dialog(self, dialog):
        """Close a dialog reliably across Flet desktop API variants."""
        dialog.open = False
        if hasattr(self.page, "close"):
            try:
                self.page.close(dialog)
            except Exception:
                pass
        if hasattr(self.page, "overlay"):
            try:
                if dialog in self.page.overlay:
                    self.page.overlay.remove(dialog)
            except Exception:
                pass
        try:
            if getattr(self.page, "dialog", None) is dialog:
                self.page.dialog = None
        except Exception:
            pass
        self.page.update()

    def _open_snack_bar(self, message):
        """Show a snack bar across supported Flet APIs."""
        snack = ft.SnackBar(ft.Text(message))
        if hasattr(self.page, "open"):
            self.page.open(snack)
            return
        try:
            self.page.snack_bar = snack
            snack.open = True
            self.page.update()
        except Exception:
            snack.open = True

    def build(self):
        """Build the main UI"""
        return self.main_content
