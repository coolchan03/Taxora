# 2025 ordinary regular tax and QBI workpapers

The pinned tax_table_2025.py contains 2,062 contiguous IRS income bands and
8,248 published tax amounts extracted from the 2025 IRS Publication 1040
HTML. The complete table matches independently computed bracket midpoint
tax rounded half-up to whole dollars. The SHA of the canonical table and
retrieved HTML is retained. The runtime checks the exact table hash and
contiguity. For taxable income of $100,000 and higher use the official
Tax Computation Worksheet's multiplier and subtraction constants.

Qualified dividends / ordinary long-term gains: IRS 25-line worksheet,
ordinary income stacking, 0/15/20 percent amounts, lesser of preferential
tax and ordinary-table/worksheet tax. Schedule D reviewed line 7, 15 and
16 totals reconcile to Form 1040 line 7a; distributions-only cases
supported. No 25/28 percent special gain, Form 4952 investment-income
election, foreign income, kiddie tax, income averaging, or other method.
Schedule D transaction processing and carryforward storage remain separate.

Form 8995: separately reviewed qualified business income, REIT/PTP income
or loss, prior 199A net-loss carryforwards, 20% components and taxable-
income-minus-net-capital-gains limit. Fractional deduction cents floor.
QBI must already reflect qualified tips exclusion, attributable deductions,
and applicable upstream limits. No suspended-loss releases, cooperatives,
above-threshold 8995-A or other special cases here. The existing offline
8995-A workpaper is not yet admitted to this application. Carryout is an
unreviewed candidate, never persisted automatically.

Regular tax controls independently verify business and REIT/PTP totals,
taxable income before QBI, 1040 lines 13a, 15, 16. Composition recomputes
the prior income/deduction chain, checks exact identity, AGI, deductions,
dividends and capital totals; optional settlement recomputes the current
payment workpaper and verifies the exact income-tax amount and separate
retirement/SSA withholding record. Retirement/SSA withholding record ID:
income:retirement-and-ss: followed by the first 24 characters of the
reviewed income-chain envelope digest. Other withholding and credit
eligibility remain independently reviewed. All results are partial,
nonfilable, no actual client storage, no automatic elections.

Authorities: IRS Pub. 1040 tax table/computation worksheet, 2025 Form
1040 instructions QDCGT worksheet, 2025 Form 8995 and instructions.
