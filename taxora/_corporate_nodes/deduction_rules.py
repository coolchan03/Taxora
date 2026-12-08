"""Pinned 2025 deduction parameters; no year fallback."""
from pathlib import Path
import hashlib
import json
from .common import InputError, require_year, cents
from fractions import Fraction

PIN = 'b794e435ddc0a0e728d0fe461d9c453f80500e0be10ba25581a0adddb13b4189'


def rules(year, directory=None):
    require_year(year, (2025,))
    path = Path(directory) if directory is not None else Path(__file__).resolve().parent / 'rule_packages'
    # Verify canonical repository bytes; Windows checkouts may use CRLF.
    raw = (path / 'deductions-2025.json').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise InputError('Deduction rule package differs from reviewed bytes')
    return json.loads(raw)


def floor_rate(amount, rate):
    """Floor nonnegative deduction caps; all products are rational cents."""
    if type(amount) is not int or amount < 0 or Fraction(rate) < 0:
        raise InputError('Nonnegative integer-cent base and rate required')
    result = amount * Fraction(rate)
    return result.numerator // result.denominator


def loss_limit(rule, status):
    return cents(rule['capital_loss']['mfs_limit' if status == 'mfs' else 'ordinary_limit'])
