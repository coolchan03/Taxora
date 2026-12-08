"""Bounded, read-only ingestion of externally reviewed workpaper requests.

The caller supplies a separately obtained canonical JSON SHA-256. A
matching digest demonstrates request integrity, not reviewer identity,
authorization, source correctness, return approval, or filing readiness.
No dynamic imports from request data, output persistence or client writes.
"""
from pathlib import Path
import json,re,hmac
from .individual_payroll import digest,WorkpaperError
from .diagnostics import make

LIMIT_BYTES=1024*1024
class ReviewedPackageError(ValueError):
    def __init__(self, message, *, line="reviewed request"):
        self.diagnostic = make(
            "blocker", "Reviewed package", line, message,
            "Correct the reviewed request or provide a fresh independently verified package.",
        )
        super().__init__(self.diagnostic.text())

def normalize_digest(value):
    if type(value) is not str or not re.fullmatch(r"[a-fA-F0-9]{64}",value.strip()):
        raise ReviewedPackageError("A separately reviewed 64-digit canonical JSON SHA-256 is required.")
    return value.strip().lower()

def _object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ReviewedPackageError("Duplicate JSON key in reviewed request.")
        out[k]=v
    return out

def _numeric(_):
    raise ReviewedPackageError("Non-integer JSON numeric type; monetary amounts must be decimal strings.")

def decode(raw,expected):
    expected=normalize_digest(expected)
    if type(raw) is not bytes or not raw or len(raw)>LIMIT_BYTES:
        raise ReviewedPackageError("Reviewed request is empty or exceeds the 1 MiB limit.")
    try:
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=_object,parse_float=_numeric,parse_constant=_numeric)
        if type(q) is not dict or type(q.get("tax_year")) is not int or q["tax_year"]!=2025 or type(q.get("schema")) is not str:
            raise ReviewedPackageError("Only an explicitly supported 2025 workpaper request is accepted.")
        actual=digest(q)
    except ReviewedPackageError:raise
    except (ValueError,TypeError,UnicodeError,RecursionError) as exc:
        raise ReviewedPackageError("Invalid reviewed workpaper JSON.") from exc
    if not hmac.compare_digest(actual,expected):
        raise ReviewedPackageError("Reviewed request digest does not match the separately supplied digest.")
    return q

def _dispatch(q,h):
    schema=q["schema"]
    if schema=="taxora/individual-workpaper-request/1":
        from .individual_workpapers import run
        return run(q)
    if schema=="taxora/reviewed-corporate-reconciliation/1":
        from .corporate_workpapers import calculate
    elif schema=="taxora/reviewed-corporate-return-chain/1":
        from .corporate_chain import calculate
    elif schema=="taxora/reviewed-scorp-allocation/1":
        from .scorp_allocation import calculate
    elif schema=="taxora/reviewed-shareholder-basis/1":
        from .shareholder_basis import calculate
    elif schema=="taxora/reviewed-partnership-allocation/1":
        from .partnership_workpapers import allocate as calculate
    elif schema=="taxora/reviewed-partnership-basis/1":
        from .partnership_workpapers import basis as calculate
    elif schema=="taxora/reviewed-ordinary-loss-limitations/1":
        from .loss_limitations import calculate
    elif schema=="taxora/reviewed-excess-business-loss/1":
        from .excess_business_loss import calculate
    elif schema=="taxora/reviewed-individual-nol/1":
        from .individual_nol import calculate
    elif schema=="taxora/reviewed-linked-k1/1":
        from .linked_k1 import calculate
    elif schema=="taxora/reviewed-linked-k1-basis/1":
        from .linked_basis import calculate
    elif schema=="taxora/reviewed-linked-k1-loss/1":
        from .linked_k1_loss import calculate
    elif schema=="taxora/reviewed-linked-k1-nol-chain/1":
        from .linked_k1_nol import calculate
    elif schema=="taxora/reviewed-linked-k1-income/1":
        from .linked_k1_income import calculate
    elif schema=="taxora/reviewed-linked-k1-tax/1":
        from .linked_k1_tax import calculate
    else:raise ReviewedPackageError("Unsupported reviewed workpaper request schema. Result JSON is not a request.")
    return calculate(q,h)

def _review_only(result):
    if (type(result) is not dict or type(result.get("tax_year")) is not int or result["tax_year"]!=2025
        or any(result.get(k) is not False for k in ("can_finalize","can_file","can_efile"))):
        raise ReviewedPackageError("Unexpected workpaper result or filing admission.")
    # The linked engines intentionally retain failed-stage evidence. No
    # nested result, even one not displayed, may assert filing eligibility.
    nodes=[result];seen=set()
    for node in nodes:
        if id(node) in seen:continue
        seen.add(id(node))
        for key in ("linked_loss_result","form461_result","form172_result","basis_result",
                    "loss_result","income_result","loss_nol_result","linked_income_result","individual_tax_result","tax_settlement"):
            child=node.get(key)
            if child is None:continue
            if type(child) is not dict or any(child.get(k) is not False for k in ("can_finalize","can_file","can_efile")):
                raise ReviewedPackageError("Unexpected nested workpaper filing admission.")
            nodes.append(child)

def calculate_bytes(raw,expected):
    expected=normalize_digest(expected)
    q=decode(raw,expected)
    try:
        result=_dispatch(q,expected)
    except ReviewedPackageError:raise
    except (WorkpaperError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        # Do not expose arbitrary request values, taxpayer identifiers or
        # document locations in package errors. Calculation diagnostics
        # returned by an accepted request remain inspectable.
        raise ReviewedPackageError("Reviewed request failed schema, source or calculation validation.") from exc
    _review_only(result)
    return result

def read_request_file(path):
    p=Path(path)
    try:
        if p.is_symlink() or not p.is_file():
            raise ReviewedPackageError("Select an ordinary reviewed JSON file.")
        with p.open("rb") as f:raw=f.read(LIMIT_BYTES+1)
    except ReviewedPackageError:raise
    except (OSError,ValueError) as exc:raise ReviewedPackageError("Reviewed JSON file is unavailable.") from exc
    return raw

def calculate_file(path,expected):
    expected=normalize_digest(expected)
    return calculate_bytes(read_request_file(path),expected)
