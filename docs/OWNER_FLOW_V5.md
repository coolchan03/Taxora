# Taxora linked review v5

Use synthetic data first. Run from the project root in PowerShell with the project's Python dependencies installed. Choose fresh output filenames.

~~~powershell
$env:TAXORA_STATES='1'
python -B -m taxora.review_return examples/issuer-1065.json --review-digest cc698a3bead8f5374291259d6b4f39476998c60ec773c331cdb1cdb3d3acbef3 --owner owner-a --owner-pdf partnership.pdf
python -B -m taxora.review_return examples/issuer-1120S.json --review-digest dfc940e9f5d16f9f5e66e38dbefc436dc54abdb15873c4536957d34f8f0a89e9 --owner owner-a --owner-pdf shareholder.pdf
python -B -m taxora.review_return examples/linked-owner-2025.json
~~~

## Controls to reproduce

The two issuer examples reconcile Schedule K amounts to owners. Each PDF is an internal statement limited to one owner. The JSON result can include the whole roster. Protect it accordingly. Compare the allocation digest to an independently reviewed copy. A digest checks consistency and cannot authenticate a reviewer.

The individual example embeds both allocations and the recipient inventory. Match recipient, revision, client, source and year before review. The application recalculates the allocations. It does not read the printed statements. Expected Schedule E to Schedule 1 line 5 is $132,600. Federal line 11a is $184,906.14 and line 25d is $5,000. Delaware PIT-RES lines 1, 4 and 35 are $184,906, $185,506 and $1,500. Check $37,000 of suspended loss candidates before carrying amounts forward.

## Scope

- Use explicit classification for each nonzero linked box 1, 2 or 3. Review direct rental expenses, prior losses, active participation, MAGI, basis and at-risk limits independently. The examples also exercise interest and dividends. Unsupported nonzero K-1 items can block processing. Separately review self-employment tax, QBI, foreign activity, dispositions, grouping and publicly traded partnerships.
- W-2 linking covers single filers with W-2 wages as the only wage source. Enter state sourcing, credits, reciprocity and residency separately. Inspect state results for blockers. A withholding transfer alone proves no eligibility. Local handling is limited to the supported New York City and Yonkers entries. Mississippi statement rows cover withholding only.
- Workspace.review_linked_individual reads selected saved state drafts. Callers must match supplied federal data to the open client. This method does not persist results. No new desktop controls, filing transmission or signature workflow.
- See REVIEW_LINKS_V4.md for corporate and capital rollforward examples. All linked owner examples are for 2025. The 2026 capital preview remains provisional.

## IRS references used for review

[Schedule E](https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf), [Schedule 1](https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf), [Form 8582](https://www.irs.gov/pub/irs-prior/f8582--2025.pdf), [instructions](https://www.irs.gov/pub/irs-prior/i8582--2025.pdf), [partnership K-1](https://www.irs.gov/pub/irs-prior/f1065sk1--2025.pdf), [S corporation K-1](https://www.irs.gov/pub/irs-prior/f1120ssk--2025.pdf), [W-2 instructions](https://www.irs.gov/pub/irs-prior/iw2w3--2025.pdf).
