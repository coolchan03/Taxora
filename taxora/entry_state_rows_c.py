"""State entry screens added by workstream C (docs/plans/STATE_LOCAL_PLAN.md). Only that workstream edits this file.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: keys ("CODE form name") of forms built
from a third-party copy; they are labeled unverified on screen.
"""
ROWS = (
    ("OH", "Schedule of Adjustments", "oh_schedules", "compute_adjustments"),
    ("OH", "Schedule of Business Income", "oh_schedules", "compute_business_income"),
    ("OH", "IT NRC", "oh_schedules", "compute_itnrc"),
    ("OH", "IT NRC Section III", "oh_schedules", "compute_itnrc_business"),
    ("OH", "IT RC", "oh_schedules", "compute_itrc"),
    ("OH", "SD 100", "oh_sd100", "compute_sd100"),
    ("PA", "Schedule A", "pa_schedules", "compute_schedule_a"),
    ("PA", "Schedule B", "pa_schedules", "compute_schedule_b"),
    ("PA", "Schedule D", "pa_schedules", "compute_schedule_d"),
    ("PA", "Schedule E", "pa_schedules", "compute_schedule_e"),
    ("PA", "Schedule J", "pa_schedules", "compute_schedule_j"),
    ("PA", "Schedule O", "pa_schedules", "compute_schedule_o"),
    ("PA", "Schedule SP", "pa_schedules", "compute_schedule_sp"),
    ("PA", "Schedule T", "pa_schedules", "compute_schedule_t"),
    ("PA", "Schedule UE", "pa_schedules", "compute_schedule_ue"),
)
UNVERIFIED = frozenset()
