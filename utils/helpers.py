# utils/helpers.py
# Helper utilities: to_decimal, moneyfmt, hash_password

from decimal import Decimal, InvalidOperation, getcontext
import hashlib

getcontext().prec = 28

def to_decimal(v):
    """Convert v to Decimal safely. Accepts str/float/int/Decimal."""
    if v is None:
        return Decimal("0")
    if isinstance(v, Decimal):
        return v
    try:
        # if it's float, convert via str to avoid float precision surprises
        if isinstance(v, float):
            v = format(v, "f")
        return Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        # try to strip commas and whitespace
        try:
            s = str(v).replace(",", "").strip()
            return Decimal(s)
        except Exception:
            return Decimal("0")

def moneyfmt(v, places=2, curr='', sep=',', dp='.', pos='', neg='-'):
    """
    Simple money formatter to match {val:,.2f}-like behavior but returns string.
    """
    d = to_decimal(v)
    sign = pos if d >= 0 else neg
    d = abs(d).quantize(Decimal(10) ** -places)
    q = f"{d:.{places}f}"
    whole, frac = q.split('.')
    # add thousands separator
    s = ''
    while len(whole) > 3:
        s = sep + whole[-3:] + s
        whole = whole[:-3]
    s = whole + s
    return f"{sign}{curr}{s}{dp}{frac}"

def hash_password(password: str):
    """Return sha256 hex digest for a password (not salted)."""
    if password is None:
        password = ''
    return hashlib.sha256(password.encode('utf-8')).hexdigest()
