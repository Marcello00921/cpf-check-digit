# cpf-check-digit

How the two check digits of a Brazilian CPF (individual taxpayer number) are calculated, in a few lines of
standard-library Python, with tests and an in-browser calculator.

Live page: https://marcello00921.github.io/cpf-check-digit/

```python
>>> from cpf_check_digit import check_digits, is_valid, region
>>> check_digits("280012389")
'38'
>>> is_valid("280.012.389-" + check_digits("280012389"))
True
>>> region("280.012.389")
'PR, SC'
```

## Install

One file, Python 3.8+ and the standard library only. No clone, no pip:

```sh
curl -fsSL -O https://raw.githubusercontent.com/Marcello00921/cpf-check-digit/main/cpf_check_digit.py
python -c "from cpf_check_digit import check_digits; print(check_digits('280012389'))"
```

On Windows PowerShell type `curl.exe` instead of `curl`. The second line prints `38`.

## The rule

1. Multiply the 9 base digits by the weights 10 down to 2 and add.
2. Remainder of the sum by 11: 0 or 1 gives 0; otherwise 11 minus the remainder.
3. Repeat over the 10 digits (base + first check digit) with the weights 11 down to 2.

## The ninth digit

`region()` reads the last base digit, which tells the fiscal region of the address given at the first registration (not
where the person lives today).

## What it does not prove

A valid CPF is only well formed. It does not mean the number was issued, is active, or belongs to the person
giving it. Numbers with all digits equal pass the arithmetic and are rejected anyway.

Whether bank accounts were opened under a CPF is a different question, answered by the Central Bank's free
Registrato report, not by the check digits.

## Same idea, another number: the boleto barcode

The 44-digit barcode of a Brazilian bank slip (boleto) carries one check digit, at position 5, with a modulo-11 rule
close to the CPF one: weights 2 to 9 from right to left, repeating, over the other 43 digits; the digit is 11 minus the
remainder, and a result of 0, 10 or 11 becomes 1. The example below lands on that last case (the remainder is 0).

```python
>>> def boleto_check_digit(barcode):
...     body = barcode[:4] + barcode[5:]          # the 43 digits without position 5
...     total = sum(int(d) * (2 + i % 8) for i, d in enumerate(reversed(body)))
...     digit = 11 - total % 11
...     return 1 if digit in (0, 10, 11) else digit
>>> barcode = "00191168700000150000000001234567890123456717"   # fictitious: bank 001, BRL 150.00
>>> boleto_check_digit(barcode) == int(barcode[4])
True
>>> boleto_check_digit(barcode[:20] + "9" + barcode[21:]) == int(barcode[4])   # one digit typed wrong
False
```

## Alphanumeric CNPJ and NF-e access key

Since July 2026 a new CNPJ (company number) may contain letters, so the 44-character access key of an electronic
invoice (NF-e, NFC-e, CT-e) may too. `\d{44}` rejects those keys, and stripping non-digits silently corrupts them.
`br_nfe_key.py` is a second standalone file:

```python
>>> from br_nfe_key import cnpj_check_digits, is_valid_access_key
>>> cnpj_check_digits("12ABC34501DE")
'35'
>>> is_valid_access_key("35260712ABC34501DE3555001000000123112345678" + "7")
True
```

```sh
curl -fsSL -O https://raw.githubusercontent.com/Marcello00921/cpf-check-digit/main/br_nfe_key.py
python br_nfe_key.py "12.ABC.345/01DE-35"
```

Checker in the browser and the field layout:
https://marcello00921.github.io/cpf-check-digit/nfe-access-key.html

## Tests

```
python -m unittest discover -s tests
```

MIT license.
