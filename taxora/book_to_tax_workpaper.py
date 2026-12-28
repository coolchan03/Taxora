"""Book-to-tax workpaper: tie a validated trial balance through tax-only adjustments to tax lines.

Input is one line-mapping proposal from ``taxora.aera_line_mapping.map_trial_balance`` and zero
or more ``taxora.tax_adjustments.TaxAdjustment`` entries. The workpaper:

- proves the book trial balance is balanced and the account balances sum to zero;
- ties the book account balances to the proposal's target totals (refuses any difference);
- applies tax-only adjustments to a copy of the account balances (the books never change);
- refuses an adjustment to an unknown account or to a non-tax bucket;
- refuses an adjusted tax line that becomes negative, because its direction is then ambiguous;
- reports each tax line with book, adjustment and tax amounts, and prints as a plain-text workpaper.

It is a review workpaper only. It never posts to a return or to Aera, and it does not compute
book-tax differences such as depreciation or the meals limit: the reviewer enters those as
tax-only adjustments with a description. No trial-balance or adjustment value is guessed.
"""
from __future__ import annotations

from decimal import Decimal, localcontext

from taxora.aera_line_mapping import PROPOSAL_SCHEMA
from taxora.balance_check import check_trial_balance
from taxora.diagnostics import refuse
from taxora.model import fingerprint
from taxora.money import amount, arithmetic_context, money
from taxora.tax_adjustments import AdjustmentError, TaxAdjustment, apply_tax_adjustments

SCHEMA = "taxora/book-to-tax-workpaper/1"
NOTES = (
    "Review workpaper only. Nothing here posts to the books or to a return. Book balances are "
    "unchanged. Tax-only adjustments need a description and a preparer check. This workpaper "
    "does not compute depreciation, the meals limit or other book-tax differences; enter those "
    "as tax-only adjustments from a reviewed source."
)


def _refuse(line: str, message: str, fix: str):
    raise refuse("Book-to-tax workpaper", line, message, fix)


def _proposal(proposal) -> dict:
    if not isinstance(proposal, dict) or proposal.get("schema") != PROPOSAL_SCHEMA:
        _refuse("Proposal", "Enter a line-mapping proposal from taxora.aera_line_mapping.map_trial_balance.",
                "Build the proposal from a validated Aera trial balance first.")
    if proposal.get("posted") is not False:
        _refuse("Proposal", "The proposal must say posted is false.",
                "Use an unposted line-mapping proposal; this workpaper refuses posted data.")
    for key in ("selected_tax_type", "form", "company_id", "tax_year", "export_id", "source_revision",
                "debits", "credits", "fingerprint"):
        if key not in proposal or proposal[key] in (None, ""):
            _refuse("Proposal", f"The proposal is missing {key}.",
                    "Rebuild the proposal with taxora.aera_line_mapping.map_trial_balance.")
    if not isinstance(proposal.get("account_mappings"), list) or not proposal["account_mappings"]:
        _refuse("Proposal", "The proposal has no account mappings.",
                "Rebuild the proposal from the validated trial balance.")
    if not isinstance(proposal.get("target_totals"), list):
        _refuse("Proposal", "The proposal has no target totals list.",
                "Rebuild the proposal from the validated trial balance.")
    return proposal


def _accounts(proposal: dict):
    accounts = {}
    for item in proposal["account_mappings"]:
        if not isinstance(item, dict):
            _refuse("Proposal", "Each account mapping must be an object.",
                    "Rebuild the proposal; one account mapping is not an object.")
        account_id = item.get("account_id")
        if not isinstance(account_id, str) or not account_id.strip():
            _refuse("Proposal", "Every account mapping needs an account_id.",
                    "Rebuild the proposal; an account has no account_id.")
        if account_id in accounts:
            _refuse("Proposal", f"Account {account_id} appears twice in the proposal.",
                    "Rebuild the proposal; duplicate account mappings are not accepted.")
        side = item.get("normal_balance")
        if side not in ("debit", "credit"):
            _refuse("Proposal", f"Account {account_id} has an unknown normal balance.",
                    "Rebuild the proposal; normal_balance must be debit or credit.")
        try:
            signed = Decimal(str(item.get("signed_balance")))
        except Exception:
            _refuse("Proposal", f"Account {account_id} has an invalid signed balance.",
                    "Rebuild the proposal; signed balances must be exact decimal strings.")
        target = item.get("target")
        if target is not None:
            if not isinstance(target, dict) or not target.get("form") or not target.get("field"):
                _refuse("Proposal", f"Account {account_id} has an invalid target line.",
                        "Rebuild the proposal; each tax account needs a form and field.")
        elif not item.get("non_tax_bucket"):
            _refuse("Proposal", f"Account {account_id} has no target and is not a non-tax bucket.",
                    "Rebuild the proposal; map the account to a tax line or a reviewed non-tax bucket.")
        accounts[account_id] = item
    return accounts


def _signed_total(accounts: dict) -> Decimal:
    with localcontext(arithmetic_context()):
        return sum((Decimal(str(item["signed_balance"])) for item in accounts.values()), Decimal("0.00"))


def _side_amount(signed: Decimal, side: str) -> Decimal:
    return signed if side == "debit" else -signed


def prepare(proposal, adjustments=()):
    """Build a book-to-tax workpaper from a line-mapping proposal and tax-only adjustments."""
    proposal = _proposal(proposal)
    accounts = _accounts(proposal)
    balance = check_trial_balance({"book trial balance": proposal["debits"]},
                                  {"book trial balance": proposal["credits"]})
    if not balance.balanced:
        _refuse("Trial balance", " ".join(balance.messages) or "The book trial balance does not balance.",
                "Correct the trial balance and rebuild the proposal.")
    with localcontext(arithmetic_context()):
        signed_total = _signed_total(accounts)
        if signed_total != Decimal("0.00"):
            _refuse("Trial balance",
                    f"The account signed balances sum to {amount(signed_total)}, not zero.",
                    "Find the account whose debit and credit do not net to zero; rebuild the proposal.")
        book_balances = {key: Decimal(str(item["signed_balance"])) for key, item in accounts.items()}

    if adjustments is None:
        adjustments = ()
    if not isinstance(adjustments, (list, tuple)):
        _refuse("Tax adjustment", "Tax adjustments must be a list of TaxAdjustment entries.",
                "Pass a list of TaxAdjustment entries.")
    clean = []
    seen = set()
    for adj in adjustments:
        if not isinstance(adj, TaxAdjustment):
            _refuse("Tax adjustment", "Each tax adjustment must be a TaxAdjustment entry.",
                    "Create adjustments with TaxAdjustment(adjustment_id, account_id, amount, description).")
        if not adj.adjustment_id or adj.adjustment_id in seen:
            _refuse("Tax adjustment", "Tax adjustment IDs must be present and unique.",
                    "Give every adjustment a unique adjustment_id.")
        seen.add(adj.adjustment_id)
        if adj.account_id not in accounts:
            _refuse("Tax adjustment", f"Adjustment {adj.adjustment_id} targets unknown account {adj.account_id}.",
                    "Use an account_id from the proposal's account mappings.")
        if accounts[adj.account_id]["target"] is None:
            _refuse("Tax adjustment",
                    f"Adjustment {adj.adjustment_id} targets non-tax bucket {adj.account_id}; it has no tax line.",
                    "Adjust only accounts that map to a tax line.")
        if not str(adj.description).strip():
            _refuse("Tax adjustment", f"Adjustment {adj.adjustment_id} needs a description.",
                    "Describe the tax basis for the adjustment.")
        try:
            clean.append((adj, money(adj.amount)))
        except ValueError as exc:
            _refuse("Tax adjustment", f"Adjustment {adj.adjustment_id} has an invalid amount: {exc}",
                    "Use an exact decimal amount with at most two cents digits.")
    try:
        tax_balances = apply_tax_adjustments(book_balances, [adj for adj, _ in clean])
    except AdjustmentError as exc:
        _refuse("Tax adjustment", str(exc), "Correct the tax adjustment named in the message.")
    except ValueError as exc:
        _refuse("Tax adjustment", f"The adjustment could not be applied: {exc}",
                "Correct the tax adjustment amount or account.")

    lines = {}
    for account_id, item in accounts.items():
        target = item.get("target")
        if target is None:
            continue
        key = (target["form"], target["field"])
        slot = lines.setdefault(key, {"form": key[0], "field": key[1], "account_ids": [],
                                      "source_split_ids": set(), "book": Decimal("0.00"),
                                      "tax": Decimal("0.00")})
        side = item["normal_balance"]
        slot["account_ids"].append(account_id)
        slot["source_split_ids"].update(item.get("source_split_ids") or [])
        slot["book"] += _side_amount(book_balances[account_id], side)
        slot["tax"] += _side_amount(tax_balances[account_id], side)

    recorded = {}
    for item in proposal["target_totals"]:
        if not isinstance(item, dict) or not item.get("form") or not item.get("field"):
            _refuse("Proposal", "A target total has no form or field.",
                    "Rebuild the proposal from the validated trial balance.")
        key = (item["form"], item["field"])
        if key in recorded:
            _refuse("Proposal", f"Target {key[0]} {key[1]} appears twice in the proposal.",
                    "Rebuild the proposal; duplicate target lines are not accepted.")
        try:
            recorded[key] = money(item.get("amount"))
        except ValueError:
            _refuse("Proposal", f"Target {key[0]} {key[1]} has an invalid amount.",
                    "Rebuild the proposal; target amounts must be exact decimal strings.")
    if set(recorded) != set(lines):
        missing = sorted(set(lines) - set(recorded))
        extra = sorted(set(recorded) - set(lines))
        _refuse("Proposal",
                f"Proposal target totals do not match its account mappings (missing {missing}, extra {extra}).",
                "Rebuild the proposal; the target totals and account mappings must agree.")
    with localcontext(arithmetic_context()):
        for key, slot in lines.items():
            if amount(slot["book"]) != amount(recorded[key]):
                _refuse("Proposal",
                        f"Book account balances give {amount(slot['book'])} for {key[0]} {key[1]}, "
                        f"but the proposal says {amount(recorded[key])}.",
                        "Rebuild the proposal; its target totals do not tie to its account mappings.")
            if slot["tax"] < 0:
                _refuse("Tax line",
                        f"Tax line {key[0]} {key[1]} becomes negative ({amount(slot['tax'])}) after adjustments.",
                        "Reduce or reverse the adjustment, or reclassify the account; this workpaper does not guess a negative line.")

    adjustment_rows = []
    with localcontext(arithmetic_context()):
        for adj, value in clean:
            item = accounts[adj.account_id]
            side = item["normal_balance"]
            before = book_balances[adj.account_id]
            after = tax_balances[adj.account_id]
            change = _side_amount(after - before, side)
            adjustment_rows.append({
                "adjustment_id": adj.adjustment_id,
                "account_id": adj.account_id,
                "account_group": item.get("account_group"),
                "form": item["target"]["form"],
                "field": item["target"]["field"],
                "description": str(adj.description).strip(),
                "book_balance": amount(before),
                "adjustment_amount": amount(value),
                "tax_balance": amount(after),
                "tax_line_change": amount(change),
                "source_split_ids": sorted(item.get("source_split_ids") or []),
            })
    adjustment_rows.sort(key=lambda row: row["adjustment_id"])

    targets = []
    with localcontext(arithmetic_context()):
        for key in sorted(lines):
            slot = lines[key]
            delta = slot["tax"] - slot["book"]
            targets.append({
                "form": slot["form"],
                "field": slot["field"],
                "book_amount": amount(slot["book"]),
                "adjustments_amount": amount(delta),
                "tax_amount": amount(slot["tax"]),
                "account_ids": sorted(slot["account_ids"]),
                "source_split_ids": sorted(slot["source_split_ids"]),
            })

    buckets = {}
    for account_id, item in accounts.items():
        if item.get("target") is not None:
            continue
        bucket = item.get("account_group")
        if not isinstance(bucket, str) or not bucket.strip():
            _refuse("Proposal", f"Non-tax account {account_id} has no account_group.",
                    "Rebuild the proposal; every non-tax account needs a reviewed bucket name.")
        slot = buckets.setdefault(bucket, {"bucket": bucket, "accounts": [], "amount": Decimal("0.00")})
        slot["accounts"].append(account_id)
        slot["amount"] += _side_amount(book_balances[account_id], item["normal_balance"])
    non_tax = [{"bucket": key, "accounts": sorted(slot["accounts"]), "book_amount": amount(slot["amount"])}
               for key, slot in sorted(buckets.items())]

    body = {
        "schema": SCHEMA,
        "status": "review_required",
        "posted": False,
        "selected_tax_type": proposal["selected_tax_type"],
        "form": proposal["form"],
        "company_id": proposal["company_id"],
        "tax_year": proposal["tax_year"],
        "export_id": proposal["export_id"],
        "source_revision": proposal["source_revision"],
        "source_proposal_fingerprint": proposal["fingerprint"],
        "book_debits": amount(money(proposal["debits"])),
        "book_credits": amount(money(proposal["credits"])),
        "target_totals": targets,
        "adjustments": adjustment_rows,
        "non_tax_buckets": non_tax,
        "diagnostics": [{
            "code": "BOOK_TO_TAX_REVIEW_REQUIRED",
            "severity": "review",
            "message": "Review the tied trial balance, tax-only adjustments and every tax line before using any amount.",
        }],
        "notes": NOTES,
    }
    return {**body, "fingerprint": fingerprint(body)}


def render(result) -> str:
    """Plain-text workpaper for review and printing. The caller still reviews every line."""
    if not isinstance(result, dict) or result.get("schema") != SCHEMA:
        _refuse("Workpaper", "Render needs a book-to-tax workpaper from prepare().",
                "Call prepare() first, then render its result.")
    out = [
        "BOOK-TO-TAX WORKPAPER (review only; not posted; not for filing)",
        f"Company: {result['company_id']}   Tax year: {result['tax_year']}   Form: {result['form']}",
        f"Export: {result['export_id']}   Source revision: {result['source_revision']}",
        f"Source proposal fingerprint: {result['source_proposal_fingerprint']}",
        f"Workpaper fingerprint: {result['fingerprint']}",
        f"Book trial balance: debits {result['book_debits']} = credits {result['book_credits']}",
        "",
        "Tax lines",
        "Form | Field | Book | Adjustments | Tax",
        "-----|-------|------|-------------|----",
    ]
    for row in result["target_totals"]:
        out.append(f"{row['form']} | {row['field']} | {row['book_amount']} | "
                   f"{row['adjustments_amount']} | {row['tax_amount']}")
    out += ["", "Tax-only adjustments (tax view only; books unchanged)"]
    if not result["adjustments"]:
        out.append("None.")
    else:
        out.append("ID | Account | Line | Book | Adjustment | Tax | Change | Description")
        out.append("---|---------|------|------|------------|-----|--------|------------")
        for row in result["adjustments"]:
            out.append(f"{row['adjustment_id']} | {row['account_id']} | {row['form']} {row['field']} | "
                       f"{row['book_balance']} | {row['adjustment_amount']} | {row['tax_balance']} | "
                       f"{row['tax_line_change']} | {row['description']}")
    out += ["", "Non-tax buckets (no tax line; no tax adjustments allowed)"]
    if not result["non_tax_buckets"]:
        out.append("None.")
    else:
        for row in result["non_tax_buckets"]:
            out.append(f"{row['bucket']}: {row['book_amount']} (accounts: {', '.join(row['accounts'])})")
    out += ["", result["notes"], ""]
    return "\n".join(out)
