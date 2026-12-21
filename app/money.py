"""Money helpers. Amounts are Decimal with two places, from the request to the database."""
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("999999999999.99")  # what Numeric(14, 2) can hold


def to_cents(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_amount(value):
    """Return a JSON number as a positive Decimal, or None if it is not a valid amount.

    Going through str() keeps 0.1 as 0.1 rather than its binary approximation.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    amount = Decimal(str(value))
    if not amount.is_finite() or amount <= 0 or amount > MAX_AMOUNT:
        return None
    if amount != to_cents(amount):
        return None  # more than two decimal places
    return to_cents(amount)
