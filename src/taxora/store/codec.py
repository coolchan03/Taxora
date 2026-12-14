"""Canonical JSON encoding for stored payloads (exact money, no floats)."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from ..money import Money

__all__ = ["dumps", "loads", "CodecError"]


class CodecError(ValueError):
    pass


def _encode(obj: Any) -> Any:
    if isinstance(obj, bool) or obj is None or isinstance(obj, (int, str)):
        return obj
    if isinstance(obj, float):
        raise CodecError("floats cannot be stored; use Money or Decimal")
    if isinstance(obj, Money):
        return {"$money": format(obj.amount, "f"), "$cur": obj.currency}
    if isinstance(obj, Decimal):
        return {"$dec": format(obj, "f")}
    if isinstance(obj, dict):
        if any(not isinstance(k, str) for k in obj):
            raise CodecError("object keys must be strings")
        if any(k.startswith("$") for k in obj):
            raise CodecError("keys starting with '$' are reserved")
        return {k: _encode(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_encode(v) for v in obj]
    raise CodecError(f"cannot store {type(obj).__name__}")


def _decode(obj: Any) -> Any:
    if isinstance(obj, dict):
        if "$money" in obj:
            return Money(obj["$money"], obj.get("$cur", "USD"))
        if "$dec" in obj:
            return Decimal(obj["$dec"])
        return {k: _decode(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decode(v) for v in obj]
    return obj


def dumps(obj: Any) -> bytes:
    return json.dumps(_encode(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def loads(data: bytes) -> Any:
    def no_float(s: str):
        raise CodecError("float found in stored payload")

    return _decode(json.loads(data.decode("utf-8"), parse_float=no_float))
