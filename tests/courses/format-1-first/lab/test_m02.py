import unittest

from lab import run


class Joins(unittest.TestCase):
    def test_paid_per_customer(self):
        self.assertEqual(run("m02.sql", "paid_per_customer"), [("Ada", 1), ("Ben", 0), ("Cleo", 0), ("Dan", 0)])

    def test_revenue(self):
        self.assertEqual(run("m02.sql", "revenue"), [(250,)])
