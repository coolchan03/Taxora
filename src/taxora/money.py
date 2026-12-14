"""Exact money arithmetic.

All amounts are held as :class:`decimal.Decimal` in a fixed currency. Floats are
rejected everywhere, because binary floating point cannot represent cents
exactly. Rounding is always explicit and named.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from typing import Iterable, Union

__all__ = ["Money", "MoneyError", "ROUND_HALF_UP", "ROUND_HALF_EVEN", "CENT", "DOLLAR"]

CENT = Decimal("0.01")
DOLLAR = Decimal("1")

_PRECISION = 34  # IEEE 754 decimal128 digits; far beyond any tax amount.

Number = Union["Money", Decimal, int, str]


class MoneyError(ValueError):
    """Raised for invalid amounts or mixed-currency arithmetic."""


def _to_decimal(value: object) -> Decimal:
    if isinstance(value, bool):
        raise MoneyError("booleans are not amounts")
    if isinstance(value, float):
        raise MoneyError("floats are not allowed for money; pass a str or Decimal")
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, int):
        result = Decimal(value)
    elif isinstance(value, str):
        text = value.strip().replace(",", "")
        negative = text.startswith("(") and text.endswith(")")
        if negative:
            text = "-" + text[1:-1]
        text = text.replace("$", "")
        try:
            result = Decimal(text)
        except InvalidOperation as exc:
            raise MoneyError(f"not an amount: {value!r}") from exc
    else:
        raise MoneyError(f"unsupported amount type: {type(value).__name__}")
    if not result.is_finite():
        raise MoneyError("amount must be finite")
    return result


@dataclass(frozen=True, slots=True)
class Money:
    """An exact amount of one currency.

    ``Money("12.345")`` keeps all digits; call :meth:`round_cents` or
    :meth:`round_dollars` to round explicitly (tax forms often require whole
    dollars, worksheets often require cents).
    """

    amount: Decimal
    currency: str = "USD"

    def __init__(self, amount: Number = 0, currency: str = "USD") -> None:
        if isinstance(amount, Money):
            if amount.currency != currency:
                raise MoneyError("currency mismatch")
            value = amount.amount
        else:
            value = _to_decimal(amount)
        if not (isinstance(currency, str) and len(currency) == 3 and currency.isalpha() and currency.isupper()):
            raise MoneyError(f"invalid ISO 4217 currency code: {currency!r}")
        object.__setattr__(self, "amount", value + Decimal(0))  # normalise -0
        object.__setattr__(self, "currency", currency)

    # -- construction -------------------------------------------------
    @classmethod
    def zero(cls, currency: str = "USD") -> "Money":
        return cls(0, currency)

    @classmethod
    def sum(cls, items: Iterable["Money"], currency: str = "USD") -> "Money":
        total = cls.zero(currency)
        for item in items:
            total = total + item
        return total

    # -- helpers ------------------------------------------------------
    def _coerce(self, other: object) -> "Money":
        if isinstance(other, Money):
            if other.currency != self.currency:
                raise MoneyError(f"cannot combine {self.currency} and {other.currency}")
            return other
        return Money(_to_decimal(other), self.currency)

    def _new(self, value: Decimal) -> "Money":
        return Money(value, self.currency)

    # -- arithmetic ---------------------------------------------------
    def __add__(self, other: object) -> "Money":
        return self._new(self.amount + self._coerce(other).amount)

    __radd__ = __add__

    def __sub__(self, other: object) -> "Money":
        return self._new(self.amount - self._coerce(other).amount)

    def __rsub__(self, other: object) -> "Money":
        return self._new(self._coerce(other).amount - self.amount)

    def __mul__(self, factor: object) -> "Money":
        if isinstance(factor, Money):
            raise MoneyError("cannot multiply money by money")
        with localcontext() as ctx:
            ctx.prec = _PRECISION
            return self._new(self.amount * _to_decimal(factor))

    __rmul__ = __mul__

    def __truediv__(self, divisor: object) -> "Money":
        if isinstance(divisor, Money):
            raise MoneyError("use ratio() to divide money by money")
        d = _to_decimal(divisor)
        if d == 0:
            raise MoneyError("division by zero")
        with localcontext() as ctx:
            ctx.prec = _PRECISION
            return self._new(self.amount / d)

    def ratio(self, other: "Money") -> Decimal:
        other = self._coerce(other)
        if other.amount == 0:
            raise MoneyError("division by zero")
        with localcontext() as ctx:
            ctx.prec = _PRECISION
            return self.amount / other.amount

    def __neg__(self) -> "Money":
        return self._new(-self.amount)

    def __abs__(self) -> "Money":
        return self._new(abs(self.amount))

    # -- comparison ---------------------------------------------------
    def _cmp_value(self, other: object) -> Decimal:
        return self._coerce(other).amount

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Money):
            return self.currency == other.currency and self.amount == other.amount
        return NotImplemented

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __lt__(self, other: object) -> bool:
        return self.amount < self._cmp_value(other)

    def __le__(self, other: object) -> bool:
        return self.amount <= self._cmp_value(other)

    def __gt__(self, other: object) -> bool:
        return self.amount > self._cmp_value(other)

    def __ge__(self, other: object) -> bool:
        return self.amount >= self._cmp_value(other)

    def __bool__(self) -> bool:
        return self.amount != 0

    # -- rounding -----------------------------------------------------
    def quantize(self, exp: Decimal, rounding: str = ROUND_HALF_UP) -> "Money":
        return self._new(self.amount.quantize(exp, rounding=rounding))

    def round_cents(self, rounding: str = ROUND_HALF_UP) -> "Money":
        return self.quantize(CENT, rounding)

    def round_dollars(self, rounding: str = ROUND_HALF_UP) -> "Money":
        return self.quantize(DOLLAR, rounding)

    def is_whole_cents(self) -> bool:
        return self.amount == self.amount.quantize(CENT)

    def min(self, other: object) -> "Money":
        o = self._coerce(other)
        return self if self.amount <= o.amount else o

    def max(self, other: object) -> "Money":
        o = self._coerce(other)
        return self if self.amount >= o.amount else o

    def clamp_floor_zero(self) -> "Money":
        """Return ``max(self, 0)`` — common "not less than zero" form lines."""
        return self.max(0)

    # -- serialisation ------------------------------------------------
    def to_json(self) -> dict:
        return {"amount": format(self.amount, "f"), "currency": self.currency}

    @classmethod
    def from_json(cls, data: dict) -> "Money":
        return cls(str(data["amount"]), data.get("currency", "USD"))

    def __str__(self) -> str:
        sign = "-" if self.amount < 0 else ""
        return f"{sign}{abs(self.amount):,.2f}" if self.is_whole_cents() else f"{sign}{abs(self.amount):,}"

    def __repr__(self) -> str:
        return f"Money('{format(self.amount, 'f')}', '{self.currency}')"
