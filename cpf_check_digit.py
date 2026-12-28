"""CPF check digits (Brazilian individual taxpayer number), standard library only.

A CPF has 11 digits: 9 base digits and 2 check digits (DV, "digito verificador").

First check digit: multiply the 9 base digits by the weights 10, 9, ..., 2 and add.
Take the remainder of the sum divided by 11. If the remainder is 0 or 1, the digit is 0;
otherwise it is 11 minus the remainder.

Second check digit: same rule over the 10 digits (base + first check digit) with the
weights 11, 10, ..., 2.

>>> check_digits("280012389")
'38'
>>> full = "280.012.389-" + check_digits("280012389")
>>> is_valid(full)
True
>>> is_valid(full[:-1] + "9")
False
>>> is_valid("1" * 11)  # passes the math, rejected by the Receita rule
False

What the check digits do NOT tell you: that the number was ever issued, or that it
belongs to the person in front of you. They only catch typos.
"""
import re
import sys

__all__ = ["check_digit", "check_digits", "is_valid", "region"]

# 9th digit -> fiscal region that issued the CPF (Receita Federal).
REGIONS = {
    "0": "RS",
    "1": "DF, GO, MS, MT, TO",
    "2": "AC, AM, AP, PA, RO, RR",
    "3": "CE, MA, PI",
    "4": "AL, PB, PE, RN",
    "5": "BA, SE",
    "6": "MG",
    "7": "ES, RJ",
    "8": "SP",
    "9": "PR, SC",
}


def _digits(cpf):
    return re.sub(r"\D", "", str(cpf))


def check_digit(digits):
    """One check digit for a string of 9 or 10 digits."""
    n = len(digits)
    total = sum(int(d) * w for d, w in zip(digits, range(n + 1, 1, -1)))
    rest = total % 11
    return "0" if rest < 2 else str(11 - rest)


def check_digits(base):
    """The two check digits for the 9 base digits (punctuation is ignored)."""
    base = _digits(base)
    if len(base) != 9:
        raise ValueError("expected 9 base digits, got %d" % len(base))
    first = check_digit(base)
    return first + check_digit(base + first)


def is_valid(cpf):
    """True if the 11 digits are well formed: right length, not all equal, check digits match."""
    d = _digits(cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    return check_digits(d[:9]) == d[9:]


def region(cpf):
    """Fiscal region of the 9th digit, e.g. '8' -> 'SP'."""
    d = _digits(cpf)
    if len(d) < 9:
        raise ValueError("need at least 9 digits")
    return REGIONS[d[8]]


if __name__ == "__main__":
    bad = 0
    for arg in sys.argv[1:] or ["280.012.389"]:
        d = _digits(arg)
        if len(d) == 9:
            print(arg, "->", check_digits(d))
        else:
            ok = is_valid(d)
            print(arg, "valid" if ok else "invalid")
            bad += not ok
    sys.exit(1 if bad else 0)
