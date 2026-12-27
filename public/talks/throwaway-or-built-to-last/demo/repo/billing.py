# shelf-life: durable owner=payments
from rates import rate


def total(amount, currency):
    return round(amount * rate(currency), 2)
