"""Alphanumeric CNPJ and NF-e access key check digits, standard library only.

Since July 2026 new CNPJ registrations may carry letters in the first 12 positions, and the
44-character access key of a Brazilian electronic invoice (NF-e, NFC-e, CT-e...) carries the
issuer's CNPJ, so the key may carry letters too.

Both use modulo 11 with the value of each character taken as ord(char) - 48 ("0" is 0,
"9" is 9, "A" is 17), weights 2..9 from right to left, repeating; a remainder of 0 or 1 gives
digit 0, otherwise the digit is 11 minus the remainder.

>>> cnpj_check_digits("12ABC34501DE")   # example from the Receita Federal manual
'35'
>>> is_valid_cnpj("12.ABC.345/01DE-35")
True
>>> key = "3526" "07" "12ABC34501DE35" "55" "001" "000000123" "1" "12345678"
>>> parse_access_key(key + access_key_check_digit(key))["cnpj"]
'12ABC34501DE35'

A valid check digit does not mean the company exists or the invoice was authorized.
"""
import re
import sys

__all__ = ["cnpj_check_digits", "is_valid_cnpj", "access_key_check_digit",
           "is_valid_access_key", "parse_access_key"]

CNPJ = re.compile(r"[A-Z0-9]{12}[0-9]{2}")
# Official pattern (NT Conjunta 2025.001): letters only where the CNPJ base sits.
ACCESS_KEY = re.compile(r"[0-9]{6}[A-Z0-9]{12}[0-9]{26}")
# IBGE codes of the 26 states and the Federal District.
STATE_CODES = frozenset(
    "11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53".split())


def _mod11(chars):
    total = sum((ord(c) - 48) * (2 + i % 8) for i, c in enumerate(reversed(chars)))
    rest = total % 11
    return "0" if rest < 2 else str(11 - rest)


def _clean(value):
    """Drop punctuation and spaces only. Never strip letters: they are part of the number."""
    return re.sub(r"[\s./-]", "", str(value)).upper()


def cnpj_check_digits(base):
    """The two check digits for the 12 base characters of a CNPJ."""
    base = _clean(base)
    if not re.fullmatch(r"[A-Z0-9]{12}", base):
        raise ValueError("expected 12 letters or digits, got %r" % base)
    first = _mod11(base)
    return first + _mod11(base + first)


def is_valid_cnpj(cnpj):
    """True for a well formed numeric or alphanumeric CNPJ."""
    c = _clean(cnpj)
    if not CNPJ.fullmatch(c) or c == c[0] * 14:
        return False
    return cnpj_check_digits(c[:12]) == c[12:]


def access_key_check_digit(first43):
    """The 44th character of an access key, from the first 43."""
    k = _clean(first43)
    if len(k) != 43 or not ACCESS_KEY.fullmatch(k + "0"):
        raise ValueError("expected the first 43 characters of an access key")
    return _mod11(k)


def parse_access_key(key):
    """Split a 44-character access key into its fields; ValueError if it is not well formed.

    Accepts the "NFe" prefix used in the Id attribute of the XML. The CNPJ field of an
    individual issuer holds a CPF padded with zeros.
    """
    k = _clean(key)
    if k.startswith("NFE"):
        k = k[3:]
    if not ACCESS_KEY.fullmatch(k):
        raise ValueError("not a 44-character access key")
    if _mod11(k[:43]) != k[43]:
        raise ValueError("wrong check digit")
    if k[0:2] not in STATE_CODES:
        raise ValueError("unknown state code")
    if not "01" <= k[4:6] <= "12":
        raise ValueError("month out of range")
    return {"uf": k[0:2], "year": "20" + k[2:4], "month": k[4:6], "cnpj": k[6:20],
            "model": k[20:22], "series": k[22:25], "number": k[25:34],
            "emission_type": k[34], "code": k[35:43], "check_digit": k[43]}


def is_valid_access_key(key):
    try:
        parse_access_key(key)
    except ValueError:
        return False
    return True


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit("usage: python br_nfe_key.py <access key or CNPJ> ...")
    bad = 0
    for arg in sys.argv[1:]:
        if len(_clean(arg)) == 14:
            ok = is_valid_cnpj(arg)
            print(arg, "valid CNPJ" if ok else "invalid CNPJ")
        else:
            try:
                print(arg, parse_access_key(arg))
                ok = True
            except ValueError as exc:
                print(arg, "invalid:", exc)
                ok = False
        bad += not ok
    sys.exit(1 if bad else 0)
