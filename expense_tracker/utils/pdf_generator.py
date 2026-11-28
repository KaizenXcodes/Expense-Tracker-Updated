from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
import os
from pathlib import Path
from datetime import datetime
from collections import defaultdict


def ensure_exports_dir():
    # Prefer the user's Downloads folder for exported PDFs; fall back to app data
    downloads = None
    try:
        downloads = Path.home() / 'Downloads'
        downloads.mkdir(parents=True, exist_ok=True)
    except Exception:
        downloads = None

    if downloads and downloads.exists():
        exports = downloads / 'ExpenseTrackerExports'
    else:
        app_data = Path.home() / '.expense_tracker'
        app_data.mkdir(parents=True, exist_ok=True)
        exports = app_data / 'exports'

    exports.mkdir(parents=True, exist_ok=True)
    return exports


def generate_expense_pdf(expenses, currency_symbol, title, filename=None, company_name=None, logo_path=None):
    """Generate a PDF report with month-wise grouping, totals, and category analysis.
    - expenses: list of tuples (id, date, category, amount, description[, currency], created_at)
    - currency_symbol: fallback string like '₹' or '$'
    - title: report title
    - filename: optional full path to save PDF
    - company_name: optional header/company name
    - logo_path: optional path to logo image
    Returns path to generated PDF
    """
    exports = ensure_exports_dir()
    if not filename:
        now = datetime.now().strftime('%Y%m%d%H%M%S')
        filename = exports / f"expense_report_{now}.pdf"
    else:
        filename = Path(filename)

    c = canvas.Canvas(str(filename), pagesize=A4)
    width, height = A4

    left_x = 20 * mm
    right_x = width - 20 * mm
    y_position = height - 20 * mm

    # Header: optional logo and company/name
    if logo_path and Path(logo_path).exists():
        try:
            c.drawImage(str(logo_path), left_x, y_position - 15*mm, width=30*mm, height=15*mm, preserveAspectRatio=True)
        except Exception:
            pass

    c.setFont('Helvetica-Bold', 16)
    header_x = left_x + (35*mm if logo_path else 0)
    if company_name:
        c.drawString(header_x, y_position, company_name)
        c.setFont('Helvetica', 11)
        c.drawString(header_x, y_position - 6*mm, title)
        y_position -= 12*mm
    else:
        c.drawString(header_x, y_position, title)
        y_position -= 6*mm

    c.setFont('Helvetica', 9)
    c.drawRightString(right_x, y_position, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    y_position -= 8*mm

    # Calculate totals and organize by month
    totals_by_currency = defaultdict(float)
    category_totals = defaultdict(float)
    expenses_by_month = defaultdict(list)

    for row in expenses:
        # Handle both 6 and 7 column formats
        # DB schema: id, date, category, amount, description, created_at, currency
        if len(row) == 6:
            _id, date, category, amount, description, created_at = row
            row_currency = None
        else:
            _id, date, category, amount, description, created_at, row_currency = row

        amount_f = float(amount)
        
        # Extract month key (YYYY-MM)
        month_key = date[:7] if date else 'Unknown'
        
        symbol = currency_symbol
        if row_currency:
            try:
                from expense_tracker.utils.helpers import CURRENCIES as ALL_CURRENCIES
                symbol = ALL_CURRENCIES.get(row_currency, {}).get('symbol', currency_symbol)
            except Exception:
                pass

        expenses_by_month[month_key].append({
            'date': date,
            'category': category,
            'description': description or '-',
            'amount': amount_f,
            'symbol': symbol,
            'currency': row_currency or 'DEFAULT'
        })
        
        totals_by_currency[row_currency or 'DEFAULT'] += amount_f
        category_totals[category] += amount_f

    # Calculate grand total
    grand_total = sum(totals_by_currency.values())

    # Display total expenses summary below heading
    c.setFont('Helvetica-Bold', 11)
    c.drawString(left_x, y_position, 'Total Expenses Summary')
    y_position -= 6*mm
    
    c.setFont('Helvetica', 10)
    c.drawString(left_x, y_position, f"Grand Total: ₹{grand_total:.2f}")
    y_position -= 8*mm
    c.setLineWidth(0.5)
    c.line(left_x, y_position, right_x, y_position)
    y_position -= 6*mm

    # Month-wise expenses
    for month_key in sorted(expenses_by_month.keys(), reverse=True):
        month_expenses = expenses_by_month[month_key]
        month_total = sum(exp['amount'] for exp in month_expenses)

        # Check if we need a new page
        if y_position < 50*mm:
            c.showPage()
            y_position = height - 20*mm

        # Month header
        c.setFont('Helvetica-Bold', 12)
        c.drawString(left_x, y_position, f"Month: {month_key}")
        y_position -= 6*mm

        # Month table
        table_data = [['Date', 'Category', 'Description', 'Amount']]
        for exp in month_expenses:
            table_data.append([
                exp['date'],
                exp['category'],
                exp['description'],
                f"{exp['symbol']}{exp['amount']:.2f}"
            ])

        # Add month total row
        table_data.append(['', '', f'Month Total ({month_key})', f"₹{month_total:.2f}"])

        # Create and style table
        table = Table(table_data, colWidths=[35*mm, 40*mm, 60*mm, 30*mm])
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1976d2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.25, colors.grey),
            ('BACKGROUND', (0, 1), (-1, -2), colors.whitesmoke),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e3f2fd')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ])
        table.setStyle(style)

        table.wrapOn(c, width - 40*mm, height)
        table_height = table._height
        
        if y_position - table_height < 40*mm:
            c.showPage()
            y_position = height - 20*mm

        table.drawOn(c, left_x, y_position - table_height)
        y_position -= (table_height + 10*mm)

    # Category analysis section
    if y_position < 60*mm:
        c.showPage()
        y_position = height - 20*mm

    c.setFont('Helvetica-Bold', 12)
    c.drawString(left_x, y_position, 'Category Analysis')
    y_position -= 6*mm

    c.setFont('Helvetica', 10)
    for category in sorted(category_totals.keys()):
        cat_amount = category_totals[category]
        percentage = (cat_amount / grand_total * 100) if grand_total > 0 else 0
        c.drawString(left_x, y_position, f"{category}: ₹{cat_amount:.2f} ({percentage:.1f}%)")
        y_position -= 5*mm

    c.save()

    return str(filename)
