import sys, unittest
sys.path.insert(0, ".")
from prices import total

class T(unittest.TestCase):
    def test_no_discount(self): self.assertEqual(total([10, 20]), 30)
    def test_half_off(self): self.assertEqual(total([10, 20], 50), 15)
    def test_rounds_at_the_end(self): self.assertEqual(total([0.105, 0.105]), 0.21)
