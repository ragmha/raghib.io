"""A tiny checkout. Each step is a change that looks fine on its own."""
import itertools

_ids = itertools.count(1)


class Bank:
    """Charges once for each payment id. The first `slow` answers arrive too late."""

    def __init__(self, slow=0):
        self.slow, self.charges = slow, {}

    def charge(self, payment_id, amount):
        self.charges.setdefault(payment_id, amount)  # the money moves here
        if self.slow > 0:
            self.slow -= 1
            raise TimeoutError                       # and then the answer is lost


def retry(call, times=3):
    """Change 1: try again when the bank is slow."""
    for attempt in range(times):
        try:
            return call()
        except TimeoutError:
            if attempt == times - 1:
                raise


def pay_v1(bank, order, amount):
    """The id comes from the order, so a repeat is the same payment."""
    retry(lambda: bank.charge(f"order-{order}", amount))


def pay_v2(bank, order, amount):
    """Change 2: one helper makes every id, so the code is tidier."""
    retry(lambda: bank.charge(f"pay-{next(_ids)}", amount))
