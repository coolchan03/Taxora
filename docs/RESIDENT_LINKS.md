# Resident preview for 2025

From the project root in PowerShell with project dependencies installed, run

```powershell
$env:TAXORA_STATES = '1'
python -B -m taxora.review_return examples/review-iowa-2025.json
python -B -m unittest discover -s tests -p test_resident_links.py -v
```

The JSON request contains one year's federal inputs, state_returns keyed by the existing screen name and resident_links selecting one full-year resident destination. The complete synthetic controls in examples/resident-controls-2025.json show allowed fields per tested form. They represent separate cases. Never infer residence or combine them into a single client. Use quoted amounts. Review all applicable inputs, including state adjustments and credits, before setting reviewed. A missing field may use an existing engine default.

The preview copies total income from Form 1040 line 9, AGI from 11a and taxable income from 15 only for requested inputs supported by that engine. See https://www.irs.gov/pub/irs-prior/f1040--2025.pdf. The Iowa example transfers 50000, 50000 and 34250 to inputs corresponding to 1a, 1c and 2. Line 1b is zero. Edited federal data recomputes the preview. A conflicting state control blocks the transfer. The preview does not write back into the client. Workspace.review_resident(key, federal_inputs, names) previews the same calculation with a saved 1040 state draft. Supply inputs from that client only.

Exit 0 indicates review, 1 indicates a blocked calculation and 2 indicates invalid input. Inspect all warnings even on exit 0. The 2026 federal example retains provisional rules. State packages stay disabled by default. These controls do not replace a preparer's independent check of official forms or actual client eligibility.
