import unittest

from lab import run


class MissingValues(unittest.TestCase):
    def test_no_phone(self):
        self.assertEqual(run("m01.sql", "no_phone"), [("Ben",), ("Dan",)])

    def test_phone_share(self):
        self.assertEqual(run("m01.sql", "phone_share"), [(4, 2)])

    def test_never_ordered(self):
        self.assertEqual(run("m01.sql", "never_ordered"), [("Cleo",), ("Dan",)])
