"""Money helpers. All amounts are integer minor units (cents) to avoid float errors."""

from decimal import Decimal, InvalidOperation

MAX_CENTS = 100_000_000_000  # 1 billion in major units


def to_hundredths(value):
    """Parse a non-negative decimal with at most 2 places into an integer of hundredths."""
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a number.")
    if not number.is_finite() or number < 0:
        raise ValueError(f"'{value}' must be zero or more.")
    if number > Decimal(MAX_CENTS) / 100:
        raise ValueError(f"'{value}' is too large.")
    scaled = number * 100
    if scaled != scaled.to_integral_value():
        raise ValueError(f"'{value}' has more than 2 decimal places.")
    return int(scaled)


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole}.{fraction:02d}"
