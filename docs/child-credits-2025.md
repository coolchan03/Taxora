# 2025 Schedule 8812 child/dependent credit workpapers

Ordinary full-year domestic individual cases with reviewed qualifying
dependent inventory, claimant identities, timely SSN/ITIN status and
dependent citizenship/residency, age and eligibility. No raw TIN values.
Each person appears once and has one reviewed claim classification.

Calculates Schedule 8812 Parts I and II-A/II-C, and ordinary domestic
three-or-more-child Part II-B. 2025 maximum $2,200 per qualifying child,
$500 other-dependent credit, $1,700 refundable cap; phaseout rounded
up to $1,000 increments, $2,500 earned-income floor and 15% formula.
Worksheet A admits only independently reviewed priority credits and no
Worksheet B interaction. Part II-B uses reviewed ordinary FICA, half SE
tax, EIC and excess Social Security credit; special payroll/Additional
Medicare/RRTA/territorial computations excluded. No combat pay, statutory
employee, special clergy, optional SE, prior disallowance or Form 8862.
Dependency, TIN timing and claim eligibility are reviewed upstream.
No child birth/death-year documentation exception handled here.

The settlement binding recomputes the prior tax/settlement envelope,
checks AGI, filer identities, regular tax plus other tax in line 18,
priority credits, nonrefundable and refundable credit lines, actual
reviewed wages and SE earnings, payroll and EIC. EIC is not calculated
by this component. Other credits and source qualification remain
reviewed. Review-only: no storage, finalization, filing or government
print. CLI targets child-credits (credits record) and
child-credits-settlement (credits, tax_settlement envelope); use the
existing --individual-workpaper route and exact digest maps.
