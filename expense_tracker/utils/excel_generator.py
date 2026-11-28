from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from pathlib import Path
from datetime import datetime
from collections import defaultdict


def ensure_exports_dir():
    """Ensure exports directory exists, prefer Downloads folder"""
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


def generate_expense_excel(expenses, currency_map, title, filename=None):
    """Generate an Excel report with month-wise grouping, totals, and category analysis.
    
    Args:
        expenses: list of tuples (id, date, category, amount, description, created_at, currency)
        currency_map: dict mapping currency code to symbol
        title: report title
        filename: optional full path to save Excel file
    
    Returns: path to generated Excel file
    """
    exports = ensure_exports_dir()
    if not filename:
        now = datetime.now().strftime('%Y%m%d%H%M%S')
        filename = exports / f"expense_report_{now}.xlsx"
    else:
        filename = Path(filename)

    wb = Workbook()
    ws = wb.active
    ws.title = "Expenses"

    # Define styles
    title_font = Font(bold=True, size=14, color="FFFFFF")
    title_fill = PatternFill(start_color="1976D2", end_color="1976D2", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1976D2", end_color="1976D2", fill_type="solid")
    month_header_font = Font(bold=True, size=11)
    month_header_fill = PatternFill(start_color="E3F2FD", end_color="E3F2FD", fill_type="solid")
    month_total_font = Font(bold=True, size=10)
    month_total_fill = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
    category_header_font = Font(bold=True, size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Title
    ws['A1'] = title
    ws['A1'].font = title_font
    ws['A1'].fill = title_fill
    ws['A1'].alignment = Alignment(horizontal="center", vertical="center")
    ws.merge_cells('A1:E1')
    ws.row_dimensions[1].height = 25

    # Generated date
    ws['A2'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws['A2'].font = Font(italic=True, size=10)
    ws.merge_cells('A2:E2')

    # Calculate totals and organize by month
    totals_by_currency = defaultdict(float)
    category_totals = defaultdict(float)
    expenses_by_month = defaultdict(list)

    for exp in expenses:
        _id, date, category, amount, description, created_at, currency = exp
        amount_f = float(amount)
        month_key = date[:7] if date else 'Unknown'
        
        expenses_by_month[month_key].append({
            'date': date,
            'category': category,
            'description': description or '-',
            'amount': amount_f,
            'currency': currency
        })
        
        totals_by_currency[currency] += amount_f
        category_totals[category] += amount_f

    # Calculate grand total
    grand_total = sum(totals_by_currency.values())

    # Total expenses summary
    ws['A3'] = "Total Expenses Summary"
    ws['A3'].font = Font(bold=True, size=11)
    ws['A4'] = f"Grand Total: ₹{grand_total:.2f}"
    ws['A4'].font = Font(bold=True, size=10)

    current_row = 6

    # Month-wise expenses
    for month_key in sorted(expenses_by_month.keys(), reverse=True):
        month_expenses = expenses_by_month[month_key]
        month_total = sum(exp['amount'] for exp in month_expenses)

        # Month header
        ws.merge_cells(f'A{current_row}:E{current_row}')
        month_cell = ws[f'A{current_row}']
        month_cell.value = f"Month: {month_key}"
        month_cell.font = month_header_font
        month_cell.fill = month_header_fill
        current_row += 1

        # Column headers
        headers = ['Date', 'Category', 'Description', 'Amount', 'Currency']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=current_row, column=col)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        current_row += 1

        # Month expenses
        for exp in month_expenses:
            ws.cell(row=current_row, column=1).value = exp['date']
            ws.cell(row=current_row, column=2).value = exp['category']
            ws.cell(row=current_row, column=3).value = exp['description']
            ws.cell(row=current_row, column=4).value = exp['amount']
            ws.cell(row=current_row, column=5).value = exp['currency']

            for col in range(1, 6):
                ws.cell(row=current_row, column=col).border = border
            current_row += 1

        # Month total row
        ws.cell(row=current_row, column=2).value = f"Month Total ({month_key})"
        ws.cell(row=current_row, column=2).font = month_total_font
        ws.cell(row=current_row, column=2).fill = month_total_fill
        ws.cell(row=current_row, column=4).value = month_total
        ws.cell(row=current_row, column=4).font = month_total_font
        ws.cell(row=current_row, column=4).fill = month_total_fill
        current_row += 2

    # Category Analysis section
    current_row += 1
    ws.merge_cells(f'A{current_row}:E{current_row}')
    category_header = ws[f'A{current_row}']
    category_header.value = "Category Analysis"
    category_header.font = category_header_font
    current_row += 1

    # Category headers
    headers = ['Category', 'Total Amount', 'Percentage']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=current_row, column=col)
        cell.value = header
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
        cell.border = border
    current_row += 1

    # Category data
    for category in sorted(category_totals.keys()):
        cat_amount = category_totals[category]
        percentage = (cat_amount / grand_total * 100) if grand_total > 0 else 0
        
        ws.cell(row=current_row, column=1).value = category
        ws.cell(row=current_row, column=1).border = border
        
        ws.cell(row=current_row, column=2).value = cat_amount
        ws.cell(row=current_row, column=2).border = border
        ws.cell(row=current_row, column=2).number_format = '0.00'
        
        ws.cell(row=current_row, column=3).value = f"{percentage:.1f}%"
        ws.cell(row=current_row, column=3).border = border
        
        current_row += 1

    # Adjust column widths
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 12

    wb.save(str(filename))
    return str(filename)

