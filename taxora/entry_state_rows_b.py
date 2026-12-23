"""State entry screens added by workstream B (docs/plans/STATE_LOCAL_PLAN.md). Only that workstream edits this file.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: keys ("CODE form name") of forms built
from a third-party copy; they are labeled unverified on screen.
"""
ROWS = (
    ("NY", "IT-203", "ny_it203", "compute_it203"), ("NY", "IT-203-B Schedule A", "ny_it203", "allocate_wages"),
    ("NY", "IT-203-ATT", "ny_it203", "compute_it203_att"), ("NY", "IT-196", "ny_it196", "compute_it196"),
    ("NY", "IT-213", "ny_credits", "empire_state_child_credit"), ("NY", "IT-215", "ny_credits", "it215_state"),
    ("NY", "IT-215 New York City", "ny_credits", "nyc_earned_income_credit"),
    ("NY", "IT-216", "ny_it216", "compute_it216"), ("NY", "IT-360.1", "ny_city_taxes", "compute_it3601"),
    ("NY", "Y-203", "ny_city_taxes", "compute_y203"),
    ("NY", "IT-201 line 55 worksheet", "ny_city_taxes", "yonkers_resident_surcharge"),
    ("NY", "IT-201 lines 54a-54e", "ny_city_taxes", "mctmt"),
    ("NY", "CT-3", "ny_corporation", "compute_ct3"), ("NY", "CT-3-S", "ny_corporation", "compute_ct3s"),
    ("NY", "IT-204-LL", "ny_corporation", "filing_fee"), ("NY", "IT-204", "ny_it204", "compute_it204"),
    ("GA", "Form 500", "ga_form500_return", "compute_ga500"), ("GA", "IND-CR", "ga_form500_return", "compute_ind_cr"),
    ("GA", "Form 600S", "ga_600s_700", "compute_600s"), ("GA", "Form 700", "ga_600s_700", "compute_700"),
    ("VA", "Form 500", "va_500_502", "compute_va500"), ("VA", "Form 502", "va_500_502", "compute_va502"),
    ("NJ", "NJ-1040NR", "nj_1040nr", "compute_1040nr"), ("NJ", "NJ-1040NR Part II", "nj_1040nr", "allocate_wages"),
    ("NJ", "NJ-2450", "nj_nj1040", "excess_contributions"),
    ("NJ", "CBT-100", "nj_cbt", "compute_cbt100"), ("NJ", "CBT-100S", "nj_cbt", "compute_cbt100s"),
    ("CT", "CT-1120", "ct_business", "compute_ct1120"), ("CT", "CT-1065/CT-1120SI", "ct_business", "compute_ct1065"),
    ("CT", "CT-1040NR/PY", "ct_1040nrpy", "compute_ct1040nrpy"),
    ("WI", "Form 4", "wi_business", "compute_wi4"), ("WI", "Form 5S", "wi_business", "compute_wi5s"), ("WI", "Form 3", "wi_business", "compute_wi3"),
    ("WI", "Form 1NPR", "wi_form1npr", "compute_form1npr"), ("WI", "Schedule H", "wi_schedules", "compute_schedule_h"),
    ("SC", "SC1120", "sc_business", "compute_sc1120"), ("SC", "SC1120S", "sc_business", "compute_sc1120s"), ("SC", "SC1065", "sc_business", "compute_sc1065"),
    ("WA", "Capital gains tax", "wa_capital_gains", "compute_wa_capital_gains"),
    ("DC", "Form D-20", "dc_business", "compute_dc20"), ("DC", "Form D-30", "dc_business", "compute_dc30"),
    ("DC", "Form D-65", "dc_business", "compute_dc65"), ("DC", "Form D-40B", "dc_business", "compute_dc40b"),
    ("NE", "Form 1120N", "ne_business", "compute_ne1120n"), ("NE", "Form 1120-SN", "ne_business", "compute_ne1120sn"),
    ("NE", "Form 1065N", "ne_business", "compute_ne1065n"),
    ("IA", "IA 1120", "ia_business", "compute_ia1120"), ("IA", "IA 1120S", "ia_business", "compute_ia1120s"),
    ("IA", "IA 1065", "ia_business", "compute_ia1065"),
    ("SC", "SC1040 with Schedule NR", "sc_schedule_nr", "compute_sc1040_nr"),
    ("VA", "Form 763", "va_form763", "compute_763"), ("VA", "Form 760PY", "va_760py", "compute_760py"),
    ("MI", "Corporate income tax", "mi_corporate", "compute_mi_corporate"), ("ME", "Corporate income tax", "me_corporate", "compute_me_corporate"),
    ("RI", "Business corporation tax", "ri_corporate", "compute_ri_corporate"), ("VT", "Corporate income tax", "vt_corporate", "compute_vt_corporate"),
    ("AK", "Corporation net income tax", "ak_corporate", "compute_ak_corporate"),
    ("RI", "RI-1040NR", "ri_schedules", "compute_ri1040nr"), ("RI", "RI-1040NR wage days", "ri_schedules", "allocate_wages"),
    ("RI", "RI-1040NR business percentage", "ri_schedules", "allocate_business"), ("RI", "RI-1040H", "ri_schedules", "compute_ri1040h"),
)
UNVERIFIED = frozenset()  # MI, RI, VT and ME are labeled as whole states in taxora/entry_states.py
