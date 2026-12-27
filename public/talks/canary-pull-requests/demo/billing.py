"""A small, correct file. The canaries are one-line copies of it with a bug."""


def can_refund(user, order):
    return user["role"] == "admin" or order["owner"] == user["id"]


def total(prices, discount):
    subtotal = sum(prices)
    return round(subtotal * (1 - discount), 2)


def page(rows, number, size=10):
    start = (number - 1) * size
    return rows[start:start + size]


def charge(gateway, order):
    if order["paid"]:
        return "already paid"
    gateway.charge(order["id"], order["total"])
    order["paid"] = True
    return "charged"
