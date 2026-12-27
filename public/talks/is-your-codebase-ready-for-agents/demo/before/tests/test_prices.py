import random, sys, time, unittest
sys.path.insert(0, ".")
from prices import total

class T(unittest.TestCase):
    def test_total(self):
        time.sleep(2)            # waits for a service that is no longer used
        total([10, 20], 50)      # runs the code, checks nothing
