# Rebuild 2025 form arithmetic

Run from the repository root with the local references archive installed.
Set TAXORA_REFERENCES to the archive root if it is outside the default locations.

    python -m scripts.compile_forms --scan path/to/form.pdf path/to/another.pdf
    python -m scripts.compile_forms --check
    python -m pytest tests/test_compile_forms.py

The scanner emits JSON grouped by file and page. Use --page 1 to restrict
a scan. Candidate rows are arithmetic suggestions. The review list uses
keywords and cannot detect every omitted row. Rotated labels, sidebars,
multicolumn schedules and line wraps can interfere with text extraction.
Compare the rendered page and instructions before approving any rule.
A duplicate target among parsed rows is excluded on that page.

To onboard a page-one form, add its key, printed form name, independently
verified SHA-256 and reviewed targets to PROFILES. Run
python -m scripts.compile_forms --write and inspect the generated diff.
Add hand-worked examples including negative and boundary cases. Connect
the package to the form adapter only after checking input meaning, signs,
limits, attachments and cross-form references. Generated packages use
Taxora's interpreter and remain partial. No PDF scripts are executed.

The corporate adapter accepts reviewed line amounts including allowable
deductions after limits. Legacy inputs can omit the entire new group of
14 lines. Once any of those lines is supplied, all are required, including
explicit zeros. The HOA adapter checks the generated rules against existing
definitions. Line 23g remains manual because backup withholding can change
the total beyond the six printed components. No filing approval is implied.
