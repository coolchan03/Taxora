"""Form 709 page-1 Part II tax computation: AcroForm field names by line (2025). DRAFT.

Source (read-only): references/federal/irs/2025/f709--2025.pdf, page 1 "Part II Tax Computation".
Method: the Tx widgets on page 1 between the Part II heading and line 19 were sorted top to bottom
and paired one-to-one with printed lines 1-19 in label order. The label positions were read with
pypdf text visitor (line 1 label y=434 ... line 19 label y=194). Each line has one amount widget;
lines 7 and 10 have a two-row caption but one amount box each. This is a positional draft, not a
verified field inventory: confirm against a rendered copy before any government output.
"""

PART2_LINE_TO_FIELD = {
    "1": "topmostSubform[0].Page1[0].f1_17[0]",
    "2": "topmostSubform[0].Page1[0].f1_18[0]",
    "3": "topmostSubform[0].Page1[0].f1_19[0]",
    "4": "topmostSubform[0].Page1[0].f1_20[0]",
    "5": "topmostSubform[0].Page1[0].f1_21[0]",
    "6": "topmostSubform[0].Page1[0].f1_22[0]",
    "7": "topmostSubform[0].Page1[0].f1_23[0]",
    "8": "topmostSubform[0].Page1[0].f1_24[0]",
    "9": "topmostSubform[0].Page1[0].f1_25[0]",
    "10": "topmostSubform[0].Page1[0].f1_26[0]",
    "11": "topmostSubform[0].Page1[0].f1_27[0]",
    "12": "topmostSubform[0].Page1[0].f1_28[0]",
    "13": "topmostSubform[0].Page1[0].f1_29[0]",
    "14": "topmostSubform[0].Page1[0].f1_30[0]",
    "15": "topmostSubform[0].Page1[0].f1_31[0]",
    "16": "topmostSubform[0].Page1[0].f1_32[0]",
    "17": "topmostSubform[0].Page1[0].f1_33[0]",
    "18": "topmostSubform[0].Page1[0].f1_34[0]",
    "19": "topmostSubform[0].Page1[0].f1_35[0]",
}
