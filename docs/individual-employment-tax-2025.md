# Employment-tax workpaper (2025)
New additive runtime: taxora/individual_payroll.py. Scope, IRS references,
review guards and filing limitations are documented in the module.
Run: python -B -m unittest discover -s tests -p test_individual_payroll.py -v
CLI: python -B -m taxora.individual_payroll reviewed.json --digest REVIEW_DIGEST
All form outputs are workpaper candidates, with explicit skip metadata.
No filing, UI admission, persistence, or actual client data.
Additional Medicare withholding is a component of Form 1040 line 25c,
not the entire line. Social Security credits are individual and exclude
employer-specific overcollection. Exact-cent rate arithmetic uses half-up
rounding; the sub-cent statutory SE minimum edge fails closed.
