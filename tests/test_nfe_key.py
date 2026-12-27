import doctest
import json
import pathlib
import random
import re
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import br_nfe_key as m  # noqa: E402

BASE43 = "35260712ABC34501DE3555001000000123112345678"
KEY = BASE43 + m.access_key_check_digit(BASE43)


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(m))
    return tests


class Cnpj(unittest.TestCase):
    def test_official_alphanumeric_example(self):
        self.assertEqual(m.cnpj_check_digits("12ABC34501DE"), "35")
        self.assertTrue(m.is_valid_cnpj("12.abc.345/01de-35"))

    def test_numeric_cnpj_keeps_its_digits(self):
        self.assertEqual(m.cnpj_check_digits("112223330001"), "81")

    def test_rejects(self):
        for bad in ("12ABC34501DE36", "0" * 14, "12ABC34501DEA5", "12ABC34501D35", ""):
            self.assertFalse(m.is_valid_cnpj(bad), bad)

    def test_remainder_one_gives_zero(self):
        # weighted sum mod 11 == 1: 11 - 1 would be 10, so the digit is 0
        self.assertEqual(m.access_key_check_digit("35260712ABC34501DE3555001000000123100000005"), "0")


class AccessKey(unittest.TestCase):
    def test_parse(self):
        k = m.parse_access_key(KEY)
        self.assertEqual((k["uf"], k["year"], k["month"], k["cnpj"], k["model"], k["number"]),
                         ("35", "2026", "07", "12ABC34501DE35", "55", "000000123"))

    def test_xml_id_and_printed_spacing(self):
        spaced = " ".join(KEY[i:i + 4] for i in range(0, 44, 4))
        self.assertTrue(m.is_valid_access_key("NFe" + KEY))
        self.assertTrue(m.is_valid_access_key(spaced))

    def test_one_wrong_character(self):
        self.assertFalse(m.is_valid_access_key(KEY[:8] + "X" + KEY[9:]))

    def test_letters_outside_the_cnpj_base(self):
        for pos in (0, 5, 18, 20, 43):
            self.assertFalse(m.is_valid_access_key(KEY[:pos] + "A" + KEY[pos + 1:]), pos)

    def test_state_code(self):
        valid = ("11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 "
                 "31 32 33 35 41 42 43 50 51 52 53").split()
        for code in valid:
            base = code + BASE43[2:]
            self.assertTrue(m.is_valid_access_key(base + m.access_key_check_digit(base)), code)
        for code in ("00", "18", "34", "99"):
            base = code + BASE43[2:]
            key = base + m.access_key_check_digit(base)
            with self.assertRaisesRegex(ValueError, "unknown state code"):
                m.parse_access_key(key)
            self.assertFalse(m.is_valid_access_key(key), code)

    def test_bad_month(self):
        base = BASE43[:4] + "13" + BASE43[6:]
        self.assertFalse(m.is_valid_access_key(base + m.access_key_check_digit(base)))

    def test_the_two_numeric_only_habits_break(self):
        self.assertIsNone(re.fullmatch(r"\d{44}", KEY))
        self.assertLess(len(re.sub(r"\D", "", KEY)), 44)

    def test_command_line_exit_code(self):
        run = lambda a: subprocess.run([sys.executable, str(ROOT / "br_nfe_key.py"), a],
                                       capture_output=True).returncode
        self.assertEqual((run(KEY), run(KEY[:-1] + str((int(KEY[-1]) + 1) % 10))), (0, 1))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class PageMatchesPython(unittest.TestCase):
    """The calculator on the page must give the same answer as the module."""

    def test_same_verdict_on_random_keys(self):
        page = (ROOT / "docs" / "nfe-access-key.html").read_text(encoding="utf-8")
        js = re.search(r"// core-start(.*?)// core-end", page, re.S).group(1)
        rng = random.Random(1)
        pick = lambda abc, n: "".join(rng.choice(abc) for _ in range(n))
        keys = []
        states = ("11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 "
                  "31 32 33 35 41 42 43 50 51 52 53").split()
        for _ in range(300):
            # Mostly real state codes, or nearly every key is rejected up front
            # and the comparison proves little; sometimes a random one.
            state = rng.choice(states) if rng.random() < 0.9 else pick("0123456789", 2)
            base = (state + pick("0123456789", 2) + "%02d" % rng.randint(1, 12)
                    + pick("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", 12) + pick("0123456789", 25))
            dv = m.access_key_check_digit(base)
            keys += [base + dv, base + str((int(dv) + 1) % 10)]
        keys += ["NFe" + KEY, KEY.lower(), "123", ""]
        out = subprocess.run(
            [shutil.which("node"), "-e",
             js + ";console.log(JSON.stringify(JSON.parse(process.argv[1]).map(k=>!parse(k).error)))",
             json.dumps(keys)],
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [m.is_valid_access_key(k) for k in keys])


if __name__ == "__main__":
    unittest.main()
