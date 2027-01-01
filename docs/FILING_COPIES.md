# Printing a copy to mail

Every filing copy is two steps: make a stamped draft, review it, then approve that exact draft.

**In the web or Android app:** More > Filing copies (to mail) for 1040, 1065, 1120, 1120-H, Mississippi and
Louisiana; More > State returns, under the state form, for other states. No digest is typed.

**From the terminal (Windows):**

```
python -m taxora.filing_approval --form FORM input.json draft.pdf
python -m taxora.filing_approval --form FORM input.json final.pdf --reviewer "NAME" --digest DIGEST
```

`examples/1040-filing-2025-synthetic.json` is a sample 1040 input.

The first command prints the digest. If anything in the input changes, the old digest no longer works.

| FORM | What it covers |
|---|---|
| `1065`, `1120`, `1120s`, `1120h` | Federal business returns within the printer's limits |
| `1040` | Single or joint wage earners, standard deduction |
| `ms-80-105`, `la-it540` | Simple resident wage returns, with identity boxes printed |
| `state` | Any other 2025 state form with a checked print map |

## Extra entries for 1120-S

`mailing.irs_center` (Ogden, UT / Kansas City, MO / e-file), `shareholder_addresses`
(`{"SH1": {"street", "city", "state", "zip"}}`) and, when there is business income, `section_199a`
(`{"trade", "sstb", "qbi", "w2_wages", "ubia"}` for the whole corporation, split by the K-1 percentage, or
`{"none": true}`). A K-1 code that needs its own statement is refused.

## `--form state`

Input: `{"form": "IL IL-1040", "values": {"filing_status": "...", "federal_agi": "50000", "use_tax": "0", "reviewed": "1"}}`.
The entry names are the ones on that state's screen. Official blanks are read from `references/state-local/`,
or from `--blanks FOLDER`.

Taxora prints its computed amounts only. **Before mailing, fill in names, SSN or EIN, address, check boxes and
signature.** Where the official form is fillable they can be typed in a PDF reader; otherwise write them.
The command lists any figured amount that no box received. Unlike the dedicated forms above, this route does
not check that the return is complete, that attachments are included or whether interest or penalty is due.
That review is yours.
