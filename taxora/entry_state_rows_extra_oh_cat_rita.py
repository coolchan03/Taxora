"""Ohio entry screens added for the 2025 RITA Schedule P / Worksheet R, CAT workpaper and CCA loss worksheet.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (RITA Schedule P /
Worksheet R and the CCA Schedule Y Part B use pinned official 2025 forms; the CAT workpaper uses pinned
official 2025 Ohio Department of Taxation sources and is electronic-only).
"""
ROWS = (
    ("OH", "RITA Schedule P", "oh_rita_schedules", "compute_rita_schedule_p"),
    ("OH", "RITA Worksheet R", "oh_rita_schedules", "compute_rita_worksheet_r"),
    ("OH", "CAT quarterly", "oh_cat", "compute_oh_cat"),
    ("OH", "CCA loss worksheet", "oh_cca_loss", "compute_cca_loss_worksheet"),
)
UNVERIFIED = frozenset()
