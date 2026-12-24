"""2025 Form 1065: reviewed allocations and linked partner outside basis.

Only ordinary domestic calendar-year partnerships with cash transactions and
independently reviewed section 752 shares. The allocation schemas are:

* fixed (``ALLOCATION_SCHEMA``): one set of allocation units for the whole year;
  an optional ``special_allocations`` list (with SPECIAL_SCOPE) gives named K-1
  boxes their own ratios from the reviewed partnership agreement (section 704(b));
  whether they have substantial economic effect is a reviewed attestation;
  an optional ``section_704c_properties`` list (with SECTION_704C_SCOPE) applies the
  section 704(c) traditional method to contributed property (Treas. Reg. 1.704-3(b)):
  the property's tax depreciation in box 1 and any sale gain are allocated by
  ``taxora.section704c_traditional`` and the rest of each box by units; a property
  on the remedial method also gets its notional remedial items (1.704-3(d)), and one
  on the curative method shifts box 1 income to the contributor, capped by net box 1
  income (1.704-3(c)), with optional ``curative_terms`` for prior shortfalls, the
  contribution-year catch-up agreement, a reasonable-period cap and curative gain on
  a sale (1.704-3(c)(3));
* varying (``VARYING_SCHEMA``): partners' interests change during the year and
  the partners agreed in writing to the proration method with the calendar day
  convention, Treas. Reg. 1.706-4(a)(3)(iii), (c)(1)(i) and (f). With no
  interim closing the year is one segment (1.706-4(a)(3)(vi)), so each item is
  prorated by day across the reviewed interest periods (1.706-4(a)(3)(ix)).
  Extraordinary items may not be prorated (1.706-4(e)(1)). An optional
  ``extraordinary_items`` list (with the VARYING_EI_SCOPE attestations) allocates
  each listed item by the interests held on its date and prorates the rest of
  the box; an item on a day an interest varies is refused for time-of-day review.
  An optional ``special_allocations`` list (with VARYING_SPECIAL_SCOPE) gives named
  boxes each interest period's own agreed ratio, only among partners holding an
  interest in that period (section 706(d)). Optional ``section_704c_properties`` (with
  VARYING_704C_SCOPE) use the day-weighted interests as book shares; the contributor must
  hold an interest in every period;
* interim closing (``INTERIM_SCHEMA``): the default method under 1.706-4(a)(3)(iii).
  Each reviewed segment carries its own closed-books item amounts and the
  partners' units for that segment, and is allocated on its own (1.706-4(a)(3)(vii)).
  Segments end only at variations unless the partners agreed in writing to regular
  monthly or semi-monthly closings (1.706-4(d)(1)); the semi-monthly or monthly
  convention also needs that dated agreement (1.706-4(c)(3)(i), (f)), and segment
  ends must fall where the convention puts them (1.706-4(c)(1)). An optional
  ``extraordinary_items`` list (with INTERIM_EI_SCOPE) takes each listed item out of
  its segment's pool and shares it by the reviewed holdings at the time of day it
  occurred (1.706-4(e)(1)), whatever the convention. An optional ``special_allocations``
  list (with INTERIM_SPECIAL_SCOPE) gives named boxes each segment's own agreed ratio,
  only among partners holding an interest in that segment (section 706(d)). The schedule_k
record contains normalized K-1 box totals (not literal Schedule K line names). No inference of
special allocations, liability allocation rules, ownership, or tax capital.
"""
from fractions import Fraction
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate, _allocate_dividends, _date, _weights as _period_weights
from ._corporate_nodes.business import ordinary_income
from ._corporate_nodes.common import InputError

ALLOCATION_VERSION="2025.US.1065.fixed-allocation.1"
VARYING_VERSION="2025.US.1065.varying-interest-proration.1"
VARYING_SCHEMA="taxora/reviewed-partnership-varying-allocation/1"
BASIS_VERSION="2025.US.1065.linked-outside-basis.1"
ALLOCATION_SCHEMA="taxora/reviewed-partnership-allocation/1"
BASIS_SCHEMA="taxora/reviewed-partnership-basis/1"
ALLOCATION_RESULT="taxora/partnership-allocation-workpaper/1"
BASIS_RESULT="taxora/partnership-basis-workpaper/1"
SOURCES={"1065":"https://www.irs.gov/instructions/i1065",
         "partner":"https://www.irs.gov/instructions/i1065sk1",
         "basis":"https://www.irs.gov/publications/p541"}
VARYING_SOURCES={"Treas. Reg. 1.706-4":"https://www.law.cornell.edu/cfr/text/26/1.706-4"}
SCOPE=("calendar_year_domestic_reviewed","unchanged_roster_and_uniform_allocation_rights",
       "no_special_allocations_704c_743b_or_ptp","complete_k1_inventory_reviewed",
       "ordinary_tax_classifications_reviewed","cash_only_nonliquidating_transactions",
       "guaranteed_payments_currently_paid_and_deductible_on_page1",
       "section752_shares_independently_reviewed_no_direct_assumptions",
       "no_bie_ebie_depletion_or_other_special_basis_adjustments",
       "single_activity_or_reviewed_normalized_items","annual_basis_timing_appropriate")
PRO_RATA=("1","2","3","5","6a","6b","6c","7","8","9a","10","12","13A","13B","13H","18A","18B","18C")
SIGNED=frozenset(("1","2","3","8","9a","10"))
PAYMENTS=("4a","4b","19A","contribution")
DEBT=("nonrecourse","qualified_nonrecourse","recourse")
PERIODS=("opening","closing")
# Schedule K 4c remains a reviewed source control for provenance, but is checked against 4a+4b.
K_LINES=PRO_RATA+("4a","4b","4c","19A","19D")
ROOT=("schema","tax_year","client_id","return_id","revision_id","scope","ordinary",
      "page1_line23","schedule_k","owners","payments","liability_controls","contribution_control","unhandled_items")
ORDINARY_FIELDS=("gross_receipts","returns_allowances","cogs","other_ordinary_income","wages",
                 "officer_compensation","guaranteed_payments","other_deductible_expenses","tax_depreciation")
VARYING_SCOPE=tuple(x for x in SCOPE if x!="unchanged_roster_and_uniform_allocation_rights")+(
       "uniform_allocation_rights_within_each_interest_period",
       "proration_method_agreed_in_writing_1_706_4f","single_segment_no_interim_closing",
       "calendar_day_convention_applied_to_interest_periods","no_extraordinary_items_1_706_4e")
VARYING_ROOT=ROOT+("interest_periods","proration_agreement")
INTERIM_VERSION="2025.US.1065.varying-interest-interim-closing.1"
INTERIM_SCHEMA="taxora/reviewed-partnership-interim-closing-allocation/1"
INTERIM_SCOPE=tuple(x for x in SCOPE if x!="unchanged_roster_and_uniform_allocation_rights")+(
       "uniform_allocation_rights_within_each_segment",
       "segment_items_from_closed_books_1_706_4d","no_extraordinary_items_1_706_4e")
INTERIM_ROOT=ROOT+("segments","closing_agreement")
SEGMENT=("start","end","source_id","reviewed","total_units","holdings","items")
CLOSING_AGREEMENT=("source_id","agreement_date","return_due_date","reviewed","convention","regular_closings")
CONVENTIONS=("calendar_day","semi_monthly","monthly")
SPECIAL_SCOPE=tuple(x for x in SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "special_allocations_per_partnership_agreement_704b_reviewed","no_704c_743b_or_ptp_items")
SPECIAL_ALLOCATION=("allocation_id","boxes","units","agreement_source_id","reviewed")
VARYING_SPECIAL_SCOPE=tuple(x for x in VARYING_SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "special_allocations_per_partnership_agreement_704b_reviewed","no_704c_743b_or_ptp_items",
       "special_allocation_units_only_for_partners_holding_an_interest_706d")
VARYING_SPECIAL_ALLOCATION=("allocation_id","boxes","period_units","agreement_source_id","reviewed")
INTERIM_SPECIAL_SCOPE=tuple(x for x in INTERIM_SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "special_allocations_per_partnership_agreement_704b_reviewed","no_704c_743b_or_ptp_items",
       "special_allocation_units_only_for_partners_holding_an_interest_706d")
INTERIM_SPECIAL_ALLOCATION=("allocation_id","boxes","segment_units","agreement_source_id","reviewed")
SECTION_704C_SCOPE=tuple(x for x in SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "section_704c_traditional_method_per_agreement_reviewed","section_704c_properties_complete",
       "no_special_allocations_743b_or_ptp_items")
SPECIAL_704C_SCOPE=tuple(x for x in SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "special_allocations_per_partnership_agreement_704b_reviewed",
       "section_704c_traditional_method_per_agreement_reviewed","section_704c_properties_complete",
       "no_743b_or_ptp_items","section_704c_book_shares_follow_the_box_1_special_allocation")
VARYING_704C_SCOPE=tuple(x for x in VARYING_SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "section_704c_traditional_method_per_agreement_reviewed","section_704c_properties_complete",
       "no_special_allocations_743b_or_ptp_items","section_704c_book_items_prorated_by_day_like_other_items")
INTERIM_704C_SCOPE=tuple(x for x in INTERIM_SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "section_704c_traditional_method_per_agreement_reviewed","section_704c_properties_complete",
       "no_special_allocations_743b_or_ptp_items",
       "section_704c_book_and_tax_depreciation_split_by_segment_from_closed_books")
SECTION_704C_SEGMENT=("start","book_depreciation","tax_depreciation")
VARYING_SPECIAL_704C_SCOPE=tuple(x for x in VARYING_SPECIAL_SCOPE if x!="no_704c_743b_or_ptp_items")+(
       "section_704c_traditional_method_per_agreement_reviewed","section_704c_properties_complete",
       "no_743b_or_ptp_items","section_704c_book_items_prorated_by_day_like_other_items",
       "section_704c_book_shares_follow_the_box_1_special_allocation")
SECTION_704C_PROPERTY=("property_id","contributor","method","book_value_start","tax_basis_start","book_depreciation",
       "tax_depreciation","sale","gain_box","source_id","reviewed")
SECTION_704C_GAIN_BOXES=("1","9a","10")
# Optional on a curative property (Treas. Reg. 1.704-3(c)(3)): prior shortfalls, the
# contribution-year catch-up agreement, a reasonable-period cap and curative gain on a sale.
SECTION_704C_CURATIVE_TERMS=("prior_shortfall","catch_up_agreement","curative_cap","sale_gain_cures_depreciation")
EXTRAORDINARY_ITEM=("item_id","box","amount","date","category","source_id","reviewed")
INTERIM_EI_SCOPE=tuple(x for x in INTERIM_SCOPE if x!="no_extraordinary_items_1_706_4e")+(
       "extraordinary_items_complete_1_706_4e","extraordinary_item_holdings_at_time_of_day_reviewed")
INTERIM_EXTRAORDINARY_ITEM=EXTRAORDINARY_ITEM+("total_units","holdings")
# Treas. Reg. 1.706-4(e)(2)(i)-(xiii); (xiii) is a qualified conservation contribution.
EXTRAORDINARY_CATEGORIES=("i","ii","iii","iv","v","vi","vii","viii","ix","x","xi","xii","xiii")
EXTRAORDINARY_BOXES=tuple(n for n in PRO_RATA if n not in ("6a","6b"))
VARYING_EI_SCOPE=tuple(x for x in VARYING_SCOPE if x!="no_extraordinary_items_1_706_4e")+(
       "extraordinary_items_complete_1_706_4e","no_extraordinary_item_on_a_variation_day")
VARYING_EI_SPECIAL_SCOPE=tuple(x for x in VARYING_EI_SCOPE if x!="no_special_allocations_704c_743b_or_ptp")+(
       "special_allocations_per_partnership_agreement_704b_reviewed","no_704c_743b_or_ptp_items",
       "special_allocation_units_only_for_partners_holding_an_interest_706d")
AGREEMENT=("source_id","agreement_date","return_due_date","reviewed")
INTEREST_PERIOD=("start","end","source_id","reviewed","total_units","holdings")
AMOUNT=("amount","source_id","reviewed")
OWNER=("owner_id","allocation_units","agreement_source_id","reviewed","liabilities")
VARYING_OWNER=("owner_id","agreement_source_id","reviewed","liabilities")
PAYMENT=("allocation_id","source_id","date","owner_id","line","amount","reviewed")
BASIS_SCOPE=("opening_outside_basis_independently_reviewed","not_tax_capital",
             "no_partner_interest_acquisition_disposition_or_direct_assumptions",
             "prior_basis_carryins_complete","annual_basis_worksheet_timing_reviewed",
             "all_other_basis_adjustments_reviewed_absent")
BASIS_ROOT=("schema","tax_year","client_id","return_id","revision_id","issuer_id",
            "issuer_return_id","issuer_revision_id","allocation","allocation_digest","scope",
            "opening_year","opening_basis","carryins","carryin_controls")
INCOME_MAP={"1":"4a","2":"4b","3":"4c","5":"4d","6a":"4e","6c":"4f","7":"4g",
            "8":"4h","9a":"4i","10":"4j","18A":"4l","18B":"4l"}
LOSS_MAP={"1":"15a","2":"15b","3":"15c","8":"15e","9a":"15f","10":"15g",
          "12":"15i","13A":"15j","13B":"15j","13H":"15k"}
# 13A/B share worksheet line 15j but keep distinct tax categories.
CARRY_BOXES=("18C",)+tuple(LOSS_MAP)
ALL_LOSS_LINES=tuple("15"+c for c in "abcdefghijklmnopqr")
CARRY_ITEM=("item_id","box","activity_id","character_id","amount","source_id","reviewed")
# Optional current (nonliquidating) distributions of property other than money. The allocation's
# cash-only attestation is replaced by one that also covers reviewed property distributions with no
# section 737, 704(c)(1)(B), 751(b) or 731(c) consequences; the partner basis worksheet then takes
# each property at the partnership's adjusted basis, limited by section 732(a)(2).
PROPERTY_SCOPE_KEY="nonliquidating_money_or_reviewed_property_distributions_no_737_704c1b_751b_or_731c"
PROPERTY_DISTRIBUTION=("distribution_id","owner_id","date","property_id","partnership_basis",
                       "fair_market_value","source_id","reviewed")
BASIS_PROPERTY_SCOPE=BASIS_SCOPE+("money_and_deemed_liability_distributions_applied_before_property",)

def amount(v,signed=False):
    shape(v,AMOUNT);reviewed(v["reviewed"]);ident(v["source_id"])
    return cents(v["amount"],signed=signed)

def _money_map(v,keys,signed=()):
    shape(v,keys)
    return {k:amount(v[k],k in signed) for k in keys}

def _scope(v,keys):
    shape(v,keys)
    for k in keys:reviewed(v[k])

def _validate(q,schema,fields,h):
    shape(q,fields)
    if q["schema"]!=schema or type(q["tax_year"]) is not int or q["tax_year"] not in (2024,2025):
        raise guided("Form 1065", "Schema and tax year",
            "Only the reviewed 2024 and 2025 partnership scope is supported.",
            "Use the partnership schema with tax_year 2024 or 2025.")
    if type(h) is not str or digest(q)!=h:
        raise guided("Form 1065", "Source digest",
            "Reviewed partnership input digest mismatch.",
            "Recompute the digest from the reviewed input, or restore the input that matches it.")
    for k in ("client_id","return_id","revision_id"):ident(q[k])

def _control(controls,diagnostics,key,actual,record,signed=False):
    expected=amount(record,signed)
    diff=actual-expected
    controls[key]={"calculated":usd(actual),"reviewed":usd(expected),
                   "difference":usd(diff),"source_id":record["source_id"]}
    if diff:diagnostics.append({"code":"1065.CONTROL_MISMATCH","severity":"critical",
        "field":key,"difference":usd(diff),"message":"Resolve independent reviewed source mismatch."})

def _base(q,h,version,schema,controls,diags,matched):
    return {"schema":schema,"version":version,"tax_year":q["tax_year"],
            **{k:q[k] for k in ("client_id","return_id","revision_id")},
            "input_digest":h,"controls":controls,"diagnostics":diags,
            "component_reconciled":matched,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}

def _iso(v,label):
    from datetime import date
    if type(v) is not str or len(v)!=10:raise guided("Form 1065", label,
                                            label+" must be a YYYY-MM-DD date.",
                                            "Enter " + label + " as YYYY-MM-DD.")
    try:d=date.fromisoformat(v)
    except ValueError:raise guided("Form 1065", label,
                          label+" is not a valid date.",
                          "Enter " + label + " as a real calendar date.") from None
    if d.isoformat()!=v:raise guided("Form 1065", label,
                            label+" is not a valid date.",
                            "Enter " + label + " as YYYY-MM-DD.")
    return d

def _varying_weights(q,roster):
    """Day-weighted interests over the reviewed periods (calendar day convention)."""
    a=q["proration_agreement"];shape(a,AGREEMENT);reviewed(a["reviewed"]);ident(a["source_id"])
    signed=_iso(a["agreement_date"],"Proration agreement date")
    due=_iso(a["return_due_date"],"Return due date including extensions")
    if not (2026<=due.year<=2027) or signed>due:
        raise guided("Form 1065", "Proration agreement",
            "The proration agreement must be dated by the 2025 return due date, including extensions.",
            "Enter an agreement signed by the return due date, including extensions, with a matching due date.")
    periods=[]
    for p in rows(q["interest_periods"],365):
        shape(p,INTEREST_PERIOD)
        h=p["holdings"]
        if type(h) is not dict or not h or not all(type(v) is int and v>0 for v in h.values()):
            raise guided("Form 1065", "Interest periods",
                "Each interest period needs positive whole units for each partner holding an interest.",
                "Give each period positive whole units for every partner holding an interest.")
        periods.append({"start":p["start"],"end":p["end"],"source_id":p["source_id"],"reviewed":p["reviewed"],
                        "outstanding_shares":p["total_units"],"holdings":dict(h)})
    if len(periods)<2:
        raise guided("Form 1065", "Interest periods",
            "A varying-interest allocation needs at least two interest periods; use the fixed schema otherwise.",
            "Add the interest periods, or use the fixed allocation schema.")
    owners,weights,_,_,evidence=_period_weights({"owner_ids":sorted(roster),"ownership_periods":periods})
    for e in evidence:e["total_units"]=e.pop("outstanding_shares")
    return weights,evidence,{"source_id":a["source_id"],"agreement_date":signed.isoformat(),
                             "return_due_date":due.isoformat()}

def _month_end(d):
    from datetime import timedelta
    return (d+timedelta(days=1)).day==1

def _interim_segments(q,roster,k):
    """Interim closing method (Treas. Reg. 1.706-4(a)(3)(iii), (c), (d), (f)).

    Each reviewed segment carries the item amounts from its own closed books and
    the partners' units for that segment; each segment is allocated on its own.
    """
    a=q["closing_agreement"]
    if a is None:
        convention,regular,agreement="calendar_day",False,None
    else:
        shape(a,CLOSING_AGREEMENT);reviewed(a["reviewed"]);ident(a["source_id"])
        signed=_iso(a["agreement_date"],"Closing agreement date")
        due=_iso(a["return_due_date"],"Return due date including extensions")
        if not (2026<=due.year<=2027) or signed>due:
            raise guided("Form 1065", "Closing agreement",
                "The partners' agreement must be dated by the 2025 return due date, including extensions.",
                "Enter an agreement signed by the return due date, including extensions, with a matching due date.")
        convention,regular=a["convention"],a["regular_closings"]
        if convention not in CONVENTIONS or type(regular) is not bool:
            raise guided("Form 1065", "Closing agreement",
                "Closing agreement needs a calendar_day, semi_monthly or monthly convention and a true/false regular_closings.",
                "Set convention to calendar_day, semi_monthly or monthly and regular_closings to true or false.")
        if convention=="calendar_day" and not regular:
            raise guided("Form 1065", "Closing agreement",
                "The calendar day convention with closings only at variations needs no agreement; leave closing_agreement null.",
                "Set closing_agreement to null.")
        if regular and convention=="calendar_day":
            raise guided("Form 1065", "Closing agreement",
                "Regular closings are monthly or semi-monthly; choose that convention.",
                "Choose the monthly or semi_monthly convention for regular closings.")
        agreement={"source_id":a["source_id"],"agreement_date":signed.isoformat(),"return_due_date":due.isoformat(),
                   "convention":convention,"regular_closings":regular}
    segs=list(rows(q["segments"],365))
    if len(segs)<2:
        raise guided("Form 1065", "Interim closing segments",
            "An interim closing allocation needs at least two segments; use the fixed schema otherwise.",
            "Add at least two segments, or use the fixed allocation schema.")
    periods=[];totals={n:0 for n in PRO_RATA};per_segment=[];previous=None
    for p in segs:
        shape(p,SEGMENT)
        h=p["holdings"]
        if type(h) is not dict or not h or not all(type(v) is int and v>0 for v in h.values()):
            raise guided("Form 1065", "Interim closing segments",
                "Each segment needs positive whole units for each partner holding an interest.",
                "Give each segment positive whole units for every partner holding an interest.")
        if type(p["total_units"]) is not int or sum(h.values())!=p["total_units"]:
            raise guided("Form 1065", "Interim closing segments",
                "Segment units must add up to the segment's total units.",
                "Make the holdings add up to the segment's total_units.")
        end=_iso(p["end"],"Segment end")
        if end.isoformat()!="2025-12-31":
            if convention=="monthly" and not _month_end(end):
                raise guided("Form 1065", "Interim closing segments",
                    "Under the monthly convention a segment can only end on the last day of a month.",
                    "End the segment on the last day of its month, or change the convention.")
            if convention=="semi_monthly" and not (end.day==15 or _month_end(end)):
                raise guided("Form 1065", "Interim closing segments",
                    "Under the semi-monthly convention a segment can only end on the 15th or the last day of a month.",
                    "End the segment on the 15th or last day of its month, or change the convention.")
        if previous is not None and previous==h and not regular:
            raise guided("Form 1065", "Interim closing segments",
                "Without an agreement for regular closings, a segment ends only when an interest varies.",
                "Merge segments with the same holdings, or enter an agreement for regular closings.")
        previous=dict(h)
        items=_money_map(p["items"],PRO_RATA,SIGNED)
        if items["6b"]>items["6a"]:raise guided("Form 1065", "Lines 6a and 6b",
                                       "Qualified dividends exceed ordinary dividends in a segment.",
                                       "Lower the segment's box 6b to no more than box 6a.")
        for n in PRO_RATA:totals[n]+=items[n]
        weights={o:Fraction(u,p["total_units"]) for o,u in h.items()}
        per_segment.append((weights,items))
        periods.append({"start":p["start"],"end":p["end"],"source_id":p["source_id"],"reviewed":p["reviewed"],
                        "outstanding_shares":p["total_units"],"holdings":dict(h)})
    owners,day_weights,_,_,evidence=_period_weights({"owner_ids":sorted(roster),"ownership_periods":periods})
    for n in PRO_RATA:
        if totals[n]!=k[n]:
            raise guided("Form 1065", f"Schedule K box {n}",
                f"Segment amounts for box {n} do not add up to the Schedule K total.",
                "Correct the segment amounts so they add up to the Schedule K amount.")
    allocations={n:{o:0 for o in owners} for n in PRO_RATA}
    ei_evidence=[]
    if "extraordinary_items" in q:
        per_segment,ei_evidence=_interim_extraordinary(q,owners,segs,per_segment,allocations)
    box_weights,special_evidence=_special_interim(q,segs) if "special_allocations" in q else ([{}]*len(segs),[])
    for (weights,items),bw in zip(per_segment,box_weights):
        for n in PRO_RATA:
            if n in ("6a","6b"):continue
            for o,v in _allocate(items[n],bw.get(n,weights)).items():allocations[n][o]=allocations[n].get(o,0)+v
        div_o,div_q=_allocate_dividends(items["6a"],items["6b"],bw.get("6a",weights))
        for o in weights:
            allocations["6a"][o]+=div_o[o];allocations["6b"][o]+=div_q[o]
    for e,(_,items),p in zip(evidence,per_segment,segs):
        e["total_units"]=e.pop("outstanding_shares")
        e["items"]={n:usd(cents(p["items"][n]["amount"],signed=n in SIGNED)) for n in PRO_RATA}
        e["holdings"]=dict(p["holdings"])
    return allocations,day_weights,evidence,convention,agreement,ei_evidence,special_evidence

def _special_interim(q,segs):
    """Special allocations under interim closing: each segment's closed-books items in a named
    box follow that segment's own agreed ratio, only among partners holding an interest in the
    segment (section 706(d)); other boxes follow the segment's units."""
    out=[{} for _ in segs];evidence=[];seen=set();taken=set()
    for a in rows(q["special_allocations"],100):
        shape(a,INTERIM_SPECIAL_ALLOCATION);reviewed(a["reviewed"]);aid=ident(a["allocation_id"]);ident(a["agreement_source_id"])
        if aid in seen:raise guided("Form 1065", "Special allocations",
                           "Duplicate special allocation.",
                           "Use each allocation_id once.")
        seen.add(aid)
        boxes=a["boxes"]
        if type(boxes) is not list or not boxes or any(type(b) is not str or b not in PRO_RATA for b in boxes):
            raise guided("Form 1065", "Special allocations",
                "Special allocation boxes must be supported pro-rata K-1 boxes.",
                "List only supported pro-rata K-1 boxes.")
        if ("6a" in boxes)!=("6b" in boxes):
            raise guided("Form 1065", "Special allocations",
                "Ordinary and qualified dividends (6a and 6b) must share one special allocation.",
                "Put boxes 6a and 6b in the same allocation.")
        su=a["segment_units"]
        if type(su) is not list or len(su)!=len(segs):
            raise guided("Form 1065", "Special allocations",
                "Give special allocation units for each segment, in order.",
                "Supply segment_units with one entry per segment, in segment order.")
        shown=[]
        for i,(row,seg) in enumerate(zip(su,segs)):
            shape(row,("start","units"))
            if row["start"]!=seg["start"]:raise guided("Form 1065", "Special allocations",
                                              "Give special allocation units for each segment, in order.",
                                              "Match each entry's start to its segment's start, in order.")
            u=row["units"]
            if type(u) is not dict or not u or not all(type(v) is int and v>=0 for v in u.values()) or not sum(u.values()):
                raise guided("Form 1065", "Special allocations",
                    "Special allocation units must be whole nonnegative numbers.",
                    "Enter whole units of zero or more with a total above zero.")
            if set(u)-set(seg["holdings"]):
                raise guided("Form 1065", "Special allocations",
                    "A special allocation can't give a segment's items to a partner holding no interest in that segment.",
                    "Give units only to partners holding an interest in that segment.")
            total=sum(u.values());w={o:Fraction(n,total) for o,n in u.items()}
            for b in boxes:out[i][b]=w
            shown.append({"start":seg["start"],"end":seg["end"],"units":dict(u)})
        for b in boxes:
            if b in taken:raise guided("Form 1065", "Special allocations",
                              "A K-1 box can have only one special allocation.",
                              "Put each box in only one special allocation.")
            taken.add(b)
        evidence.append({"allocation_id":aid,"boxes":list(boxes),"segment_units":shown,
                         "agreement_source_id":a["agreement_source_id"]})
    if not evidence:raise guided("Form 1065", "Special allocations",
                        "List at least one special allocation or use the standard schema.",
                        "Add a special allocation, or use the standard schema.")
    return out,evidence

def _interim_extraordinary(q,owners,segs,per_segment,allocations):
    """1.706-4(e)(1) under interim closing: an extraordinary item is allocated by the
    interests held at the time of day it occurred, whatever the convention. It stays
    in its segment's closed-books amount, is taken out of that segment's pool, and is
    shared by the reviewed holdings at that moment."""
    from datetime import date
    bounds=[(date.fromisoformat(p["start"]),date.fromisoformat(p["end"])) for p in segs]
    pools=[(w,dict(items)) for w,items in per_segment];evidence=[];seen=set()
    for it in rows(q["extraordinary_items"],1000):
        shape(it,INTERIM_EXTRAORDINARY_ITEM);reviewed(it["reviewed"]);item=ident(it["item_id"]);ident(it["source_id"])
        if item in seen:raise guided("Form 1065", "Extraordinary items",
                            "Duplicate extraordinary item.",
                            "Use each item_id once.")
        seen.add(item)
        box=it["box"]
        if type(box) is not str or box not in EXTRAORDINARY_BOXES:
            raise guided("Form 1065", "Extraordinary items",
                "Extraordinary item box must be a supported pro-rata K-1 box other than dividends.",
                "Choose a supported pro-rata box other than the dividend boxes.")
        if it["category"] not in EXTRAORDINARY_CATEGORIES:
            raise guided("Form 1065", "Extraordinary items",
                "Extraordinary item category must be a Treas. Reg. 1.706-4(e)(2) paragraph, i through xiii.",
                "Enter the Treas. Reg. 1.706-4(e)(2) paragraph, i through xiii.")
        n=cents(it["amount"],signed=box in SIGNED)
        if not n:raise guided("Form 1065", "Extraordinary items",
                     "Omit a zero extraordinary item.",
                     "Remove the zero item or enter its amount.")
        d=_iso(it["date"],"Extraordinary item date")
        idx=[i for i,(a,b) in enumerate(bounds) if a<=d<=b]
        if len(idx)!=1:raise guided("Form 1065", "Extraordinary items",
                           "Extraordinary item date must fall in a segment.",
                           "Enter a date that falls inside one of the segments.")
        h=it["holdings"]
        if type(h) is not dict or not h or set(h)-set(owners) or not all(type(v) is int and v>0 for v in h.values()) \
                or type(it["total_units"]) is not int or sum(h.values())!=it["total_units"]:
            raise guided("Form 1065", "Extraordinary items",
                "An extraordinary item needs positive whole units, adding up to its total units, for the known partners holding an interest when it occurred.",
                "Give positive whole units for known partners that add up to total_units.")
        pool=pools[idx[0]][1]
        remaining=pool[box]-n
        if box not in SIGNED and remaining<0:
            raise guided("Form 1065", "Extraordinary items",
                "An extraordinary item is larger than its segment's amount for that box.",
                "Lower the item, or correct the segment amount for that box.")
        pool[box]=remaining
        for o,v in _allocate(n,{o:Fraction(u,it["total_units"]) for o,u in h.items()}).items():allocations[box][o]+=v
        evidence.append({"item_id":item,"box":box,"amount":usd(n),"date":d.isoformat(),"segment_start":segs[idx[0]]["start"],
                         "holdings":dict(h),"category":"Treas. Reg. 1.706-4(e)(2)("+it["category"]+")","source_id":it["source_id"]})
    return pools,evidence

def _extraordinary(q,owners,special_periods=None):
    """Allocate 1.706-4(e) extraordinary items by the interests held when each occurred.

    1.706-4(e)(1) shares an item by the partners' interests "in the partnership item" at that
    time, so a box under a special allocation uses that interest period's agreed ratio."""
    special_periods=special_periods or {}
    from datetime import date
    periods=[(date.fromisoformat(p["start"]),date.fromisoformat(p["end"]),p) for p in q["interest_periods"]]
    totals={n:0 for n in EXTRAORDINARY_BOXES};shares={n:{o:0 for o in owners} for n in EXTRAORDINARY_BOXES}
    evidence=[];seen=set()
    for it in rows(q["extraordinary_items"],1000):
        shape(it,EXTRAORDINARY_ITEM);reviewed(it["reviewed"]);item=ident(it["item_id"]);ident(it["source_id"])
        if item in seen:raise guided("Form 1065", "Extraordinary items",
                            "Duplicate extraordinary item.",
                            "Use each item_id once.")
        seen.add(item)
        box=it["box"]
        if type(box) is not str or box not in EXTRAORDINARY_BOXES:
            raise guided("Form 1065", "Extraordinary items",
                "Extraordinary item box must be a supported pro-rata K-1 box other than dividends.",
                "Choose a supported pro-rata box other than the dividend boxes.")
        if it["category"] not in EXTRAORDINARY_CATEGORIES:
            raise guided("Form 1065", "Extraordinary items",
                "Extraordinary item category must be a Treas. Reg. 1.706-4(e)(2) paragraph, i through xiii.",
                "Enter the Treas. Reg. 1.706-4(e)(2) paragraph, i through xiii.")
        n=cents(it["amount"],signed=box in SIGNED)
        if not n:raise guided("Form 1065", "Extraordinary items",
                     "Omit a zero extraordinary item.",
                     "Remove the zero item or enter its amount.")
        d=_iso(it["date"],"Extraordinary item date")
        match=[p for a,b,p in periods if a<=d<=b]
        if len(match)!=1:raise guided("Form 1065", "Extraordinary items",
                             "Extraordinary item date must fall in 2025.",
                             "Enter a date in 2025.")
        p=match[0]
        if d.isoformat()==p["end"] and p["end"]!="2025-12-31":
            raise guided("Form 1065", "Extraordinary items",
                "An extraordinary item on the day an interest varies depends on the time of day; review it outside this workpaper.",
                "Review the time of day of this item and figure it outside this workpaper.")
        weights={o:Fraction(u,p["total_units"]) for o,u in p["holdings"].items()}
        if box in special_periods:
            weights=special_periods[box][[x for _,_,x in periods].index(p)]
        for o,v in _allocate(n,weights).items():shares[box][o]+=v
        totals[box]+=n
        evidence.append({"item_id":item,"box":box,"amount":usd(n),"date":d.isoformat(),
                         "category":"Treas. Reg. 1.706-4(e)(2)("+it["category"]+")","source_id":it["source_id"]})
    return totals,shares,evidence

def _special(q,owners):
    """Box-level special allocations from the reviewed partnership agreement (section 704(b))."""
    out={};evidence=[];seen=set()
    for a in rows(q["special_allocations"],100):
        shape(a,SPECIAL_ALLOCATION);reviewed(a["reviewed"]);aid=ident(a["allocation_id"]);ident(a["agreement_source_id"])
        if aid in seen:raise guided("Form 1065", "Special allocations",
                           "Duplicate special allocation.",
                           "Use each allocation_id once.")
        seen.add(aid)
        boxes=a["boxes"]
        if type(boxes) is not list or not boxes or any(type(b) is not str or b not in PRO_RATA for b in boxes):
            raise guided("Form 1065", "Special allocations",
                "Special allocation boxes must be supported pro-rata K-1 boxes.",
                "List only supported pro-rata K-1 boxes.")
        if ("6a" in boxes)!=("6b" in boxes):
            raise guided("Form 1065", "Special allocations",
                "Ordinary and qualified dividends (6a and 6b) must share one special allocation.",
                "Put boxes 6a and 6b in the same allocation.")
        u=a["units"]
        if type(u) is not dict or not u or set(u)-set(owners) or not all(type(v) is int and v>=0 for v in u.values()) \
                or not sum(u.values()):
            raise guided("Form 1065", "Special allocations",
                "Special allocation units must be whole nonnegative numbers for known partners.",
                "Give whole units of zero or more to listed partners, with a total above zero.")
        total=sum(u.values());w={o:Fraction(u.get(o,0),total) for o in owners}
        for b in boxes:
            if b in out:raise guided("Form 1065", "Special allocations",
                            "A K-1 box can have only one special allocation.",
                            "Put each box in only one special allocation.")
            out[b]=w
        evidence.append({"allocation_id":aid,"boxes":list(boxes),"units":dict(u),
                         "agreement_source_id":a["agreement_source_id"]})
    if not out:raise guided("Form 1065", "Special allocations",
                   "List at least one special allocation or use the standard schema.",
                   "Add a special allocation, or use the standard schema.")
    return out,evidence

def _special_varying(q,owners,period_evidence):
    """Special allocations under the proration method: each interest period has its own
    agreed ratio, used only for partners holding an interest in that period (section
    706(d) bars allocating a period's items to someone who held no interest then)."""
    out={};evidence=[];seen=set();year=sum(e["days"] for e in period_evidence);by_period={}
    for a in rows(q["special_allocations"],100):
        shape(a,VARYING_SPECIAL_ALLOCATION);reviewed(a["reviewed"]);aid=ident(a["allocation_id"]);ident(a["agreement_source_id"])
        if aid in seen:raise guided("Form 1065", "Special allocations",
                           "Duplicate special allocation.",
                           "Use each allocation_id once.")
        seen.add(aid)
        boxes=a["boxes"]
        if type(boxes) is not list or not boxes or any(type(b) is not str or b not in PRO_RATA for b in boxes):
            raise guided("Form 1065", "Special allocations",
                "Special allocation boxes must be supported pro-rata K-1 boxes.",
                "List only supported pro-rata K-1 boxes.")
        if ("6a" in boxes)!=("6b" in boxes):
            raise guided("Form 1065", "Special allocations",
                "Ordinary and qualified dividends (6a and 6b) must share one special allocation.",
                "Put boxes 6a and 6b in the same allocation.")
        pu=a["period_units"]
        if type(pu) is not list or len(pu)!=len(period_evidence):
            raise guided("Form 1065", "Special allocations",
                "Give special allocation units for each interest period, in order.",
                "Supply period_units with one entry per interest period, in order.")
        w={o:Fraction(0) for o in owners};shown=[];each=[]
        for row,e,src in zip(pu,period_evidence,q["interest_periods"]):
            shape(row,("start","units"))
            if row["start"]!=e["start"]:raise guided("Form 1065", "Special allocations",
                                            "Give special allocation units for each interest period, in order.",
                                            "Match each entry's start to its period's start, in order.")
            u=row["units"]
            if type(u) is not dict or not u or not all(type(v) is int and v>=0 for v in u.values()) or not sum(u.values()):
                raise guided("Form 1065", "Special allocations",
                    "Special allocation units must be whole nonnegative numbers.",
                    "Enter whole units of zero or more with a total above zero.")
            if set(u)-set(src["holdings"]):
                raise guided("Form 1065", "Special allocations",
                    "A special allocation can't give a period's items to a partner holding no interest in that period.",
                    "Give units only to partners holding an interest in that period.")
            total=sum(u.values())
            for o,n in u.items():w[o]+=Fraction(n*e["days"],total*year)
            each.append({o:Fraction(n,total) for o,n in u.items()})
            shown.append({"start":e["start"],"end":e["end"],"units":dict(u)})
        for b in boxes:
            if b in out:raise guided("Form 1065", "Special allocations",
                            "A K-1 box can have only one special allocation.",
                            "Put each box in only one special allocation.")
            out[b]=w;by_period[b]=each
        evidence.append({"allocation_id":aid,"boxes":list(boxes),"period_units":shown,
                         "agreement_source_id":a["agreement_source_id"]})
    if not out:raise guided("Form 1065", "Special allocations",
                   "List at least one special allocation or use the standard schema.",
                   "Add a special allocation, or use the standard schema.")
    return out,evidence,by_period

def _section_704c(q,owners,units,page1_tax_depreciation,box1=0,special_units=None):
    """Traditional-method 704(c) adjustments, as per-box deltas from a pure units allocation.

    Each property's tax depreciation is part of Schedule K box 1 and any sale gain is
    part of its reviewed gain box. Those amounts are taken out of the box, the rest is
    shared by units, and the property amounts are added back by
    taxora.section704c_traditional (Treas. Reg. 1.704-3(b)).
    """
    from .section704c_traditional import traditional_year
    special_units=special_units or {}
    # Book depreciation is a box 1 item, so when box 1 is specially allocated the partners'
    # book shares (the ceiling rule's yardstick) follow that agreed ratio (1.704-3(b)(1)).
    book_units={o:special_units["1"].get(o,0) for o in owners} if "1" in special_units else dict(units)
    pool={};shares={};evidence=[];seen=set();dep_total=0
    def add(box,total,per):
        pool[box]=pool.get(box,0)+total
        row=shares.setdefault(box,{o:0 for o in owners})
        for o,v in per.items():row[o]+=int(v*100)
    for it in rows(q["section_704c_properties"],100):
        terms=None
        if type(it) is dict and "curative_terms" in it:
            shape(it,SECTION_704C_PROPERTY+("curative_terms",));terms=it["curative_terms"];shape(terms,SECTION_704C_CURATIVE_TERMS)
            if it["method"]!="curative":raise guided("Form 1065", "Section 704(c) property",
                                            "Curative terms go with a curative property only.",
                                            "Set method to curative, or remove curative_terms.")
            ps=terms["prior_shortfall"]
            if type(ps) is not dict or not all(o in owners and o!=it["contributor"] for o in ps):
                raise guided("Form 1065", "Section 704(c) property",
                    "Prior shortfalls are for listed noncontributing partners only.",
                    "List prior shortfalls only for listed partners other than the contributor.")
            terms={"prior_shortfall":{ident(o):usd(cents(v)) for o,v in ps.items()},
                   "catch_up_agreement":terms["catch_up_agreement"],
                   "curative_cap":None if terms["curative_cap"] is None else usd(cents(terms["curative_cap"])),
                   "sale_gain_cures_depreciation":terms["sale_gain_cures_depreciation"]}
        else:
            shape(it,SECTION_704C_PROPERTY)
        reviewed(it["reviewed"]);pid=ident(it["property_id"]);ident(it["source_id"])
        if pid in seen:raise guided("Form 1065", "Section 704(c) property",
                           "Duplicate section 704(c) property.",
                           "Use each property_id once.")
        seen.add(pid)
        if it["contributor"] not in owners:raise guided("Form 1065", "Section 704(c) property",
                                               "Section 704(c) contributor must be a listed partner.",
                                               "Set contributor to a listed partner.")
        vals={f:cents(it[f]) for f in ("book_value_start","tax_basis_start","book_depreciation","tax_depreciation")}
        sale=it["sale"];box=it["gain_box"]
        if sale is None:
            if box is not None:raise guided("Form 1065", "Section 704(c) property",
                                   "A section 704(c) gain box needs a sale.",
                                   "Set gain_box to null, or enter the sale.")
        else:
            if type(sale) is not dict or set(sale)!={"amount_realized"}:
                raise guided("Form 1065", "Section 704(c) property",
                    "A section 704(c) sale needs exactly amount_realized.",
                    "Supply the sale with amount_realized only.")
            if type(box) is not str or box not in SECTION_704C_GAIN_BOXES:
                raise guided("Form 1065", "Section 704(c) property",
                    "Section 704(c) sale gain goes to box 1, 9a or 10.",
                    "Set gain_box to 1, 9a or 10.")
            sale={"amount_realized":usd(cents(sale["amount_realized"]))}
            gain_units={o:special_units[box].get(o,0) for o in owners} if box in special_units else dict(units)
            if {o:Fraction(n,sum(gain_units.values())) for o,n in gain_units.items()}!=\
                    {o:Fraction(n,sum(book_units.values())) for o,n in book_units.items()}:
                raise guided("Form 1065", "Section 704(c) property",
                    "A sold section 704(c) property needs the same book sharing for its depreciation (box 1) "
                                     "and its gain box; different special ratios are not built.",
                    "Figure different sharing ratios for depreciation and sale gain outside the package.")
        try:
            r=traditional_year(contributor=it["contributor"],book_sharing_units=dict(book_units),
                               **{f:usd(v) for f,v in vals.items()},sale=sale,method=it["method"],
                               curative_income=usd(max(0,box1)) if it["method"]=="curative" else None,
                               **(terms or {}))
        except ValueError as e:
            raise guided("Form 1065", "Section 704(c) property",
                str(e),
                "Correct the property item this message names, then recompute.") from None
        dep_total+=vals["tax_depreciation"]
        add("1",-vals["tax_depreciation"],{o:-v for o,v in r["tax_depreciation"].items()})
        if sale is not None:
            gain=sum(int(v*100) for v in r["tax_gain"].values())
            add(box,gain,r["tax_gain"])
        if it["method"]=="remedial":
            # Notional items that net to zero (Treas. Reg. 1.704-3(d)(4)): a remedial
            # depreciation deduction lowers box 1, the offsetting income raises it.
            add("1",0,{o:-v for o,v in r["remedial_depreciation"].items()})
            if sale is not None:add(box,0,r["remedial_gain"])
        if it["method"]=="curative":
            # Box 1 ordinary income is the curative item, capped by the partnership's
            # net box 1 income; whether it has the same effect as income from the
            # property is the reviewed section 704(c) attestation.
            add("1",0,{o:-v for o,v in r["curative_income_shift"].items()})
        evidence.append({"property_id":pid,"source_id":it["source_id"],"gain_box":box,
                         **{k:({o:usd(int(v*100)) for o,v in x.items()} if type(x) is dict else
                               usd(int(x*100)) if not isinstance(x,(str,bool)) else x)
                            for k,x in r.items()}})
    if not evidence:raise guided("Form 1065", "Section 704(c) property",
                        "List at least one section 704(c) property or use the standard schema.",
                        "Add a section 704(c) property, or use the standard schema.")
    if sum(1 for it in q["section_704c_properties"] if it["method"]=="curative")>1:
        # Each curative property would draw on the same box 1 income; sharing it among
        # several properties is not built.
        raise guided("Form 1065", "Section 704(c) property",
            "More than one curative section 704(c) property is not built.",
            "Figure more than one curative property outside the package.")
    if dep_total>page1_tax_depreciation:
        raise guided("Form 1065", "Section 704(c) property",
            "Section 704(c) tax depreciation exceeds page 1 tax depreciation.",
            "Correct the property tax depreciation or page 1 tax depreciation so it does not exceed page 1.")
    return pool,shares,evidence

def _interim_704c(q,owners,k,page1_tax_depreciation,allocations):
    """Section 704(c) traditional, curative or remedial method under the interim closing method.

    Each segment's items come from its own closed books (Treas. Reg. 1.706-4(c)), so the
    property's book and tax depreciation are split by segment (reviewed, from those books). A
    noncontributing partner's book share is its share of each segment's book depreciation by
    that segment's units; the segment items already carry the property's tax depreciation in
    box 1 by units, so that is taken back out by the same units and the 704(c) shares put in.
    A sale is refused here: its gain belongs to one segment and isn't built."""
    from math import lcm
    segs=q["segments"];props=[];splits=[]
    for it in rows(q["section_704c_properties"],100):
        if type(it) is not dict or "segment_depreciation" not in it:
            raise guided("Form 1065", "Section 704(c) property",
                "Under interim closing each section 704(c) property needs its depreciation split by segment.",
                "Add segment_depreciation: one {start, book_depreciation, tax_depreciation} per segment, in order.")
        if it.get("sale") is not None:
            raise guided("Form 1065", "Section 704(c) property",
                "A sale of a section 704(c) property under interim closing is not built.",
                "Figure the sale outside the package.")
        split=it["segment_depreciation"]
        if type(split) is not list or len(split)!=len(segs):
            raise guided("Form 1065", "Section 704(c) property",
                "Give the property's depreciation for each segment, in order.",
                "Supply segment_depreciation with one entry per segment, in segment order.")
        book=[];tax=[]
        for row,seg in zip(split,segs):
            shape(row,SECTION_704C_SEGMENT)
            if row["start"]!=seg["start"]:
                raise guided("Form 1065", "Section 704(c) property",
                    "Give the property's depreciation for each segment, in order.",
                    "Match each entry's start to its segment's start, in order.")
            if it.get("contributor") not in seg["holdings"]:
                raise guided("Form 1065", "Section 704(c) property",
                    "A section 704(c) contributor must hold an interest in every segment here; "
                    "a transfer of the contributor's interest is not built.",
                    "Figure a transfer of the contributor's interest outside the package.")
            book.append(cents(row["book_depreciation"]));tax.append(cents(row["tax_depreciation"]))
        if sum(book)!=cents(it.get("book_depreciation")) or sum(tax)!=cents(it.get("tax_depreciation")):
            raise guided("Form 1065", "Section 704(c) property",
                "The segments' depreciation must add up to the property's book and tax depreciation.",
                "Correct segment_depreciation so each column adds up to the property's totals.")
        props.append({k2:v for k2,v in it.items() if k2!="segment_depreciation"});splits.append((book,tax))
    seg_weights=[{o:Fraction(u,s["total_units"]) for o,u in s["holdings"].items()} for s in segs]
    total_book=sum(sum(b) for b,_ in splits)
    if total_book:
        share={o:sum((Fraction(b[i])*w.get(o,0) for b,_ in splits for i,w in enumerate(seg_weights)),Fraction(0))
               /total_book for o in owners}
    else:
        share={o:sum((w.get(o,0) for w in seg_weights),Fraction(0))/len(seg_weights) for o in owners}
    d=lcm(*(x.denominator for x in share.values()))
    c_units={o:int(x*d) for o,x in share.items()}
    view=dict(q);view["section_704c_properties"]=props
    _,c_shares,c_evidence=_section_704c(view,owners,c_units,page1_tax_depreciation,k["1"],{})
    for _,tax in splits:
        for amount,w in zip(tax,seg_weights):
            for o,v in _allocate(amount,w).items():allocations["1"][o]=allocations["1"].get(o,0)+v
    for n,per in c_shares.items():
        for o,v in per.items():allocations[n][o]=allocations[n].get(o,0)+v
    return c_evidence

def _with_property(scope,prop):
    return tuple(PROPERTY_SCOPE_KEY if prop and x=="cash_only_nonliquidating_transactions" else x for x in scope)

def _property_distributions(q,owners):
    out={o:[] for o in owners};seen=set()
    for d in rows(q["property_distributions"],1000):
        shape(d,PROPERTY_DISTRIBUTION);reviewed(d["reviewed"])
        item,o,prop,source=(ident(d[n]) for n in ("distribution_id","owner_id","property_id","source_id"))
        if o not in owners:raise guided("Form 1065", "Property distributions",
                               "Property distribution to an unknown partner.",
                               "Set owner_id to a listed partner.")
        if item in seen:raise guided("Form 1065", "Property distributions",
                            "Duplicate property distribution.",
                            "Use each distribution_id once.")
        seen.add(item);day=_iso(d["date"],"Property distribution date")
        if day.year!=2025:raise guided("Form 1065", "Property distributions",
                              "Property distributions must fall in the 2025 tax year.",
                              "Enter a distribution dated in 2025.")
        basis,fmv=cents(d["partnership_basis"]),cents(d["fair_market_value"])
        out[o].append({"distribution_id":item,"date":d["date"],"property_id":prop,
                       "partnership_basis":usd(basis),"fair_market_value":usd(fmv),"source_id":source})
    if not seen:raise guided("Form 1065", "Property distributions",
                    "List at least one property distribution or leave the key out.",
                    "Add a property distribution, or remove the key.")
    return out

def allocate(q,h):
    if type(q) is not dict:
        raise guided("Form 1065", "Allocation input",
            "Partnership allocation input must be an object.",
            "Supply the allocation input as a JSON object.")
    tax_year=q.get("tax_year")
    if type(tax_year) is not int or tax_year not in (2024,2025):
        raise guided("Form 1065", "Tax year",
            "Only the reviewed 2024 and 2025 partnership scope is supported.",
            "Use tax_year 2024 or 2025.")
    if tax_year==2024 and (q.get("schema") in (VARYING_SCHEMA,INTERIM_SCHEMA)
                           or any(k in q for k in ("special_allocations","section_704c_properties","property_distributions"))):
        raise guided("Form 1065", "Tax year 2024",
            "The 2024 Form 1065 allocation supports only the fixed unchanged-roster schema; "
                             "varying interests, interim closing, special allocations, section 704(c) properties "
                             "and property distributions are not verified for 2024.",
            "Use the fixed unchanged-roster schema for 2024 and remove the listed features.")
    prop=type(q) is dict and "property_distributions" in q
    pkey=("property_distributions",) if prop else ()
    varying=type(q) is dict and q.get("schema")==VARYING_SCHEMA
    special=sec704c=False
    interim=type(q) is dict and q.get("schema")==INTERIM_SCHEMA
    extraordinary=varying and "extraordinary_items" in q
    if varying:
        special="special_allocations" in q
        sec704c="section_704c_properties" in q
        if sec704c and extraordinary:
            raise guided("Form 1065", "Section 704(c) property",
                "Section 704(c) property with varying interests is built without extraordinary items.",
                "Remove the extraordinary items, or figure this case outside the package.")
        _validate(q,VARYING_SCHEMA,VARYING_ROOT+(("extraordinary_items",) if extraordinary else ())
                  +(("special_allocations",) if special else ())+(("section_704c_properties",) if sec704c else ())+pkey,h)
        _scope(q["scope"],_with_property(VARYING_SPECIAL_704C_SCOPE if sec704c and special else
               VARYING_704C_SCOPE if sec704c else VARYING_EI_SPECIAL_SCOPE if extraordinary and special
               else VARYING_EI_SCOPE if extraordinary else VARYING_SPECIAL_SCOPE if special else VARYING_SCOPE,prop))
    elif interim:
        extraordinary="extraordinary_items" in q
        special="special_allocations" in q
        sec704c="section_704c_properties" in q
        if sec704c and (special or extraordinary):
            raise guided("Form 1065", "Section 704(c) property",
                "Section 704(c) property under interim closing is built without special allocations or extraordinary items.",
                "Remove the special allocations and extraordinary items, or figure this case outside the package.")
        if special and extraordinary:
            raise guided("Form 1065", "Special allocations",
                "Special allocations together with extraordinary items are not built.",
                "Remove the special allocations or the extraordinary items, or figure the combination outside the package.")
        _validate(q,INTERIM_SCHEMA,INTERIM_ROOT+(("extraordinary_items",) if extraordinary else ())
                  +(("special_allocations",) if special else ())+(("section_704c_properties",) if sec704c else ())+pkey,h)
        _scope(q["scope"],_with_property(INTERIM_704C_SCOPE if sec704c else INTERIM_EI_SCOPE if extraordinary
               else INTERIM_SPECIAL_SCOPE if special else INTERIM_SCOPE,prop))
    else:
        special="special_allocations" in q if type(q) is dict else False
        sec704c="section_704c_properties" in q if type(q) is dict else False
        _validate(q,ALLOCATION_SCHEMA,ROOT+(("special_allocations",) if special else ())
                  +(("section_704c_properties",) if sec704c else ())+pkey,h)
        _scope(q["scope"],_with_property(SPECIAL_704C_SCOPE if special and sec704c else SPECIAL_SCOPE if special
               else SECTION_704C_SCOPE if sec704c else SCOPE,prop))
    k=_money_map(q["schedule_k"],K_LINES,SIGNED)
    values=_money_map(q["ordinary"],ORDINARY_FIELDS)
    try:
        ordinary=ordinary_income(tax_year,"1065",{n:usd(v) for n,v in values.items()} |
                                {"classified_and_reviewed":True})
    except InputError:
        raise guided("Form 1065", "Page 1 income classification",
            "Unsupported or conflicting ordinary partnership income classification.",
            "Review the ordinary income items' classification and resolve unsupported or conflicting entries.") from None
    line23=cents(ordinary["outputs"]["page_1_line_23"],signed=True)
    if k["6b"]>k["6a"]:raise guided("Form 1065", "Lines 6a and 6b",
                           "Qualified dividends exceed ordinary dividends.",
                           "Lower Schedule K line 6b to no more than line 6a.")
    owners={};units={};debts={}
    for o in rows(q["owners"],100):
        shape(o,VARYING_OWNER if varying or interim else OWNER);reviewed(o["reviewed"]);key=ident(o["owner_id"]);ident(o["agreement_source_id"])
        weight=1 if varying or interim else o["allocation_units"]
        if key in owners or type(weight) is not int or not 0<weight<=1000000000:
            raise guided("Form 1065", "Partners",
                "Unique partner and positive whole allocation units required.",
                "List each partner once with positive whole allocation units.")
        owners[key]=o;units[key]=weight
        shape(o["liabilities"],PERIODS)
        debts[key]={p:_money_map(o["liabilities"][p],DEBT) for p in PERIODS}
    if len(owners)<2:raise guided("Form 1065", "Partners",
                         "At least two reviewed partners required.",
                         "Add at least two reviewed partners.")
    property_rows=_property_distributions(q,owners) if prop else {o:[] for o in owners}
    if interim:
        allocations,weights,period_evidence,convention,agreement,ei_evidence,special_evidence=_interim_segments(q,owners,k)
        if sec704c:
            c_evidence=_interim_704c(q,owners,k,values["tax_depreciation"],allocations)
    else:
        if varying:
            weights,period_evidence,agreement=_varying_weights(q,owners)
        else:
            weights={o:Fraction(n,sum(units.values())) for o,n in units.items()}
        special_periods={}
        if special and varying:
            box_weights,special_evidence,special_periods=_special_varying(q,owners,period_evidence)
        else:
            box_weights,special_evidence=_special(q,owners) if special else ({},[])
        if extraordinary:
            ei_totals,ei_shares,ei_evidence=_extraordinary(q,owners,special_periods)
            for n,v in ei_totals.items():
                if n not in SIGNED and v>k[n]:
                    raise guided("Form 1065", f"Schedule K box {n}",
                        f"Extraordinary items in box {n} are more than the Schedule K amount.",
                        "Lower the extraordinary items, or correct the Schedule K amount.")
        else:
            ei_totals,ei_shares,ei_evidence={},{},[]
        special_units={b:e["units"] for e in special_evidence for b in e["boxes"]} if special and not varying else {}
        c_units=units
        if sec704c and varying:
            # Book items are prorated by day like every other item, so each partner's book share is its
            # day-weighted interest; the contributor must hold an interest in every period.
            for it in rows(q["section_704c_properties"],100):
                if type(it) is dict and any(it.get("contributor") not in p["holdings"] for p in q["interest_periods"]):
                    raise guided("Form 1065", "Section 704(c) property",
                        "A section 704(c) contributor must hold an interest all year here; "
                                         "a transfer of the contributor's interest is not built.",
                        "Figure a transfer of the contributor's interest outside the package.")
            from math import lcm
            d=lcm(*(w.denominator for w in weights.values()))
            c_units={o:int(w*d) for o,w in weights.items()}
            # With special allocations under proration, a box's year ratio is each period's agreed
            # ratio weighted by its days (_special_varying); the book shares for depreciation follow
            # box 1's, and a sold property's gain box must share the same ratio.
            for b,w in box_weights.items():
                bd=lcm(*(x.denominator for x in w.values()))
                special_units[b]={o:int(x*bd) for o,x in w.items()}
        c_pool,c_shares,c_evidence=_section_704c(q,owners,c_units,values["tax_depreciation"],k["1"],special_units) \
            if sec704c else ({},{},[])
        allocations={n:_allocate(k[n]-ei_totals.get(n,0)-c_pool.get(n,0),box_weights.get(n,weights)) for n in PRO_RATA}
        for shared in (ei_shares,c_shares):
            for n,per in shared.items():
                for o,v in per.items():allocations[n][o]=allocations[n].get(o,0)+v
        allocations["6a"],allocations["6b"]=_allocate_dividends(k["6a"],k["6b"],box_weights.get("6a",weights))
    actual={o:dict.fromkeys(PAYMENTS,0) for o in owners};payment_refs={o:[] for o in owners}
    seen_ids=set();seen_sources=set()
    for p in rows(q["payments"],10000):
        shape(p,PAYMENT);reviewed(p["reviewed"])
        item,source,o=(ident(p[n]) for n in ("allocation_id","source_id","owner_id"))
        line=p["line"];_date(p["date"],tax_year)
        if o not in owners or type(line) is not str or line not in PAYMENTS:
            raise guided("Form 1065", "Payments",
                "Unknown partner or payment category.",
                "Name a listed partner and a supported payment category.")
        if item in seen_ids or source in seen_sources:raise guided("Form 1065", "Payments",
                                                          "Duplicate payment evidence.",
                                                          "Use each payment item_id and source_id once.")
        seen_ids.add(item);seen_sources.add(source)
        n=cents(p["amount"])
        if not n:raise guided("Form 1065", "Payments",
                     "Omit zero payments; explicit reviewed controls retain zeros.",
                     "Remove the zero payment.")
        actual[o][line]+=n;payment_refs[o].append(dict(p))
    controls={};diags=[]
    _control(controls,diags,"1065.23",line23,q["page1_line23"],True)
    _control(controls,diags,"K.1",line23,q["schedule_k"]["1"],True)
    schedule_k_4c=k["4a"]+k["4b"]
    _control(controls,diags,"K.4c/4a+4b",schedule_k_4c,q["schedule_k"]["4c"],False)
    _control(controls,diags,"K.4c/page1.guaranteed_payments",
             values["guaranteed_payments"],q["schedule_k"]["4c"],False)
    shape(q["liability_controls"],PERIODS)
    for p in PERIODS:
        shape(q["liability_controls"][p],DEBT)
        for d in DEBT:
            _control(controls,diags,"K1."+p+"."+d,sum(debts[o][p][d] for o in owners),q["liability_controls"][p][d])
    output={}
    for o in sorted(owners):
        a=actual[o];b=debts[o]
        opening=sum(b["opening"].values());closing=sum(b["closing"].values())
        boxes={n:allocations[n][o] for n in PRO_RATA}
        boxes.update({"4a":a["4a"],"4b":a["4b"],"4c":a["4a"]+a["4b"],"19A":a["19A"],
                      "19D":max(0,opening-closing)})
        output[o]={"allocation_fraction":{"numerator":weights[o].numerator,"denominator":weights[o].denominator},
                   "agreement_source_id":owners[o]["agreement_source_id"],
                   "box_candidates":{n:usd(v) for n,v in boxes.items()},
                   "liability_shares":{p:{n:usd(v) for n,v in b[p].items()} for p in PERIODS},
                   "liability_source_ids":{p:{n:owners[o]["liabilities"][p][n]["source_id"] for n in DEBT} for p in PERIODS},
                   "cash_contributions":usd(a["contribution"]),"payment_evidence":payment_refs[o]}
        if prop:output[o]["property_distributions"]=property_rows[o]
    for line in K_LINES:
        _control(controls,diags,"allocation."+line,sum(cents(o["box_candidates"][line],signed=True) for o in output.values()),
                 q["schedule_k"][line],line in SIGNED)
    _control(controls,diags,"cash_contributions",sum(a["contribution"] for a in actual.values()),q["contribution_control"])
    unhandled=[];seen=set()
    for u in rows(q["unhandled_items"],1000):
        shape(u,("item_id","source_id","reviewed"));reviewed(u["reviewed"])
        item=ident(u["item_id"]);ident(u["source_id"])
        if item in seen or item in K_LINES:raise guided("Form 1065", "Unhandled items",
                                               "Duplicate or supported item marked unhandled.",
                                               "Give each unhandled item a unique item_id that is not a Schedule K line.")
        seen.add(item);unhandled.append(dict(u))
    matched=not diags
    if unhandled:diags.append({"code":"1065.UNHANDLED_ITEMS","severity":"critical",
        "message":"Additional source items require review before linked basis computation."})
    diags.append({"code":"1065.RETURN_INCOMPLETE","severity":"critical",
        "message":"Partial K-1 allocation; ownership eligibility, SE, QBI, credits, activity and filing decisions remain."})
    version=(INTERIM_VERSION if interim else VARYING_VERSION if varying else ALLOCATION_VERSION)
    if tax_year==2024:
        version="2024.US.1065.fixed-allocation.1"
    result=_base(q,h,version,ALLOCATION_RESULT,controls,diags,matched)
    if tax_year==2024:
        result["sources"]["i1065-2024"]="https://www.irs.gov/pub/irs-prior/i1065--2024.pdf"
    if prop:
        diags.append({"code":"1065.PROPERTY_DISTRIBUTIONS_K19B","severity":"critical",
            "message":"Property distributions are listed per partner with the partnership's basis and value; "
                      "Schedule K line 19b and K-1 box 19 code C amounts are not built here."})
        result["sources"]["732(a)"]="https://www.law.cornell.edu/uscode/text/26/732"
    if sec704c:
        result["section_704c"]=c_evidence
        result["sources"]["704(c)"]="https://www.law.cornell.edu/cfr/text/26/1.704-3"
    if special:
        result["special_allocations"]=special_evidence
        result["sources"]["704(b)"]="https://www.law.cornell.edu/cfr/text/26/1.704-1"
    if interim:
        result["sources"].update(VARYING_SOURCES)
        result.update({"allocation_method":"interim closing, "+convention.replace("_"," ")+" convention",
                       "allocation_fraction_basis":"day-weighted average interest, for information; items follow each segment's closed books",
                       "segments":period_evidence,"closing_agreement":agreement})
        if extraordinary:result["extraordinary_items"]=ei_evidence
    if varying:
        result["sources"].update(VARYING_SOURCES)
        if extraordinary:result["extraordinary_items"]=ei_evidence
        result.update({"allocation_method":"proration, calendar day convention, one segment",
                       "interest_periods":period_evidence,"proration_agreement":agreement})
    return result | {
        "ordinary_income":ordinary["outputs"],"schedule_k_candidates":{n:usd(v) for n,v in k.items()},
        "schedule_k_key_convention":"Normalized K-1 box totals including a reviewed box 4c control reconciled to 4a+4b; coded items are not literal form line identifiers.",
        "owners":output,"unhandled_items":unhandled,
        "rounding_policy":"Internal exact-cent allocation; filing rounding not authorized."}

def _loss_share(capacity,values):
    total=sum(values.values())
    if capacity>=total:return dict(values)
    return _allocate(capacity,{k:Fraction(v,total) for k,v in values.items() if v}) | {
        k:0 for k,v in values.items() if not v}

def basis(q,h):
    _validate(q,BASIS_SCHEMA,BASIS_ROOT,h)
    for n in ("issuer_id","issuer_return_id","issuer_revision_id"):ident(q[n])
    if type(q["opening_year"]) is not int or q["opening_year"]!=2024:
        raise guided("Partner outside basis", "Opening basis",
            "Prior-year reviewed outside basis required.",
            "Supply reviewed outside basis with opening_year 2024.")
    source=q["allocation"]
    if type(source) is not dict or any(source.get(k)!=q[v] for k,v in (
        ("client_id","issuer_id"),("return_id","issuer_return_id"),("revision_id","issuer_revision_id"))):
        raise guided("Partner outside basis", "Issuer",
            "Issuer identity or revision differs from reviewed linked source.",
            "Use the same issuer id, return and revision as the linked allocation source.")
    result=allocate(source,q["allocation_digest"])
    if not result["component_reconciled"] or result["unhandled_items"]:
        raise guided("Partner outside basis", "Allocation",
            "Linked allocation must reconcile and have no unresolved source items.",
            "Resolve the allocation's reconciliation and unhandled items first.")
    partner=q["client_id"]
    if partner not in result["owners"]:
        raise guided("Partner outside basis", "Partner",
            "Recipient is not the reviewed partner.",
            "Set client_id to a partner in the allocation.")
    owner=result["owners"][partner];boxes={k:cents(v,signed=True) for k,v in owner["box_candidates"].items()}
    property_rows=owner.get("property_distributions",[])
    _scope(q["scope"],BASIS_PROPERTY_SCOPE if property_rows else BASIS_SCOPE)
    opening=amount(q["opening_basis"]);_money_map(q["carryin_controls"],CARRY_BOXES)
    prior={k:0 for k in CARRY_BOXES};items={};seen=set()
    for i in rows(q["carryins"],1000):
        shape(i,CARRY_ITEM);reviewed(i["reviewed"])
        key,source_id,activity,char=(ident(i[n]) for n in ("item_id","source_id","activity_id","character_id"))
        box=i["box"]
        if key in seen or type(box) is not str or box not in CARRY_BOXES:
            raise guided("Partner outside basis", "Prior losses",
                "Unique supported prior basis loss item required.",
                "List each supported carryover box item once.")
        n=cents(i["amount"])
        if not n:raise guided("Partner outside basis", "Prior losses",
                     "Omit zero carryin items.",
                     "Remove the zero carryin item.")
        seen.add(key);prior[box]+=n
        items["prior:"+key]={"box":box,"activity_id":activity,"character_id":char,
                            "source_id":source_id,"current":0,"prior":n}
    controls={};diags=[]
    for box in CARRY_BOXES:
        _control(controls,diags,"prior."+box,prior[box],q["carryin_controls"][box])
    # Guaranteed payments and qualified dividends are not additional basis
    # income. K-1 box 19D is computed from liability shares and counted once.
    inc=dict.fromkeys(("4"+c for c in "abcdefghijklmn"),0)
    for box,line in INCOME_MAP.items():inc[line]+=max(0,boxes[box])
    for box in CARRY_BOXES:
        n=boxes[box] if box=="18C" or box in ("12","13A","13B","13H") else max(0,-boxes[box])
        if n:items["current:"+box]={"box":box,"activity_id":"reviewed-normalized",
                    "character_id":box,"source_id":q["allocation_digest"],"current":n,"prior":0}
    matched=not diags
    p1=p2=out=None
    if matched:
        liabilities=owner["liability_shares"]
        start=sum(cents(v) for v in liabilities["opening"].values())
        end=sum(cents(v) for v in liabilities["closing"].values())
        delta=end-start;contribution=cents(owner["cash_contributions"]);distribution=boxes["19A"]
        if boxes["19D"]!=max(0,-delta):raise guided("Form 1065", "Box 19 and liabilities",
                                           "Linked liability reduction control failed.",
                                           "Make box 19D equal the decrease in the partner's share of liabilities.")
        before=opening+contribution+max(0,delta)+sum(inc.values())
        money=distribution+max(0,-delta)
        # Section 732(a): distributed property takes the partnership's adjusted basis, but not more
        # than the partner's basis less money distributed (actual money and the deemed money of a
        # liability decrease, applied first under the reviewed worksheet timing).
        room=max(0,before-money);bases=[cents(r["partnership_basis"]) for r in property_rows]
        if sum(bases)>room and len(bases)>1:
            raise guided("Form 1065", "Box 19 property",
                "Distributed property bases exceed the partner's remaining basis; the "
                                 "section 732(c) allocation among several properties is in "
                                 "taxora.partnership_distribution, not this worksheet.",
                "Use taxora.partnership_distribution for the section 732(c) allocation.")
        partner_bases=[min(b,room) for b in bases]
        prop_total=sum(partner_bases)
        decreases=money+prop_total
        after=max(0,before-money)-prop_total;gain=max(0,money-before)
        nd={key:v["current"]+v["prior"] for key,v in items.items() if v["box"]=="18C"}
        losses={key:v["current"]+v["prior"] for key,v in items.items() if v["box"]!="18C"}
        nd_allowed=_loss_share(after,nd);after_nd=after-sum(nd_allowed.values())
        # Allocate between statutory worksheet loss categories first. Within
        # each category preserve individual tax-character and source carryins.
        by_line={}
        for key,n in losses.items():
            line=LOSS_MAP[items[key]["box"]]
            by_line.setdefault(line,{})[key]=n
        category_capacity=_loss_share(after_nd,{k:sum(v.values()) for k,v in by_line.items()})
        allowed={}
        for line,category in by_line.items():
            allowed.update(_loss_share(category_capacity[line],category))
        applied=nd_allowed|allowed
        detail=[];lines={line:dict.fromkeys("abcde",0) for line in ("12","13")+ALL_LOSS_LINES}
        for key,v in sorted(items.items()):
            box=v["box"];line="12" if box=="18C" else LOSS_MAP[box]
            a,b=v["current"],v["prior"];c=a+b;d=applied[key];e=c-d
            for col,n in zip("abcde",(a,b,c,d,e)):lines[line][col]-=n
            detail.append({"item_id":key,"worksheet_line":line,"box":box,"activity_id":v["activity_id"],
                           "character_id":v["character_id"],"source_id":v["source_id"],
                           "current":usd(a),"prior":usd(b),"basis_reduction":usd(d),"suspended":usd(e)})
        lines["15s"]={c:sum(lines[k][c] for k in ALL_LOSS_LINES) for c in "abcde"}
        final=after_nd-sum(allowed.values())
        p1={"1":opening,"2":contribution,"3a":end,"3b":start,"3c":delta,"3d":0,"3e":max(0,delta),
            **inc,"4o":sum(inc.values()),"5":0,"6":0,"7":before,"8a":-distribution,"8b":0,"8c":-prop_total,
            "8d":-distribution-prop_total,"9a":min(0,delta),"9b":0,"9c":min(0,delta),"10":-decreases,"11a":after,"11b":gain}
        p2={"lines":{k:{c:usd(n) for c,n in v.items()} for k,v in lines.items()},
            "14":usd(after_nd),"15t":usd(lines["15s"]["c"]),"16":usd(-sum(allowed.values())),
            "17":"0.00","18":usd(final)}
        out={"outside_basis_end":usd(final),"distribution_gain_candidate":usd(gain),
             "basis_allowed_losses":usd(sum(allowed.values())),
             "basis_suspended_losses":usd(sum(losses.values())-sum(allowed.values())),
             "nondeductible_suspended_carryout":usd(sum(nd.values())-sum(nd_allowed.values())),
             "guaranteed_payments_excluded_from_basis":usd(boxes["4c"]),
             "qualified_dividends_subset":usd(boxes["6b"]),"loss_items":detail}
        if property_rows:
            out["distributed_property"]=[{"property_id":r["property_id"],"distribution_id":r["distribution_id"],
                "partnership_basis":r["partnership_basis"],"partner_basis_section_732a":usd(n),
                "basis_limited_by_732a2":n<b} for r,b,n in zip(property_rows,bases,partner_bases)]
        if final<0:raise guided("Partner outside basis", "Ending basis",
                       "Outside basis conservation failed.",
                       "Check the contributions, distributions and loss amounts so ending basis is not negative.")
    if property_rows:diags.append({"code":"1065.BASIS.FORM_7217","severity":"critical",
        "message":"The partner reports each property distribution on Form 7217; see taxora.partnership_distribution."})
    diags.extend([{"code":"1065.BASIS.LATER_LIMITS","severity":"critical",
        "message":"At-risk, passive, excess business loss and item-specific rules remain; no tax posting."},
        {"code":"1065.BASIS.REVIEW_ONLY","severity":"critical",
        "message":"Ordinary linked cash-only worksheet, not capital account or final tax return."}])
    return _base(q,h,BASIS_VERSION,BASIS_RESULT,controls,diags,matched) | {
        "issuer_id":q["issuer_id"],"issuer_return_id":q["issuer_return_id"],"issuer_revision_id":q["issuer_revision_id"],
        "issuer_input_digest":q["allocation_digest"],"linked_k1_candidates":dict(owner["box_candidates"]),
        "part_i":None if p1 is None else {k:usd(v) for k,v in p1.items()},"part_ii":p2,"outputs":out}

