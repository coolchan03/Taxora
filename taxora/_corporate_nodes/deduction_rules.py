"""Pinned 2025 deduction parameters; no year fallback."""
from pathlib import Path
import hashlib
import json
from .common import InputError, require_year, cents
from fractions import Fraction

PIN = 'a8be422b755c383d63be08960cebc6659c041abbdb98f42822b9b84dcdfbff67'


def rules(year, directory=None):
    require_year(year, (2025,))
    path = Path(directory) if directory is not None else Path(__file__).resolve().parent / 'rule_packages'
    raw = (path / 'deductions-2025.json').read_bytes()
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
