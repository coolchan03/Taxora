# 2025 Schedule 8812 child/dependent credit workpapers

Ordinary full-year domestic individual cases with reviewed qualifying
dependent inventory, claimant identities, timely SSN/ITIN status and
dependent citizenship/residency, age and eligibility. No raw TIN values.
Each person appears once and has one reviewed claim classification.

Calculates Schedule 8812 Parts I and II-A/II-B, and ordinary domestic
three-or-more-child Part II-B. 2025 maximum $2,200 per qualifying child,
$500 other-dependent credit, $1,700 refundable cap; phaseout rounded
up to $1,000 increments, $2,500 earned-income floor and 15% formula.
Credit Limit Worksheet B now applies when a specified Schedule 3 credit is
claimed, Form 2555 is not filed, and at least one CTC child is claimed. It
calculates the tax available for the four Worksheet B credits, reconciles
their Schedule 3 amounts with Worksheet A, and follows the $5,100 threshold
for Worksheet B lines 7-10. Worksheet A priority amounts and applicable
Schedule 3 lines are independently reviewed inputs. Part II-B uses reviewed
ordinary FICA, half SE tax, EIC and excess Social Security credit. Additional
Medicare tax is included through Form 8959 lines 7, 13 and 22; RRTA and
territorial computations remain excluded. No combat pay, statutory
employee, special clergy, optional SE, prior disallowance or Form 8862.
Dependency, TIN timing and claim eligibility are reviewed upstream.
No child birth/death-year documentation exception handled here.

The settlement binding recomputes the prior tax/settlement envelope,
checks AGI, filer identities, regular tax plus other tax in line 18,
priority credits, nonrefundable and refundable credit lines, actual
reviewed wages and SE earnings, payroll and EIC. EIC is not calculated
by this component. Form 8959 inputs are recomputed and reconciled to the
reviewed payroll workpaper; RRTA cases are refused pending RRTA support.
Other credits and source
qualification remain reviewed. Review-only: no storage, finalization, filing or government
print. CLI targets child-credits (credits record) and
child-credits-settlement (credits, tax_settlement envelope); use the
existing --individual-workpaper route and exact digest maps.
