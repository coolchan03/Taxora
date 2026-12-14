# Cameron OpenTaxEngine supplemental baseline

## Outcome

The unchanged pinned engine executed two explicitly synthetic upstream examples on 2026-12-01, finishing at 05:37:06 UTC. The observation harness exited 1 with a limited or failing result. This is a supplemental engine and example baseline; the separately running installation, CLI, wheel-build and existing-test discovery workflow has its own evidence.

Each example returned all 23 declared computed fields with finite amounts and computation provenance. This did not establish complete or correct returns: the family example's expected credit was absent, and the single example used joint-filer bracket thresholds.

No Cameron implementation was adopted into Taxora's production calculation runtime. The accompanying MIT grant remains unconfirmed in the pinned source. The exact source, dependency and result metadata are recorded in registry/cameron-smoke-20261201.json.

## Observed comparisons

| Check | Family example | Individual example |
|---|---|---|
| Exact author-comment expectations | 4 matched; 2 failed | 4 matched, limited to income and deduction fields |
| Missing expected result | line_19 expected 4,000; absent | None among those four exact fields |
| Tax after credits, line_22 | Expected 11,800; observed 14,886 | No exact tax expectation was asserted |
| Approximate refund comment | 10,200 | 1,787 |
| Observed refund | 7,114 | 4,443 |
| Observed computed tax | 14,886 | 7,557 |

Approximate refund comments have no author-defined tolerance. Their differences were recorded without inventing a passing tolerance. The raw individual-case "engine-example-smoke-passed" label covers successful execution, declared-computation completeness and four matching subtotal expectations; it is not a tax or refund correctness finding.

The [family](https://github.com/cameronehrlich/opentaxengine/blob/90035119e91513e6eae1473f47e9eb8abb2467e8/examples/sample_family_2025.yaml) and [individual](https://github.com/cameronehrlich/opentaxengine/blob/90035119e91513e6eae1473f47e9eb8abb2467e8/examples/sample_individual_2025.yaml) fixtures remain unchanged. The third example was not selected for this supplemental run.

## Filing-status finding

The individual fixture identifies a single taxpayer for 2025. Its observed formulas used first thresholds of 23,850 and 96,950, also used in the family case. The [IRS 2025 rate table](https://www.irs.gov/filing/federal-income-tax-rates-and-brackets) identifies those thresholds with joint filers; the corresponding single thresholds are 11,925 and 48,475. The observed application of joint thresholds to that single fixture is a filing-status mismatch.

The authored CLI routing selects directories from entity type and tax year but does not transfer filing-status metadata into the numeric engine inputs. Its tax-year argument also does not filter the files loaded from a selected directory.

This finding does not assert corrected final tax or refunds. Tax-table use, qualified income, the validity of deductions and credits, and full return applicability were not independently validated by the supplemental run.

## Reproducibility and preserved evidence

The source revision is 90035119e91513e6eae1473f47e9eb8abb2467e8. All 19 authored files were checked against the pinned archive before and after execution and were unchanged.

CPython 3.13.15 ran with -I -S -B. The genuine PyYAML 6.0.4 Windows CPython 3.13 wheel was checked against its [official PyPI checksum](https://pypi.org/project/PyYAML/6.0.4/), including its MIT license member. Python loaded its unchanged Python modules from the wheel ZIP; the pure-Python implementation was explicitly verified. There were no import stubs, pip installation or additional virtual environment for this run. Python's [ZIP import documentation](https://docs.python.org/3.13/library/zipimport.html) describes this mechanism.

The harness used the exact authored directory-routing function AST from the pinned CLI, then called the unchanged engine's load, input, compute and explanation methods. It recorded missing declared computations, missing provenance and nonfinite outputs separately. It also recorded the loader accepting the PDF-mapping YAML as an empty second form.

Local evidence is retained under:

~~~text
P:\AI Projects\Taxora\.artifacts\upstream\cameron-smoke-20261201T053252789489Z
~~~

The original result.json, smoke.log, wheel and executed harness remain outside published source control. Source control retains the identical observation harness and a concise sanitized result record; raw contexts, full audit traces and fixture contents are excluded.

To repeat the observation, copy scripts/cameron_engine_smoke.py unchanged into a new cameron-smoke-UTC directory directly under canonical .artifacts/upstream, naming the copy run_cameron_engine_smoke.py. Invoke the existing Python interpreter with -I -S -B -u. The harness uses exclusive evidence-file creation. Reuse the reviewed pinned source archive and extracted original source. Do not rerun in a completed evidence directory.

This result does not establish CLI execution, PDF generation, a built distributable, a pytest pass, comprehensive tax-law validation or filing authorization. Those remain separate gates.
