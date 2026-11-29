"""Utility helpers."""
from datetime import datetime, date


CURRENCY_SYMBOLS = {
    "EUR": "€",
    "USD": "$",
    "GBP": "£",
    "CHF": "CHF",
    "CAD": "CA$",
    "XOF": "FCFA",
    "XAF": "FCFA",
}

CURRENCIES = ["XOF", "EUR", "USD", "GBP", "CHF", "CAD", "XAF"]


def currency_symbol(code):
    if code is None:
        return "FCFA"
    code = str(code).upper()
    return CURRENCY_SYMBOLS.get(code, code)


def _is_fcfa(currency):
    code = (currency or "XOF").upper() if isinstance(currency, str) else "XOF"
    return code in ("XOF", "XAF", "FCFA")


def _fmt(v, currency="XOF"):
    try:
        if _is_fcfa(currency):
            s = f"{float(v):,.0f}"
            s = s.replace(",", " ")
            return s
        else:
            s = f"{float(v):,.2f}"
            s = s.replace(",", " ").replace(".", ",")
            return s
    except Exception:
        return "0" if _is_fcfa(currency) else "0,00"


def money(v, currency="XOF"):
    return f"{_fmt(v, currency)} {currency_symbol(currency)}"


def money2(v, currency="XOF"):
    return _fmt(v, currency)


def today():
    return date.today().isoformat()


def month_now():
    return date.today().strftime("%Y-%m")


def month_label(m):
    try:
        d = datetime.strptime(m, "%Y-%m")
        return d.strftime("%B %Y")
    except Exception:
        return m


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except Exception:
            pass
    return None


ACCOUNT_TYPES = {
    "checking": "Compte courant",
    "savings": "Épargne",
    "cash": "Espèces",
    "credit": "Carte de crédit",
    "investment": "Investissement",
}

COLORS = [
    "#3B82F6", "#10B981", "#8B5CF6", "#F59E0B", "#EF4444",
    "#EC4899", "#06B6D4", "#6366F1", "#F97316", "#84CC16",
]