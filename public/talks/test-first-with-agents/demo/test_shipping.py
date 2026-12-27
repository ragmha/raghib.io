"""Written by a person, before the code. The agent may read it, not change it."""
import unittest

from shipping import fee


class Fee(unittest.TestCase):
    def test_small_order_pays(self):
        self.assertEqual(fee(20), 5)

    def test_free_from_fifty(self):
        self.assertEqual(fee(50), 0)

    def test_negative_is_refused(self):
        with self.assertRaises(ValueError):
            fee(-1)
