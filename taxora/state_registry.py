"""Nationwide state and DC registry.

The table below lists the 2025 state workpaper packages that exist in taxora/state_*.py.
When states are active (the default; TAXORA_STATES unset or truthy), a code with a package
gets status ``built`` and active True. Louisiana keeps its older, narrower ``partial`` record.
Codes with no package (NV, NH, SD, WY) stay ``unsupported``, and every code is unsupported for
years other than 2025 and 2024. Tax year 2026 is ``blocked_source`` for every jurisdiction
(no 2026 state source or package is pinned). For 2024, Pennsylvania is a partial workpaper
from pinned official 2024 sources (taxora/state_pa_2024.py); the other jurisdictions are
``blocked_source`` (taxora.state_2024 and taxora.state_2026).
The registry never falls back to another state or year. Unknown codes are refused.

A built package is an active review workpaper, not a filing-ready return: no state return is
filing-ready and no preparer sign-off is recorded (see docs/STATE_REVIEW.md). When
TAXORA_STATES is set to an off value, every state is inactive.
"""
from taxora.diagnostics import DiagnosticError
from taxora.release_scope import STATES_ENV_VAR, states_active


class StateRegistryError(DiagnosticError):
    default_form = 'State registry'
    default_fix = 'Use a supported state or DC jurisdiction code; see the message.'
    pass

STATE_CODES = (
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA","KS","KY","LA",
    "ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
    "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV","WI","WY","DC",
)
PRIORITY = ("TX", "MS", "LA")  # MASTER_PLAN.md: prioritize TX/MS/LA, then nationwide.

_ACTIVE_ALLOWED_STATUSES = ("partial", "built")

# Explicit table of the 2025 state packages that exist in taxora/state_*.py.
_PACKAGE_MODULES = {
    "AK": ("state_ak_corporate.py",),
    "AL": ("state_al_business.py", "state_al_form20c.py", "state_al_form20c_schedules.py",
           "state_al_form20s.py", "state_al_form40.py", "state_al_form40nr.py", "state_al_form65.py",
           "state_al_tables_2025.py"),
    "AR": ("state_ar_ar1000f.py", "state_ar_business.py", "state_ar_return.py", "state_ar_schedules.py"),
    "AZ": ("state_az_140.py", "state_az_140py.py", "state_az_business.py", "state_az_credits.py"),
    "CA": ("state_ca_540.py", "state_ca_540nr.py", "state_ca_business.py", "state_ca_schedules.py",
           "state_ca_tables_2025.py"),
    "CO": ("state_co_0104.py", "state_co_business.py", "state_co_denver.py", "state_co_schedules.py"),
    "CT": ("state_ct_1040.py", "state_ct_1040nrpy.py", "state_ct_1041.py", "state_ct_business.py",
           "state_ct_schedules.py"),
    "DC": ("state_dc_business.py", "state_dc_d40.py", "state_dc_d41.py", "state_dc_schedules.py"),
    "DE": ("state_de_business.py", "state_de_pitres.py", "state_de_schedules.py"),
    "FL": ("state_fl_f1120.py", "state_fl_f1120_forms.py", "state_fl_f1120_schedules.py"),
    "GA": ("state_ga_600s_700.py", "state_ga_form500.py", "state_ga_form500_return.py", "state_ga_form501.py",
           "state_ga_form600.py", "state_ga_form600s_income.py", "state_ga_net_worth_tax.py",
           "state_ga_other_state_credit.py", "state_ga_schedule1.py", "state_ga_schedule3.py"),
    "HI": ("state_hi_business.py", "state_hi_n11.py", "state_hi_n15.py", "state_hi_schedules.py"),
    "IA": ("state_ia_1040.py", "state_ia_1041.py", "state_ia_business.py", "state_ia_schedules.py"),
    "ID": ("state_id_40.py", "state_id_business.py", "state_id_form43.py", "state_id_schedules.py"),
    "IL": ("state_il_business.py", "state_il_il1040.py", "state_il_schedules.py"),
    "IN": ("state_in_business.py", "state_in_it40.py", "state_in_schedules.py"),
    "KS": ("state_ks_business.py", "state_ks_homestead.py", "state_ks_k40.py", "state_ks_schedules.py"),
    "KY": ("state_ky_740.py", "state_ky_local.py", "state_ky_schedules.py"),
    "LA": ("state_la.py", "state_la_business.py", "state_la_credits.py", "state_la_it540.py",
           "state_la_it540_lines23_40.py"),
    "MA": ("state_ma_business.py", "state_ma_form1.py", "state_ma_form1nr.py", "state_ma_schedules.py"),
    "MD": ("state_md_502.py", "state_md_505.py", "state_md_business.py", "state_md_schedules.py"),
    "ME": ("state_me_1040me.py", "state_me_corporate.py", "state_me_schedules.py"),
    "MI": ("state_mi_1040.py", "state_mi_city.py", "state_mi_corporate.py", "state_mi_schedules.py"),
    "MN": ("state_mn_business.py", "state_mn_m1.py", "state_mn_schedules.py"),
    "MO": ("state_mo_1040.py", "state_mo_business.py", "state_mo_fiduciary.py", "state_mo_local.py",
           "state_mo_schedules.py"),
    "MS": ("state_ms.py", "state_ms_apportionment.py", "state_ms_corporate.py", "state_ms_corporate_return.py",
           "state_ms_credit_summary.py", "state_ms_entity_returns.py", "state_ms_form80_105.py",
           "state_ms_form80_205.py", "state_ms_form80_320.py", "state_ms_franchise_capital.py",
           "state_ms_income_schedule.py", "state_ms_individual_credits.py", "state_ms_loss_schedule.py",
           "state_ms_nonbusiness.py", "state_ms_pte_credit.py", "state_ms_pte_income_schedule.py",
           "state_ms_pte_return.py", "state_ms_s_franchise_schedule.py", "state_ms_use_catastrophe.py"),
    "MT": ("state_mt_business.py", "state_mt_form2.py", "state_mt_schedules.py"),
    "NC": ("state_nc_business.py", "state_nc_d400.py", "state_nc_d400_schedule_a.py", "state_nc_schedules.py"),
    "ND": ("state_nd_business.py", "state_nd_nd1.py", "state_nd_schedules.py"),
    "NE": ("state_ne_1040n.py", "state_ne_1041n.py", "state_ne_business.py", "state_ne_schedules.py"),
    "NJ": ("state_nj_1040nr.py", "state_nj_1041.py", "state_nj_cbt.py", "state_nj_nj1040.py"),
    "NM": ("state_nm_cit1.py", "state_nm_pit1.py", "state_nm_schedules.py"),
    "NY": ("state_ny_city_taxes.py", "state_ny_corporation.py", "state_ny_credits.py", "state_ny_it196.py",
           "state_ny_it201.py", "state_ny_it203.py", "state_ny_it204.py", "state_ny_it205.py",
           "state_ny_it216.py"),
    "OH": ("state_oh_business.py", "state_oh_it1040.py", "state_oh_local.py", "state_oh_local_business.py",
           "state_oh_schedules.py", "state_oh_sd100.py"),
    "OK": ("state_ok_511.py", "state_ok_business.py", "state_ok_credits.py", "state_ok_fiduciary.py",
           "state_ok_form511.py"),
    "OR": ("state_or_business.py", "state_or_form40.py", "state_or_form40np.py", "state_or_local.py",
           "state_or_schedules.py"),
    "PA": ("state_pa_business.py", "state_pa_fiduciary.py", "state_pa_local.py", "state_pa_pa40.py",
           "state_pa_schedules.py"),
    "RI": ("state_ri_1040.py", "state_ri_corporate.py", "state_ri_schedules.py"),
    "SC": ("state_sc_business.py", "state_sc_sc1040.py", "state_sc_sc1040_worksheets.py", "state_sc_sc1041.py",
           "state_sc_schedule_nr.py", "state_sc_schedules.py"),
    "TN": ("state_tn_fae170.py", "state_tn_fae170_schedules.py"),
    "TX": ("state_tx_franchise.py", "state_tx_report.py"),
    "UT": ("state_ut_schedules.py", "state_ut_tc40.py"),
    "VA": ("state_va_500_502.py", "state_va_760py.py", "state_va_form760.py", "state_va_form763.py",
           "state_va_form770.py", "state_va_schedules.py"),
    "VT": ("state_vt_corporate.py", "state_vt_in111.py", "state_vt_schedules.py"),
    "WA": ("state_wa_capital_gains.py",),
    "WI": ("state_wi_business.py", "state_wi_form1.py", "state_wi_form1npr.py", "state_wi_form2.py",
           "state_wi_schedules.py"),
    "WV": ("state_wv_business.py", "state_wv_it140.py", "state_wv_it140_worksheets.py", "state_wv_schedules.py"),
}

# No resident individual income tax return is built for these (tax year 2025). This is a note, not a support
# status. NH: official revenue.nh.gov pages seen only as web search results on 2026-12-22 (the site answers 403);
# the others are not verified against an official source in this repository.
NO_INDIVIDUAL_INCOME_TAX_2025 = {
    "AK": "No individual income tax (unverified). The corporation net income tax is a separate workpaper.",
    "NV": "No individual income tax (unverified).",
    "NH": ("The Interest and Dividends Tax is repealed for taxable periods beginning after December 31, 2024; "
           "no tax on wages (unverified)."),
    "SD": "No individual income tax (unverified).",
    "WA": "No wage income tax (unverified). The capital gains tax is calculated separately; its return is filed only online.",
    "WY": "No individual income tax (unverified).",
}


def _activation(active_switch: bool, status: str) -> dict:
    active = bool(active_switch and status in _ACTIVE_ALLOWED_STATUSES)
    if not active_switch:
        note = ("State returns are switched off. Remove TAXORA_STATES or set "
                f"{STATES_ENV_VAR}=1 to turn the 2025 state workpapers on.")
    elif active:
        note = ("2025 state workpapers are active review copies. No state return is filing-ready and no "
                "preparer sign-off is recorded (see docs/STATE_REVIEW.md).")
    else:
        note = "No 2025 state workpaper package is built for this jurisdiction; no return is produced."
    return {"active": active, "states_switch_on": bool(active_switch), "activation_note": note}


def jurisdiction_status(code: str, year: int | None = None) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    if year == 2024:
        from taxora.state_2024 import jurisdiction_status_2024
        return jurisdiction_status_2024(code)
    if year == 2026:
        from taxora.state_2026 import jurisdiction_status_2026
        return jurisdiction_status_2026(code)
    if code == "LA" and year in (None, 2025):
        info = {
            "code": code, "year": year, "status": "partial",
            "priority": True,
            "package": "taxora/state_la.py",
            "scope": ("2025 IT-540 bounded line arithmetic and reviewed R-10606 credit; "
                      "CIT-620 Schedule H corporate tax and lines 2-12 reviewed settlement"),
            "sources": ("references/state-local/US-LA/2025/IT540i-WEB-2025-Revised-7-26.pdf",
                        "references/state-local/US-LA/2025/R-10606i-1-26.pdf",
                        "references/state-local/US-LA/2025/Cit620i-2025-revised 4-10-2026 FINAL.pdf",
                        "references/state-local/US-LA/2025/Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf"),
            "return_complete": False,
            "reason": ("Partial 2025 Louisiana workpapers only; source schedules, full return "
                       "composition, desktop review, official print, and filing are incomplete."),
        }
        info.update(_activation(states_active(), info["status"]))
        return info
    if code in _PACKAGE_MODULES and year in (None, 2025):
        info = {
            "code": code, "year": year, "status": "built",
            "priority": code in PRIORITY,
            "package": f"taxora/state_{code.lower()}_*.py",
            "modules": tuple("taxora/" + name for name in _PACKAGE_MODULES[code]),
            "sources": f"data/{code.lower()}-2025-sources-sha256.json",
            "scope": "2025 state workpaper package (see docs/plans/status/ and docs/STATE_REVIEW.md)",
            "return_complete": False,
            "reason": ("2025 state workpapers are active review copies. No state return is filing-ready and "
                       "no preparer sign-off is recorded."),
        }
        if code in NO_INDIVIDUAL_INCOME_TAX_2025:
            info["individual_income_tax_note"] = NO_INDIVIDUAL_INCOME_TAX_2025[code]
        info.update(_activation(states_active(), info["status"]))
        return info
    info = {
        "code": code, "year": year,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": (f"No {year} state workpaper package exists for this jurisdiction; no return is produced."
                   if year not in (None, 2025) else
                   "No 2025 state workpaper package exists for this jurisdiction; no return is produced."),
    }
    if code in NO_INDIVIDUAL_INCOME_TAX_2025 and year in (None, 2025):
        info["individual_income_tax_note"] = NO_INDIVIDUAL_INCOME_TAX_2025[code]
    info.update(_activation(states_active(), info["status"]))
    return info


def require_jurisdiction(code: str, year: int | None = None) -> dict:
    """Return the status for a state that may be used now; refuse otherwise.

    Refuses an unknown code, a code with no 2025 package (for example a year other than 2025),
    and every state while TAXORA_STATES is set to an off value.
    """
    if year == 2024:
        from taxora.state_2024 import require_state_2024
        require_state_2024(code)
    if year == 2026:
        from taxora.state_2026 import require_state_2026
        require_state_2026(code)
    info = jurisdiction_status(code, year)
    if not info["active"]:
        if not states_active():
            raise StateRegistryError(
                f"{code} state return is not active. State returns are switched off; "
                f"remove {STATES_ENV_VAR} or set {STATES_ENV_VAR}=1 to turn the 2025 state workpapers on."
            )
        raise StateRegistryError(
            f"{code} {year if year is not None else ''} has {info['status']} status: {info['reason']}".strip()
        )
    return info


def available_states(year: int | None = None) -> tuple:
    """State codes whose 2025 packages are active for this run (empty when states are off)."""
    if year == 2026 or not states_active():
        return ()
    out = []
    for code in STATE_CODES:
        try:
            info = jurisdiction_status(code, year)
        except StateRegistryError:
            continue
        if info["active"]:
            out.append(code)
    return tuple(out)
