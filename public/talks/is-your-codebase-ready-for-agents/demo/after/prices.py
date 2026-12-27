def total(items, percent_off=0):
    """Add up the items, then take the discount off."""
    amount = sum(items)
    if percent_off > 0:
        amount = amount * (1 - percent_off / 100)
    return round(amount, 2)
