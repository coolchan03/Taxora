"""Official AcroForm field names for printed fillable forms, with source hashes.

Field names were read from the AcroForm field dictionary of each PDF with pypdf.
A line maps to a field only when its position on the printed form matches
the widget rectangle (label y-coordinate versus widget /Rect). Forms or lines
without such evidence are refused.
"""

from __future__ import annotations
from taxora.diagnostics import make

class FieldMapError(ValueError):
    """Raised when a print line has no verified official field."""

    def __init__(self, message, *, line="field map"):
        self.diagnostic = make(
            "blocker", "Official field map", line, message,
            "Use a verified official field mapping or keep this line in draft output.",
        )
        super().__init__(self.diagnostic.text())

F1040_2025_SHA256 = "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982"
F990EZ_2025_SHA256 = "290b3f9018ae12837b0ffdc32a8cb7beca78917caffdaf313c85d17d4e73a27c"
F1041_2025_SHA256 = "95540fbd b580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10".replace(" ", "")
F1120S_2025_SHA256 = "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d"
F1065_2025_SHA256 = "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f"
F1120_2025_SHA256 = "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e"
F1120H_2025_SHA256 = "dffaa4d3079cc0ba14e7f50c823bf19ff9595c54c274d03ffe859c60382eab6f"
F709_2025_SHA256 = "e84d666fa09fccceaac3c5408e4b0fab8528efa8122fb528e8fbe43d2a6273dc"
F706_2025_SHA256 = "7cd9b5370e1eb29f89916a00fe4fd762b13f3244926a4d1d0818385e1415885d"

F1041_2025_LINE_FIELDS = {
    **{str(line): f"topmostSubform[0].Page1[0].f1_{field}[0]"
       for line, field in ((1, 16), ("2a", 17), (3, 20), (4, 21),
                           (5, 22), (6, 23), (7, 24), ("8", 26),
                           (9, 27), (10, 28), (11, 29), (12, 30),
                           (13, 31), (14, 32), ("15a", 33), ("15b", 34),
                           (16, 35), (17, 36), (18, 37), (19, 38),
                           (20, 39), (21, 40), (22, 41), (23, 42),
                           (24, 43), ("25a", 44), ("25b", 45), (26, 46),
                           (27, 47), (28, 48), (29, 49), ("30b", 51))},
    "2b-beneficiaries": "topmostSubform[0].Page1[0].LinesA-B[0].f1_18[0]",
    "2b-estate-or-trust": "topmostSubform[0].Page1[0].LinesA-B[0].f1_19[0]",
    "30a": "topmostSubform[0].Page1[0].f1_50[0]",
}

F1120S_2025_LINE_FIELDS = {
    line: f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in (
        ("1a", 17), ("1b", 18), ("1c", 19), ("2", 20), ("3", 21),
        ("4", 22), ("5", 23), ("6", 24), ("7", 25), ("8", 26),
        ("9", 27), ("10", 28), ("11", 29), ("12", 30), ("13", 31),
        ("14", 32), ("15", 33), ("16", 34), ("17", 35), ("18", 36),
        ("19", 37), ("20", 38), ("21", 39), ("22", 40), ("23a", 41),
        ("23b", 42), ("23c", 43), ("24a", 44), ("24b", 45), ("24c", 46),
        ("24d", 47), ("24z", 48), ("25", 49), ("26", 50), ("27", 51),
        ("28a", 52), ("28b", 53),
    )
}

F1065_2025_LINE_FIELDS = {
    line: f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in (
        ("1a", 19), ("1b", 20), ("1c", 21), ("2", 22), ("3", 23),
        ("4", 24), ("5", 25), ("6", 26), ("7", 27), ("8", 28),
        ("9", 29), ("10", 30), ("11", 31), ("12", 32), ("13", 33),
        ("14", 34), ("15", 35), ("16a", 36), ("16b", 37), ("16c", 38),
        ("17", 39), ("18", 40), ("19", 41), ("20", 42), ("21", 43),
        ("22", 44), ("23", 45), ("24", 46), ("25", 47), ("26", 48),
        ("27", 49), ("28", 50), ("29", 51), ("30", 52), ("31", 53),
        ("32a", 54),
    )
}

F1120_2025_LINE_FIELDS = {
    line: f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in (
        ("1a", 16), ("1b", 17), ("1c", 18), ("2", 19), ("3", 20),
        ("4", 21), ("5", 22), ("6", 23), ("7", 24), ("8", 25),
        ("9", 26), ("10", 27), ("11", 28), ("12", 29), ("13", 30),
        ("14", 31), ("15", 32), ("16", 33), ("17", 34), ("18", 35),
        ("19", 36), ("20", 37), ("21", 38), ("22", 39), ("23", 40),
        ("24", 41), ("25", 42), ("26", 43), ("27", 44), ("28", 45),
        ("29a", 46), ("29b", 47), ("29c", 48), ("30", 49), ("31", 50),
        ("32", 51), ("33", 52), ("34", 53), ("35", 54), ("36", 55),
    )
}

F1120H_2025_LINE_FIELDS = {
    line: f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in (
        ("B", 13), ("C", 14), ("D", 15), ("E", 16), ("1", 17),
        ("2", 18), ("3", 19), ("4", 20), ("5", 21), ("6", 22),
        ("7", 23), ("8", 24), ("9", 25), ("10", 26), ("11", 27),
        ("12", 28), ("13", 29), ("14", 30), ("15", 31), ("16", 32),
        ("17", 33), ("18", 34), ("19", 35), ("20", 36), ("21", 37),
        ("22", 38), ("23a", 39), ("23b", 40), ("23c", 41), ("23d", 42),
        ("23e", 43), ("23f", 44), ("23g", 45), ("24", 46), ("25", 47),
        ("26a", 48), ("26b", 49),
    )
}

# Official 2025 Form 709 page 1 Part II numeric tax lines.  Donor identity,
# preparer fields, and checkboxes are intentionally not inferred from widget order.
F709_2025_LINE_FIELDS = {
    str(line): f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in zip(
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, "20a"),
        range(17, 37),
    )
}

F706_2025_LINE_FIELDS = {
    line: f"topmostSubform[0].Page1[0].f1_{field}[0]"
    for line, field in zip(
        ("1", "2", "3a", "3b", "3c", "4", "5", "6", "7", "8",
         "9a", "9b", "9c", "9d", "9e", "10", "11", "12"),
        (33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50),
    )
}

F990EZ_2025_LINE_FIELDS = {
    "1": "topmostSubform[0].Page1[0].p1-t16[0]",
    "2": "topmostSubform[0].Page1[0].p1-t17[0]",
    "3": "topmostSubform[0].Page1[0].p1-t18[0]",
    "4": "topmostSubform[0].Page1[0].p1-t19[0]",
    "5a": "topmostSubform[0].Page1[0].p1-t20[0]",
    "5b": "topmostSubform[0].Page1[0].p1-t21[0]",
    "5c": "topmostSubform[0].Page1[0].p1-t22[0]",
    "6a": "topmostSubform[0].Page1[0].p1-t24[0]",
    "6b": "topmostSubform[0].Page1[0].p1-t100[0]",
    "6c": "topmostSubform[0].Page1[0].p1-t26[0]",
    "6d": "topmostSubform[0].Page1[0].p1-t101[0]",
    "7a": "topmostSubform[0].Page1[0].p1-t27[0]",
    "7b": "topmostSubform[0].Page1[0].p1-t28[0]",
    "7c": "topmostSubform[0].Page1[0].p1-t29[0]",
    "8": "topmostSubform[0].Page1[0].p1-t31[0]",
    "9": "topmostSubform[0].Page1[0].p1-t32[0]",
    "10": "topmostSubform[0].Page1[0].p1-t33[0]",
    "11": "topmostSubform[0].Page1[0].p1-t34[0]",
    "12": "topmostSubform[0].Page1[0].p1-t35[0]",
    "13": "topmostSubform[0].Page1[0].p1-t36[0]",
    "14": "topmostSubform[0].Page1[0].p1-t37[0]",
    "15": "topmostSubform[0].Page1[0].p1-t38[0]",
    "16": "topmostSubform[0].Page1[0].p1-t40[0]",
    "17": "topmostSubform[0].Page1[0].p1-t41[0]",
    "18": "topmostSubform[0].Page1[0].p1-t42[0]",
    "19": "topmostSubform[0].Page1[0].p1-t43[0]",
    "20": "topmostSubform[0].Page1[0].p1-t44[0]",
    "21": "topmostSubform[0].Page1[0].p1-t45[0]",
    "22a": "topmostSubform[0].Page2[0].p2-t346[0]",
    "22b": "topmostSubform[0].Page2[0].p2-t347[0]",
    "23a": "topmostSubform[0].Page2[0].p2-t348[0]",
    "23b": "topmostSubform[0].Page2[0].p2-t349[0]",
    "24a": "topmostSubform[0].Page2[0].p2-t351[0]",
    "24b": "topmostSubform[0].Page2[0].p2-t352[0]",
    "25a": "topmostSubform[0].Page2[0].p2-t353[0]",
    "25b": "topmostSubform[0].Page2[0].p2-t354[0]",
    "26a": "topmostSubform[0].Page2[0].p2-t356[0]",
    "26b": "topmostSubform[0].Page2[0].p2-t357[0]",
    "27a": "topmostSubform[0].Page2[0].p2-t358[0]",
    "27b": "topmostSubform[0].Page2[0].p2-t359[0]",
}

F1040_2025_FIELDS = (
    'topmostSubform[0]',
    'topmostSubform[0].Page1[0]',
    'topmostSubform[0].Page1[0].f1_01[0]',
    'topmostSubform[0].Page1[0].f1_02[0]',
    'topmostSubform[0].Page1[0].f1_03[0]',
    'topmostSubform[0].Page1[0].c1_1[0]',
    'topmostSubform[0].Page1[0].c1_2[0]',
    'topmostSubform[0].Page1[0].f1_04[0]',
    'topmostSubform[0].Page1[0].c1_3[0]',
    'topmostSubform[0].Page1[0].f1_05[0]',
    'topmostSubform[0].Page1[0].f1_06[0]',
    'topmostSubform[0].Page1[0].f1_07[0]',
    'topmostSubform[0].Page1[0].f1_08[0]',
    'topmostSubform[0].Page1[0].f1_09[0]',
    'topmostSubform[0].Page1[0].f1_10[0]',
    'topmostSubform[0].Page1[0].c1_4[0]',
    'topmostSubform[0].Page1[0].f1_11[0]',
    'topmostSubform[0].Page1[0].f1_12[0]',
    'topmostSubform[0].Page1[0].f1_13[0]',
    'topmostSubform[0].Page1[0].f1_14[0]',
    'topmostSubform[0].Page1[0].f1_15[0]',
    'topmostSubform[0].Page1[0].f1_16[0]',
    'topmostSubform[0].Page1[0].f1_17[0]',
    'topmostSubform[0].Page1[0].f1_18[0]',
    'topmostSubform[0].Page1[0].f1_19[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_20[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_21[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_22[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_23[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_24[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_25[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_26[0]',
    'topmostSubform[0].Page1[0].Address_ReadOrder[0].f1_27[0]',
    'topmostSubform[0].Page1[0].c1_5[0]',
    'topmostSubform[0].Page1[0].c1_6[0]',
    'topmostSubform[0].Page1[0].c1_7[0]',
    'topmostSubform[0].Page1[0].Checkbox_ReadOrder[0]',
    'topmostSubform[0].Page1[0].Checkbox_ReadOrder[0].c1_8[0]',
    'topmostSubform[0].Page1[0].Checkbox_ReadOrder[0].c1_8[1]',
    'topmostSubform[0].Page1[0].Checkbox_ReadOrder[0].c1_8[2]',
    'topmostSubform[0].Page1[0].Checkbox_ReadOrder[0].f1_28[0]',
    'topmostSubform[0].Page1[0].c1_8[0]',
    'topmostSubform[0].Page1[0].c1_8[1]',
    'topmostSubform[0].Page1[0].f1_29[0]',
    'topmostSubform[0].Page1[0].c1_9[0]',
    'topmostSubform[0].Page1[0].f1_30[0]',
    'topmostSubform[0].Page1[0].c1_10[0]',
    'topmostSubform[0].Page1[0].c1_10[1]',
    'topmostSubform[0].Page1[0].Dependents_ReadOrder[0]',
    'topmostSubform[0].Page1[0].Dependents_ReadOrder[0].c1_11[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row1[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row1[0].f1_31[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row1[0].f1_32[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row1[0].f1_33[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row1[0].f1_34[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row2[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row2[0].f1_35[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row2[0].f1_36[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row2[0].f1_37[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row2[0].f1_38[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row3[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row3[0].f1_39[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row3[0].f1_40[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row3[0].f1_41[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row3[0].f1_42[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row4[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row4[0].f1_43[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row4[0].f1_44[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row4[0].f1_45[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row4[0].f1_46[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent1[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent1[0].c1_12[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent1[0].c1_13[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent2[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent2[0].c1_14[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent2[0].c1_15[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent3[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent3[0].c1_16[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent3[0].c1_17[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent4[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent4[0].c1_18[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row5[0].Dependent4[0].c1_19[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent1[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent1[0].c1_20[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent1[0].c1_21[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent2[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent2[0].c1_22[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent2[0].c1_23[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent3[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent3[0].c1_24[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent3[0].c1_25[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent4[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent4[0].c1_26[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row6[0].Dependent4[0].c1_27[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent1[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent1[0].c1_28[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent1[0].c1_28[1]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent2[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent2[0].c1_29[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent2[0].c1_29[1]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent3[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent3[0].c1_30[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent3[0].c1_30[1]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent4[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent4[0].c1_31[0]',
    'topmostSubform[0].Page1[0].Table_Dependents[0].Row7[0].Dependent4[0].c1_31[1]',
    'topmostSubform[0].Page1[0].c1_32[0]',
    'topmostSubform[0].Page1[0].f1_47[0]',
    'topmostSubform[0].Page1[0].f1_48[0]',
    'topmostSubform[0].Page1[0].f1_49[0]',
    'topmostSubform[0].Page1[0].f1_50[0]',
    'topmostSubform[0].Page1[0].f1_51[0]',
    'topmostSubform[0].Page1[0].f1_52[0]',
    'topmostSubform[0].Page1[0].f1_53[0]',
    'topmostSubform[0].Page1[0].f1_54[0]',
    'topmostSubform[0].Page1[0].f1_55[0]',
    'topmostSubform[0].Page1[0].f1_56[0]',
    'topmostSubform[0].Page1[0].f1_57[0]',
    'topmostSubform[0].Page1[0].f1_58[0]',
    'topmostSubform[0].Page1[0].f1_59[0]',
    'topmostSubform[0].Page1[0].f1_60[0]',
    'topmostSubform[0].Page1[0].f1_61[0]',
    'topmostSubform[0].Page1[0].c1_33[0]',
    'topmostSubform[0].Page1[0].c1_34[0]',
    'topmostSubform[0].Page1[0].f1_62[0]',
    'topmostSubform[0].Page1[0].f1_63[0]',
    'topmostSubform[0].Page1[0].c1_35[0]',
    'topmostSubform[0].Page1[0].c1_36[0]',
    'topmostSubform[0].Page1[0].c1_37[0]',
    'topmostSubform[0].Page1[0].f1_64[0]',
    'topmostSubform[0].Page1[0].f1_65[0]',
    'topmostSubform[0].Page1[0].f1_66[0]',
    'topmostSubform[0].Page1[0].c1_38[0]',
    'topmostSubform[0].Page1[0].c1_39[0]',
    'topmostSubform[0].Page1[0].c1_40[0]',
    'topmostSubform[0].Page1[0].f1_67[0]',
    'topmostSubform[0].Page1[0].f1_68[0]',
    'topmostSubform[0].Page1[0].f1_69[0]',
    'topmostSubform[0].Page1[0].c1_41[0]',
    'topmostSubform[0].Page1[0].c1_42[0]',
    'topmostSubform[0].Page1[0].f1_70[0]',
    'topmostSubform[0].Page1[0].c1_43[0]',
    'topmostSubform[0].Page1[0].c1_44[0]',
    'topmostSubform[0].Page1[0].f1_71[0]',
    'topmostSubform[0].Page1[0].f1_72[0]',
    'topmostSubform[0].Page1[0].f1_73[0]',
    'topmostSubform[0].Page1[0].f1_74[0]',
    'topmostSubform[0].Page1[0].f1_75[0]',
    'topmostSubform[0].Page2[0]',
    'topmostSubform[0].Page2[0].f2_01[0]',
    'topmostSubform[0].Page2[0].c2_1[0]',
    'topmostSubform[0].Page2[0].c2_2[0]',
    'topmostSubform[0].Page2[0].c2_3[0]',
    'topmostSubform[0].Page2[0].c2_4[0]',
    'topmostSubform[0].Page2[0].c2_5[0]',
    'topmostSubform[0].Page2[0].c2_6[0]',
    'topmostSubform[0].Page2[0].c2_7[0]',
    'topmostSubform[0].Page2[0].c2_8[0]',
    'topmostSubform[0].Page2[0].f2_02[0]',
    'topmostSubform[0].Page2[0].f2_03[0]',
    'topmostSubform[0].Page2[0].f2_04[0]',
    'topmostSubform[0].Page2[0].f2_05[0]',
    'topmostSubform[0].Page2[0].f2_06[0]',
    'topmostSubform[0].Page2[0].c2_9[0]',
    'topmostSubform[0].Page2[0].c2_10[0]',
    'topmostSubform[0].Page2[0].c2_11[0]',
    'topmostSubform[0].Page2[0].f2_07[0]',
    'topmostSubform[0].Page2[0].f2_08[0]',
    'topmostSubform[0].Page2[0].f2_09[0]',
    'topmostSubform[0].Page2[0].f2_10[0]',
    'topmostSubform[0].Page2[0].f2_11[0]',
    'topmostSubform[0].Page2[0].f2_12[0]',
    'topmostSubform[0].Page2[0].f2_13[0]',
    'topmostSubform[0].Page2[0].f2_14[0]',
    'topmostSubform[0].Page2[0].f2_15[0]',
    'topmostSubform[0].Page2[0].f2_16[0]',
    'topmostSubform[0].Page2[0].f2_17[0]',
    'topmostSubform[0].Page2[0].f2_18[0]',
    'topmostSubform[0].Page2[0].f2_19[0]',
    'topmostSubform[0].Page2[0].f2_20[0]',
    'topmostSubform[0].Page2[0].f2_21[0]',
    'topmostSubform[0].Page2[0].SSN_ReadOrder[0]',
    'topmostSubform[0].Page2[0].SSN_ReadOrder[0].f2_22[0]',
    'topmostSubform[0].Page2[0].f2_23[0]',
    'topmostSubform[0].Page2[0].c2_12[0]',
    'topmostSubform[0].Page2[0].c2_13[0]',
    'topmostSubform[0].Page2[0].Line28_ReadOrder[0]',
    'topmostSubform[0].Page2[0].Line28_ReadOrder[0].c2_14[0]',
    'topmostSubform[0].Page2[0].f2_24[0]',
    'topmostSubform[0].Page2[0].f2_25[0]',
    'topmostSubform[0].Page2[0].f2_26[0]',
    'topmostSubform[0].Page2[0].f2_27[0]',
    'topmostSubform[0].Page2[0].f2_28[0]',
    'topmostSubform[0].Page2[0].f2_29[0]',
    'topmostSubform[0].Page2[0].f2_30[0]',
    'topmostSubform[0].Page2[0].c2_15[0]',
    'topmostSubform[0].Page2[0].f2_31[0]',
    'topmostSubform[0].Page2[0].RoutingNo[0]',
    'topmostSubform[0].Page2[0].RoutingNo[0].f2_32[0]',
    'topmostSubform[0].Page2[0].c2_16[0]',
    'topmostSubform[0].Page2[0].c2_16[1]',
    'topmostSubform[0].Page2[0].AccountNo[0]',
    'topmostSubform[0].Page2[0].AccountNo[0].f2_33[0]',
    'topmostSubform[0].Page2[0].f2_34[0]',
    'topmostSubform[0].Page2[0].f2_35[0]',
    'topmostSubform[0].Page2[0].f2_36[0]',
    'topmostSubform[0].Page2[0].c2_17[0]',
    'topmostSubform[0].Page2[0].c2_17[1]',
    'topmostSubform[0].Page2[0].f2_37[0]',
    'topmostSubform[0].Page2[0].f2_38[0]',
    'topmostSubform[0].Page2[0].f2_39[0]',
    'topmostSubform[0].Page2[0].f2_40[0]',
    'topmostSubform[0].Page2[0].f2_41[0]',
    'topmostSubform[0].Page2[0].f2_42[0]',
    'topmostSubform[0].Page2[0].f2_43[0]',
    'topmostSubform[0].Page2[0].f2_44[0]',
    'topmostSubform[0].Page2[0].f2_45[0]',
    'topmostSubform[0].Page2[0].f2_46[0]',
    'topmostSubform[0].Page2[0].f2_47[0]',
    'topmostSubform[0].Page2[0].c2_18[0]',
    'topmostSubform[0].Page2[0].f2_48[0]',
    'topmostSubform[0].Page2[0].f2_49[0]',
    'topmostSubform[0].Page2[0].f2_50[0]',
    'topmostSubform[0].Page2[0].f2_51[0]',
)

FORM_SOURCES = {
    ("1040", 2025): {
        "form": "Form 1040 (2025) U.S. Individual Income Tax Return",
        "source_file": "irs-prior/f1040--2025.pdf (copy located at scratchpad src/f1040--2025.pdf)",
        "sha256": F1040_2025_SHA256,
        "verified": True,
        "fields": F1040_2025_FIELDS,
        "line_fields": {
            "1a": "topmostSubform[0].Page1[0].f1_47[0]",
            "1z": "topmostSubform[0].Page1[0].f1_57[0]",
            "9": "topmostSubform[0].Page1[0].f1_73[0]",
        },
    },
    ("990-EZ", 2025): {
        "form": "Form 990-EZ (2025)",
        "source_file": "irs-prior/f990ez--2025.pdf",
        "sha256": F990EZ_2025_SHA256,
        "verified": True,
        "fields": tuple(F990EZ_2025_LINE_FIELDS.values()),
        "line_fields": F990EZ_2025_LINE_FIELDS,
    },
    ("1041", 2025): {
        "form": "Form 1041 (2025) U.S. Income Tax Return for Estates and Trusts",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f1041.pdf",
        "sha256": F1041_2025_SHA256,
        "verified": True,
        "fields": tuple(F1041_2025_LINE_FIELDS.values()),
        "line_fields": F1041_2025_LINE_FIELDS,
    },
    ("1120-S", 2025): {
        "form": "Form 1120-S (2025) U.S. Income Tax Return for an S Corporation",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f1120s.pdf",
        "sha256": F1120S_2025_SHA256,
        "verified": True,
        "fields": tuple(F1120S_2025_LINE_FIELDS.values()),
        "line_fields": F1120S_2025_LINE_FIELDS,
    },
    ("1065", 2025): {
        "form": "Form 1065 (2025) U.S. Return of Partnership Income",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f1065.pdf",
        "sha256": F1065_2025_SHA256,
        "verified": True,
        "fields": tuple(F1065_2025_LINE_FIELDS.values()),
        "line_fields": F1065_2025_LINE_FIELDS,
    },
    ("1120", 2025): {
        "form": "Form 1120 (2025) U.S. Corporation Income Tax Return",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f1120.pdf",
        "sha256": F1120_2025_SHA256,
        "verified": True,
        "fields": tuple(F1120_2025_LINE_FIELDS.values()),
        "line_fields": F1120_2025_LINE_FIELDS,
    },
    ("1120-H", 2025): {
        "form": "Form 1120-H (2025) U.S. Income Tax Return for Homeowners Associations",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f1120h.pdf",
        "sha256": F1120H_2025_SHA256,
        "verified": True,
        "fields": tuple(F1120H_2025_LINE_FIELDS.values()),
        "line_fields": F1120H_2025_LINE_FIELDS,
    },
    ("709", 2025): {
        "form": "Form 709 (2025) United States Gift (and Generation-Skipping Transfer) Tax Return",
        "source_file": "https://www.irs.gov/pub/irs-pdf/f709.pdf",
        "sha256": F709_2025_SHA256,
        "verified": True,
        "fields": tuple(F709_2025_LINE_FIELDS.values()),
        "line_fields": F709_2025_LINE_FIELDS,
    },
    ("706", 2025): {
        "form": "Form 706 (2025) United States Estate (and Generation-Skipping Transfer) Tax Return",
        "source_file": "https://www.irs.gov/pub/irs-prior/f706--2025.pdf",
        "sha256": F706_2025_SHA256,
        "verified": True,
        "fields": tuple(F706_2025_LINE_FIELDS.values()),
        "line_fields": F706_2025_LINE_FIELDS,
    },
}

def inventory(form: str, year: int) -> frozenset:
    source = FORM_SOURCES.get((form, year))
    if source is None:
        raise FieldMapError(f"no official field source for form {form} year {year}")
    _validate_source(form, year, source)
    return frozenset(source["fields"])


def _validate_source(form: str, year: int, source: dict) -> None:
    if not source.get("verified"):
        raise FieldMapError(f"form {form} year {year} is unverified")
    fields = source.get("fields")
    if not isinstance(fields, tuple) or not fields or any(not isinstance(name, str) or not name for name in fields):
        raise FieldMapError(f"form {form} year {year} has an invalid official field inventory")
    if len(fields) != len(set(fields)):
        raise FieldMapError(f"form {form} year {year} has duplicate official field names")
    line_fields = source.get("line_fields")
    if not isinstance(line_fields, dict):
        raise FieldMapError(f"form {form} year {year} has no verified line mapping")
    for line, name in line_fields.items():
        if not isinstance(line, str) or not line or not isinstance(name, str) or name not in fields:
            raise FieldMapError(f"form {form} year {year} has an invalid line-to-field mapping")


def field_name_for(form: str, year: int, line: str) -> str:
    """Return the official AcroForm field name for a print-model line.

    Raises FieldMapError for an unknown form/year, an unverified form, or a line
    with no verified field. Nothing is guessed.
    """
    source = FORM_SOURCES.get((form, year))
    if source is None:
        raise FieldMapError(f"no official field source for form {form} year {year}")
    _validate_source(form, year, source)
    name = source["line_fields"].get(line)
    if name is None:
        raise FieldMapError(f"line {line!r} of form {form} year {year} has no verified field", line=line)
    if name not in source["fields"]:
        raise FieldMapError(f"field {name!r} is not in the official inventory", line=line)
    return name
