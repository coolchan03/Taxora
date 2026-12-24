"""Document intake: propose entries from tax documents for human review.

Nothing in this package writes to a return. ``run_intake`` returns an
``IntakeReport`` whose proposals carry status ``needs_review``.
"""
from .pipeline import IntakeReport, Proposal, run_intake
from .checks import ReturnContext

__all__ = ["IntakeReport", "Proposal", "ReturnContext", "run_intake"]
