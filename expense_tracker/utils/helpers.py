from datetime import datetime

# Currency symbols and names
CURRENCIES = {
    'INR': {'symbol': '₹', 'name': 'Indian Rupee'},
    'USD': {'symbol': '$', 'name': 'US Dollar'},
    'EUR': {'symbol': '€', 'name': 'Euro'},
    'GBP': {'symbol': '£', 'name': 'British Pound'},
    'SAR': {'symbol': '﷼', 'name': 'Saudi Riyal'},
    'AED': {'symbol': 'د.إ', 'name': 'UAE Dirham'},
    'JPY': {'symbol': '¥', 'name': 'Japanese Yen'},
    'CNY': {'symbol': '¥', 'name': 'Chinese Yuan'},
    'INR': {'symbol': '₹', 'name': 'Indian Rupee'},
    'GHS': {'symbol': '₵', 'name': 'Ghanaian Cedi'}
}


def format_currency(amount, currency_code='INR'):
    """Format amount as currency"""
    if currency_code in CURRENCIES:
        symbol = CURRENCIES[currency_code]['symbol']
    else:
        symbol = '₹'  # Default to INR
    return f"{symbol}{amount:.2f}"


def get_current_date():
    """Get today's date as YYYY-MM-DD string"""
    return datetime.now().strftime('%Y-%m-%d')


def parse_date(date_string):
    """Parse YYYY-MM-DD string to datetime object"""
    return datetime.strptime(date_string, '%Y-%m-%d')


def get_month_year_string(month, year):
    """Get month name and year"""
    months = ['January', 'February', 'March', 'April', 'May', 'June',
              'July', 'August', 'September', 'October', 'November', 'December']
    return f"{months[month-1]} {year}"
