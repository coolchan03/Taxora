"""State entry screens added by workstream A (docs/plans/STATE_LOCAL_PLAN.md). Only that workstream edits this file.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: keys ("CODE form name") of forms built
from a third-party copy; they are labeled unverified on screen.
"""
ROWS = (
    ("AL", "Form 40NR", "al_form40nr", "compute_40nr"),
    ("AR", "AR1000NR", "ar_return", "compute_ar1000nr"),
    ("MS", "Form 80-205", "ms_form80_205", "compute_80_205"),
    ("HI", "N-15", "hi_n15", "compute_n15"),
    ("ID", "Form 43", "id_form43", "compute_id43"),
    ("CA", "Form 540NR", "ca_540nr", "compute_540nr"),
    ("LA", "Form IT-540", "la_it540", "compute_it540"), ("LA", "Form IT-540B", "la_it540", "compute_it540b"),
    ("MA", "Form 1-NR/PY", "ma_form1nr", "compute_1nrpy"),
    ("MD", "Form 505", "md_505", "compute_505"), ("MD", "Form 515", "md_505", "compute_515"),
    *(("CA", f"Form {n}", "ca_business", f"compute_form_{n.lower()}") for n in ("100", "100S", "565", "568")),
    *(("IL", f"Form IL-{n}", "il_business", f"compute_il{n.lower().replace('-', '')}") for n in ("1120", "1120-ST", "1065")),
    *(("MD", f"Form {n}", "md_business", f"compute_md{n}") for n in ("500", "510", "511")),
    *(("MA", f"Form {n}", "ma_business", f"compute_ma{n.lower()}") for n in ("355", "355S", "3")),
    *(("MN", f"Form {n}", "mn_business", f"compute_{n.lower()}") for n in ("M4", "M8", "M3")),
    *(("AL", f"Form {n}", "al_business", f"compute_al{f}") for n, f in (("20S", "20s"), ("65", "65"), ("CPT", "_cpt"), ("PPT", "_ppt"))),
    ("LA", "Form CIT-620", "la_business", "compute_la620"), ("LA", "Form IT-565", "la_business", "compute_la565"),
    *(("ID", f"Form {n}", "id_business", f"compute_id{n.lower()}") for n in ("41", "41S", "65")),
    *(("HI", f"Form N-{n}", "hi_business", f"compute_n{n}") for n in ("30", "35", "20")),
    *(("AR", n, "ar_business", f"compute_{n.lower()}") for n in ("AR1100CT", "AR1100S", "AR1050", "AR1100PET")),
    ("MT", "Form CIT", "mt_business", "compute_mt_cit"),
    ("MT", "Form PTE", "mt_business", "compute_mt_pte"),
    *(("ND", f"Form {n}", "nd_business", f"compute_nd{n}") for n in (40, 58, 60)),
    ("TX", "Form 05-158", "tx_report", "compute_tx_05_158"), ("TX", "Form 05-169", "tx_report", "compute_tx_05_169"),
    ("NC", "Form CD-405", "nc_business", "compute_cd405"), ("NC", "Form CD-401S", "nc_business", "compute_cd401s"),
)
UNVERIFIED = frozenset()
