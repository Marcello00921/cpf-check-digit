import doctest
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cpf_check_digit as cpf  # noqa: E402


BASE = "280.012.389"  # example base printed in the Receita Federal leaflet
FULL = BASE + "-" + cpf.check_digits(BASE)


class TestCPF(unittest.TestCase):
    def test_example_from_receita_leaflet(self):
        self.assertEqual(cpf.check_digits(BASE), "38")

    def test_more_known_values(self):
        self.assertEqual(cpf.check_digits("111444777"), "35")
        self.assertEqual(cpf.check_digits("123456789"), "09")

    def test_punctuation_ignored(self):
        self.assertTrue(cpf.is_valid(FULL))
        self.assertTrue(cpf.is_valid(" " + FULL.replace(".", "").replace("-", "") + " "))

    def test_wrong_digit(self):
        self.assertFalse(cpf.is_valid(FULL[:-1] + "9"))
        self.assertFalse(cpf.is_valid(FULL[:-2] + "48"))

    def test_repeated_digits_rejected(self):
        for d in "0123456789":
            self.assertFalse(cpf.is_valid(d * 11))

    def test_wrong_length(self):
        self.assertFalse(cpf.is_valid("2800123893"))
        with self.assertRaises(ValueError):
            cpf.check_digits("12345")

    def test_cli_exit_code(self):
        script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "cpf_check_digit.py")

        def run(*args):
            return subprocess.run([sys.executable, script, *args],
                                  capture_output=True, text=True)

        ok = run(FULL)
        self.assertEqual(ok.returncode, 0)
        self.assertIn(FULL + " valid", ok.stdout)
        bad = run("123")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("123 invalid", bad.stdout)
        both = run("123", FULL)  # invalid first: the valid one is still printed
        self.assertEqual(both.returncode, 1)
        self.assertIn("123 invalid", both.stdout)
        self.assertIn(FULL + " valid", both.stdout)
        self.assertEqual(run(BASE).returncode, 0)  # a 9-digit base prints its check digits
        self.assertEqual(run().returncode, 0)

    def test_region(self):
        self.assertEqual(cpf.region(BASE), "PR, SC")
        self.assertEqual(cpf.region("123456788"), "SP")

    def test_remainder_below_two_gives_zero(self):
        # every base that hits remainder 0 or 1 on the first digit must give "0"
        for n in range(0, 2000):
            base = "%09d" % (n * 7919)
            s = sum(int(x) * w for x, w in zip(base, range(10, 1, -1)))
            if s % 11 < 2:
                self.assertEqual(cpf.check_digits(base)[0], "0")

    def test_doctests(self):
        self.assertEqual(doctest.testmod(cpf).failed, 0)

    def test_readme_examples(self):
        # the README examples (CPF and the boleto barcode section) run as doctests
        readme = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        # only the inside of ```python fences, so the closing fence is not read as expected output
        blocks = re.findall(r"```python\n(.*?)```", text, flags=re.S)
        self.assertGreaterEqual(len(blocks), 2)
        test = doctest.DocTestParser().get_doctest("\n".join(blocks), {}, "README.md", readme, 0)
        runner = doctest.DocTestRunner()
        runner.run(test)
        self.assertGreater(runner.tries, 0)
        self.assertEqual(runner.failures, 0)


if __name__ == "__main__":
    unittest.main()
