"""State entry screens added by workstream C (docs/plans/STATE_LOCAL_PLAN.md). Only that workstream edits this file.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: keys ("CODE form name") of forms built
from a third-party copy; they are labeled unverified on screen.
"""
ROWS = (
    ("IN", "Schedule 1", "in_schedules", "compute_schedule_1"),
    ("IN", "Schedule 2", "in_schedules", "compute_schedule_2"),
    ("IN", "Schedule 3", "in_schedules", "compute_schedule_3"),
    ("IN", "Schedule 4", "in_schedules", "compute_schedule_4"),
    ("IN", "Schedule 5", "in_schedules", "compute_schedule_5"),
    ("IN", "Schedule 6", "in_schedules", "compute_schedule_6"),
    ("IN", "Schedule CT-40", "in_schedules", "compute_ct40"),
    ("IN", "Schedule IN-EIC", "in_schedules", "compute_in_eic"),
    ("IN", "Schedule CC-40", "in_schedules", "compute_cc40"),
    ("IN", "Form SC-40", "in_schedules", "compute_sc40"),
    ("IN", "Lake County credit worksheet", "in_schedules", "compute_lake_county_credit"),
    ("IN", "IT-40PNR", "in_schedules", "compute_it40pnr"),
    ("IN", "PNR Schedule A", "in_schedules", "compute_schedule_a"),
    ("IN", "PNR Schedule B", "in_schedules", "compute_schedule_b"),
    ("IN", "PNR Schedule C", "in_schedules", "compute_schedule_c"),
    ("IN", "PNR Schedule D", "in_schedules", "compute_schedule_d"),
    ("IN", "PNR Schedule E", "in_schedules", "compute_schedule_e"),
    ("IN", "PNR Schedule F", "in_schedules", "compute_schedule_f"),
    ("IN", "PNR Schedule G", "in_schedules", "compute_schedule_g"),
    ("IN", "Schedule CT-40PNR", "in_schedules", "compute_ct40pnr"),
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
