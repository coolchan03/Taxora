"""Exact USD input and explicit cent rounding; never binary floating point."""
from decimal import (Decimal, Context, ROUND_HALF_UP, localcontext,
                     InvalidOperation, DivisionByZero, Overflow)
import re
from .diagnostics import refuse

_PATTERN = re.compile(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?\Z")
CENT = Decimal("0.01")

def arithmetic_context():
    """A fresh context, independent of mutable process defaults and traps."""
    return Context(prec=38, rounding=ROUND_HALF_UP, Emin=-999999, Emax=999999,
                   capitals=1, clamp=0, flags=[],
                   traps=[InvalidOperation, DivisionByZero, Overflow])

def money(value):
    if type(value) is int:
        value = str(value)
    if not isinstance(value, str) or not _PATTERN.fullmatch(value):
        raise refuse('Money', 'n/a', "Use a finite decimal string with at most two cents digits.", "Use a finite decimal string with at most two cents digits.")
    with localcontext(arithmetic_context()):
        result = Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)
        return abs(result) if result == 0 else result

def amount(value):
    with localcontext(arithmetic_context()):
        result = value.quantize(CENT, rounding=ROUND_HALF_UP)
        return format(abs(result) if result == 0 else result, ".2f")

_RATE_PATTERN = re.compile(r"(?:0(?:\.[0-9]{1,12})?|1(?:\.0{1,12})?)\Z")

def rate(value):
    """Exact nonnegative fractional rate from 0 through 1, at most 12 decimals.

    This parser does not quantize a rate to monetary cents. Rates outside this
    explicit income-tax operation contract require a separately specified rule.
    """
    if not isinstance(value, str) or not _RATE_PATTERN.fullmatch(value):
        raise refuse('Money', 'n/a', "Rate must be an exact decimal string from 0 to 1 with at most 12 fractional digits.", "Rate must be an exact decimal string from 0 to 1 with at most 12 fractional digits.")
    return Decimal(value)
