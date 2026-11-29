"""Money helpers. Amounts are whole cents."""
from .errors import BadRequest

FEE_BPS = 750
MIN_FEE_CENTS = 50


def require_cents(value, name="amount"):
    if type(value) is not int or value < 0:
        raise BadRequest(f"{name} must be a whole number of cents")
    return value


def fee_cents(amount_cents, bps=FEE_BPS):
    """The service fee for an amount: bps of it, rounded up, at least 50."""
    require_cents(amount_cents)
    fee = -(-amount_cents * bps // 10000)
    return max(fee, MIN_FEE_CENTS)


def total_with_fee(amount_cents):
    return amount_cents + fee_cents(amount_cents)


def display(cents):
    require_cents(cents)
    return f"{cents // 100}.{cents % 100:02d}"
