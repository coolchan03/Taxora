"""Hand-checked 2026 business page 1 chains."""
from decimal import Decimal as D

import pytest

from taxora import business_2026 as b


def zero(keys, **kw):
    return dict(dict.fromkeys(keys, "0"), **{k[1:]: v for k, v in kw.items()})


def test_1065():
    r = b.form1065_page1(zero(b.F1065, l1a="1000", l1b="100", l2="200", l6="-50", l9="300", l16a="80",
                              l16b="30", l24="10", l30="25"), reviewed=True)["lines"]
    assert (r["3"], r["8"], r["22"], r["23"], r["32a"]) == (D("700"), D("650"), D("350"), D("300"), D("15"))
    with pytest.raises(ValueError, match="line 9 is missing"):
        b.form1065_page1({k: "0" for k in b.F1065 if k != "9"}, reviewed=True)


def test_1120s():
    r = b.form1120s_page1(zero(b.F1120S, l1a="5000", l7="1000", l23a="100", l24a="40", l25="5"),
                          reviewed=True)["lines"]
    assert (r["22"], r["23c"], r["26"], r["27"]) == (D("4000"), D("100"), D("65"), D("0"))


def test_1120h_rates_and_qualification():
    lines = zero(b.F1120H, l2="1100")
    assert b.form1120h(lines, timeshare=False, qualifies=True, reviewed=True)["lines"]["20"] == D("300.00")
    assert b.form1120h(lines, timeshare=True, qualifies=True, reviewed=True)["lines"]["20"] == D("320.00")
    with pytest.raises(ValueError, match="60%"):
        b.form1120h(lines, timeshare=False, qualifies=False, reviewed=True)

# ---------------------------------------------------------------------------
# 2026 pages beyond page 1 (printed 2026 form faces)
# ---------------------------------------------------------------------------

from decimal import Decimal as DD


def amounts(keys, **kw):
    """Line-keyed reviewed inputs without the old helper's l-prefix rewrite."""
    out = dict.fromkeys(keys, "0")
    out.update({k: str(v) for k, v in kw.items()})
    return out


def mark_tied(result):
    assert result["tax_year"] == 2026
    assert result["instructions_reviewed"] is False
    assert result["can_file"] is False
    assert result["can_efile"] is False
    assert "Not for filing" in result["unverified"]


def test_1065_schedule_b_questions_and_refusals():
    answers = {"1a": True, "2a": "no", "4a": True, "4b": True, "4c": True, "4d": True,
               "5": "no", "13a": "2", "10b": {"yes": True, "positive": "100", "negative": "0"},
               "28a": "50", "28b": "50"}
    r = b.form1065_schedule_b(answers, reviewed=True)
    mark_tied(r)
    assert r["lines"]["1a"] is True
    assert r["lines"]["2a"] is False
    assert r["lines"]["13a"] == 2
    assert r["lines"]["10b"]["yes"] is True
    assert r["lines"]["10b"]["positive"] == DD("100.00")
    assert r["lines"]["28a"] == DD("50")
    with pytest.raises(ValueError, match="only one entity type"):
        b.form1065_schedule_b({"1a": True, "1b": True}, reviewed=True)
    with pytest.raises(ValueError, match="unknown line"):
        b.form1065_schedule_b({"99": True}, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_schedule_b(answers, reviewed=False)
    with pytest.raises(ValueError, match="yes or no"):
        b.form1065_schedule_b({"2a": "maybe"}, reviewed=True)


def test_1065_schedule_b_dual_question_lines():
    r = b.form1065_schedule_b({"1c": True, "10a": {"yes": False}, "10b": {"yes": "no"},
                               "10c": {"yes": "no"}, "10d": {"yes": "no"}, "22": {"yes": False},
                               "25": {"yes": "yes", "amount": "0"}, "33": {"yes": "no"}},
                              reviewed=True)
    mark_tied(r)
    assert r["lines"]["1c"] is True
    assert r["lines"]["25"] == {"yes": True, "amount": DD("0.00")}


def test_1065_schedule_k_analysis_and_page1_ties():
    page1 = b.form1065_page1(amounts(b.F1065, **{"1a": "107", "10": "7"}), reviewed=True)
    assert page1["lines"]["23"] == DD("100.00")
    items = amounts(b.F1065_K_AMOUNT, **{"1": "100", "2": "20", "3a": "30", "3b": "10",
                                         "4a": "5", "4b": "2", "6a": "7", "7": "3",
                                         "9a": "4", "10": "1"})
    r = b.form1065_schedule_k(items, page1=page1, reviewed=True)
    mark_tied(r)
    assert r["lines"]["3c"] == DD("20.00")
    assert r["lines"]["4c"] == DD("7.00")
    assert r["analysis"]["line1"] == DD("162.00")
    assert r["tied_to_page1_line23"] is True
    assert r["lines"]["15a"] == DD("0.00")
    with pytest.raises(ValueError, match="does not equal page 1 line 23"):
        b.form1065_schedule_k(dict(items, **{"1": "101"}), line23="100", reviewed=True)
    with pytest.raises(ValueError, match="other guaranteed payments"):
        b.form1065_schedule_k(items, line23="100", line10="6", reviewed=True)
    r_gp = b.form1065_schedule_k(items, line23="100", line10="6",
                                 other_guaranteed_payments="1", reviewed=True)
    assert r_gp["guaranteed_payments_other"] == DD("1.00")
    with pytest.raises(ValueError, match="6c"):
        b.form1065_schedule_k(dict(items, **{"6c": "5"}), line23="100", reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        b.form1065_schedule_k(dict(items, **{"3c": "20"}), line23="100", reviewed=True)
    missing = dict(items)
    del missing["9a"]
    with pytest.raises(ValueError, match="line 9a is missing"):
        b.form1065_schedule_k(missing, line23="100", reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_schedule_k(items, line23="100", reviewed=False)


def test_1065_schedule_l_balanced_and_unbalanced():
    beginning = amounts(b.F1065_L_ASSET_INPUT + b.F1065_L_LIABILITY_INPUT,
                        **{"1": "1000", "3": "500", "9a": "200", "9b": "-50",
                           "15": "300", "16": "200", "21": "1150"})
    end = amounts(b.F1065_L_ASSET_INPUT + b.F1065_L_LIABILITY_INPUT,
                  **{"1": "1200", "3": "500", "9a": "200", "9b": "60",
                     "15": "300", "16": "200", "21": "1340"})
    r = b.form1065_schedule_l(beginning, end, reviewed=True)
    mark_tied(r)
    assert r["lines"]["beginning"]["14"] == DD("1650.00")
    assert r["lines"]["beginning"]["22"] == DD("1650.00")
    assert r["lines"]["ending"]["14"] == DD("1840.00")
    assert r["lines"]["ending"]["22"] == DD("1840.00")
    assert r["balanced"] is True
    bad = dict(end, **{"21": "1300"})
    with pytest.raises(ValueError, match="do not equal"):
        b.form1065_schedule_l(beginning, bad, reviewed=True)
    missing = dict(beginning)
    del missing["13"]
    with pytest.raises(ValueError, match="line 13 is missing"):
        b.form1065_schedule_l(missing, end, reviewed=True)
    with pytest.raises(ValueError, match="unknown or computed"):
        b.form1065_schedule_l(dict(beginning, **{"14": "1650"}), end, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_schedule_l(beginning, end, reviewed=False)


def test_1065_schedule_m1_ties_analysis():
    items = {"1": "150", "2": "10", "3": "5", "4a": "3", "4b": "2", "6a": "7", "7a": "1"}
    r = b.form1065_schedule_m1(items, analysis_line1="162", reviewed=True)
    mark_tied(r)
    assert (r["lines"]["4"], r["lines"]["5"], r["lines"]["8"], r["lines"]["9"]) == (
        DD("5.00"), DD("170.00"), DD("8.00"), DD("162.00"))
    assert r["tied_to_analysis_line1"] is True
    with pytest.raises(ValueError, match="does not equal Analysis line 1"):
        b.form1065_schedule_m1(items, analysis_line1="161", reviewed=True)
    with pytest.raises(ValueError, match="line 4"):
        b.form1065_schedule_m1({"1": "0", "2": "0", "3": "0", "6a": "0", "7a": "0"},
                               reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        b.form1065_schedule_m1(dict(items, **{"9": "162"}), reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_schedule_m1(items, reviewed=False)


def test_1065_schedule_m2_roll_forward_and_ties():
    items = {"1": "50", "2a": "5", "2b": "0", "3": "162", "4": "0",
             "6a": "20", "6b": "0", "7": "0"}
    r = b.form1065_schedule_m2(items, m1_line9="162", ending="197", k1_ending_capital="197",
                               reviewed=True)
    mark_tied(r)
    assert (r["lines"]["5"], r["lines"]["8"], r["lines"]["9"]) == (
        DD("217.00"), DD("20.00"), DD("197.00"))
    assert r["tied_to_m1"] and r["tied_to_k1_ending_capital"]
    with pytest.raises(ValueError, match="does not equal Schedule M-1 line 9"):
        b.form1065_schedule_m2(items, m1_line9="160", reviewed=True)
    with pytest.raises(ValueError, match="ending balance"):
        b.form1065_schedule_m2(items, ending="190", reviewed=True)
    with pytest.raises(ValueError, match="total K-1 item L ending capital"):
        b.form1065_schedule_m2(items, k1_ending_capital="198", reviewed=True)
    missing = dict(items)
    del missing["6b"]
    with pytest.raises(ValueError, match="line 6b is missing"):
        b.form1065_schedule_m2(missing, reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        b.form1065_schedule_m2(dict(items, **{"9": "197"}), reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_schedule_m2(items, reviewed=False)


def test_1065_schedule_k1_and_summary():
    boxes = amounts(b.F1065_K1_BOXES, **{"1": "100", "4a": "5", "4b": "2", "6a": "7"})
    item_l = {"beginning": "50", "contributions": "5", "current_year_income_loss": "100",
              "other_increase_decrease": "0", "withdrawals_distributions": "20",
              "ending": "135"}
    r = b.form1065_k1(boxes, item_l=item_l, reviewed=True)
    mark_tied(r)
    assert r["lines"]["4c"] == DD("7.00")
    assert r["item_l"]["ending"] == DD("135.00")
    assert r["item_l"]["tied_to_reported_ending"] is True
    with pytest.raises(ValueError, match="box 4c"):
        b.form1065_k1(dict(boxes, **{"4c": "9"}), reviewed=True)
    with pytest.raises(ValueError, match="ending capital"):
        b.form1065_k1(boxes, item_l=dict(item_l, ending="130"), reviewed=True)
    with pytest.raises(ValueError, match="box 21 is missing"):
        missing = dict(boxes)
        del missing["21"]
        b.form1065_k1(missing, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_k1(boxes, reviewed=False)

    a = b.form1065_k1(amounts(b.F1065_K1_BOXES, **{"1": "60", "4a": "5", "4b": "2"}), reviewed=True)
    c = b.form1065_k1(amounts(b.F1065_K1_BOXES, **{"1": "40"}), reviewed=True)
    summary = b.form1065_k1_summary({"a": a, "b": c}, line23="100", reviewed=True)
    mark_tied(summary)
    assert summary["lines"]["1"] == DD("100.00")
    assert summary["lines"]["4c"] == DD("7.00")
    assert summary["partner_count"] == 2
    assert summary["tied_to_page1_line23"] is True
    with pytest.raises(ValueError, match="box 1 total"):
        b.form1065_k1_summary({"a": a, "b": c}, line23="90", reviewed=True)
    with pytest.raises(ValueError, match="at least one partner"):
        b.form1065_k1_summary({}, line23="0", reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1065_k1_summary({"a": a}, line23="60", reviewed=False)


def test_1120s_schedule_b_questions():
    r = b.form1120s_schedule_b({"1a": True, "1c": True, "2a": "Consulting", "2b": "Services",
                                "3": "no", "4a": False, "4b": "no", "5a": "no",
                                "5a(i)": "0", "5a(ii)": "100", "11a": "yes", "11b": "yes",
                                "7": True, "8": "0"}, reviewed=True)
    mark_tied(r)
    assert r["lines"]["3"] is False
    assert r["lines"]["1a"] is True and r["lines"]["1c"] is True
    assert r["lines"]["5a"] is False
    assert r["lines"]["11a"] is True
    assert r["lines"]["7"] is True
    with pytest.raises(ValueError, match="only one accounting method"):
        b.form1120s_schedule_b({"1a": True, "1b": True}, reviewed=True)
    with pytest.raises(ValueError, match="unknown line"):
        b.form1120s_schedule_b({"18": True}, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_schedule_b({}, reviewed=False)


def test_1120s_schedule_k_line18_and_page1_tie():
    items = amounts(b.F1120S_K_AMOUNT, **{"1": "200", "3a": "40", "3b": "10", "5a": "5"})
    r = b.form1120s_schedule_k(items, line22="200", reviewed=True)
    mark_tied(r)
    assert r["lines"]["3c"] == DD("30.00")
    assert r["line18"] == DD("235.00")
    assert r["lines"]["18"] == DD("235.00")
    assert r["tied_to_page1_line22"] is True
    with pytest.raises(ValueError, match="does not equal page 1 line 22"):
        b.form1120s_schedule_k(dict(items, **{"1": "201"}), line22="200", reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        b.form1120s_schedule_k(dict(items, **{"18": "1"}), line22="200", reviewed=True)
    missing = dict(items)
    del missing["16f"]
    with pytest.raises(ValueError, match="line 16f is missing"):
        b.form1120s_schedule_k(missing, line22="200", reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_schedule_k(items, line22="200", reviewed=False)


def test_1120s_schedule_l_balanced_and_unbalanced():
    beginning = amounts(b.F1120S_L_ASSET_INPUT + b.F1120S_L_LIABILITY_INPUT,
                        **{"1": "500", "2a": "100", "2b": "-10", "10a": "200", "10b": "-20",
                           "16": "100", "22": "500", "24": "170"})
    ending = amounts(b.F1120S_L_ASSET_INPUT + b.F1120S_L_LIABILITY_INPUT,
                     **{"1": "600", "2a": "100", "2b": "10", "10a": "200", "10b": "20",
                        "16": "100", "22": "500", "24": "270"})
    r = b.form1120s_schedule_l(beginning, ending, reviewed=True)
    mark_tied(r)
    assert r["lines"]["beginning"]["15"] == DD("770.00")
    assert r["lines"]["beginning"]["27"] == DD("770.00")
    assert r["lines"]["ending"]["15"] == DD("870.00")
    assert r["lines"]["ending"]["27"] == DD("870.00")
    with pytest.raises(ValueError, match="do not equal"):
        b.form1120s_schedule_l(beginning, dict(ending, **{"24": "200"}), reviewed=True)
    missing = dict(beginning)
    del missing["14"]
    with pytest.raises(ValueError, match="line 14 is missing"):
        b.form1120s_schedule_l(missing, ending, reviewed=True)
    with pytest.raises(ValueError, match="unknown or computed"):
        b.form1120s_schedule_l(dict(beginning, **{"15": "770"}), ending, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_schedule_l(beginning, ending, reviewed=False)


def test_1120s_schedule_m1_ties_k_line18():
    k = b.form1120s_schedule_k(amounts(b.F1120S_K_AMOUNT, **{"1": "200", "2": "30",
                                                              "3a": "5"}),
                               line22="200", reviewed=True)
    assert k["line18"] == DD("235.00")
    items = {"1": "200", "2": "30", "3a": "5", "3b": "0", "5a": "0", "6a": "0"}
    r = b.form1120s_schedule_m1(items, schedule_k=k, reviewed=True)
    mark_tied(r)
    assert (r["lines"]["4"], r["lines"]["7"], r["lines"]["8"]) == (
        DD("235.00"), DD("0.00"), DD("235.00"))
    assert r["tied_to_k_line18"] is True
    with pytest.raises(ValueError, match="does not equal Schedule K line 18"):
        b.form1120s_schedule_m1(items, schedule_k=k, k_line18="234", reviewed=True)
    with pytest.raises(ValueError, match="line 5 is missing"):
        b.form1120s_schedule_m1({"1": "0", "2": "0", "3a": "0", "3b": "0", "6a": "0"},
                               reviewed=True)
    with pytest.raises(ValueError, match="line 6 is missing"):
        b.form1120s_schedule_m1({"1": "0", "2": "0", "3a": "0", "3b": "0", "5a": "0"},
                               reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        b.form1120s_schedule_m1(dict(items, **{"8": "235"}), reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_schedule_m1(items, reviewed=False)


def test_1120s_schedule_m2_four_columns():
    zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
    cols = {"a": {"1": "100", "2": "50", "3": "10", "4": "5", "5": "2", "7": "30"},
            "b": dict(zero),
            "c": {"1": "20", "2": "0", "3": "0", "4": "0", "5": "0", "7": "5"},
            "d": {"1": "-10", "2": "0", "3": "5", "4": "0", "5": "1", "7": "0"}}
    r = b.form1120s_schedule_m2(cols, reviewed=True)
    mark_tied(r)
    assert (r["lines"]["a"]["6"], r["lines"]["a"]["8"]) == (DD("153.00"), DD("123.00"))
    assert (r["lines"]["b"]["6"], r["lines"]["b"]["8"]) == (DD("0.00"), DD("0.00"))
    assert (r["lines"]["c"]["6"], r["lines"]["c"]["8"]) == (DD("20.00"), DD("15.00"))
    assert (r["lines"]["d"]["6"], r["lines"]["d"]["8"]) == (DD("-6.00"), DD("-6.00"))
    with pytest.raises(ValueError, match="exactly columns a, b, c and d"):
        b.form1120s_schedule_m2({"a": cols["a"]}, reviewed=True)
    with pytest.raises(ValueError, match="line 7 is missing"):
        bad = dict(cols)
        bad["a"] = dict(cols["a"])
        del bad["a"]["7"]
        b.form1120s_schedule_m2(bad, reviewed=True)
    with pytest.raises(ValueError, match="figured here"):
        bad = dict(cols)
        bad["a"] = dict(cols["a"], **{"8": "123"})
        b.form1120s_schedule_m2(bad, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_schedule_m2(cols, reviewed=False)


def test_1120s_k1_and_summary():
    boxes = amounts(b.F1120S_K1_BOXES, **{"1": "120", "5a": "10"})
    r = b.form1120s_k1(boxes, reviewed=True)
    mark_tied(r)
    assert r["lines"]["1"] == DD("120.00")
    assert r["lines"]["5a"] == DD("10.00")
    with pytest.raises(ValueError, match="box 17 is missing"):
        missing = dict(boxes)
        del missing["17"]
        b.form1120s_k1(missing, reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_k1(boxes, reviewed=False)
    a = b.form1120s_k1(amounts(b.F1120S_K1_BOXES, **{"1": "70", "5a": "6"}), reviewed=True)
    c = b.form1120s_k1(amounts(b.F1120S_K1_BOXES, **{"1": "50", "5a": "4"}), reviewed=True)
    summary = b.form1120s_k1_summary({"a": a, "c": c}, line22="120", reviewed=True)
    mark_tied(summary)
    assert summary["lines"]["1"] == DD("120.00")
    assert summary["lines"]["5a"] == DD("10.00")
    assert summary["shareholder_count"] == 2
    with pytest.raises(ValueError, match="box 1 total"):
        b.form1120s_k1_summary({"a": a, "c": c}, line22="100", reviewed=True)
    with pytest.raises(ValueError, match="at least one shareholder"):
        b.form1120s_k1_summary({}, line22="0", reviewed=True)
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120s_k1_summary({"a": a}, line22="70", reviewed=False)


def test_1120h_return_single_page_header_and_tests():
    lines = amounts(b.F1120H, **{"2": "1100", "23a": "400"})
    r = b.form1120h_return(lines, timeshare=False, association_type="residential", qualifies=True,
                           reviewed=True, exempt_function_income="1700", test_expenditures="900",
                           total_expenditures="1000", tax_exempt_interest="0",
                           credited_to_2027="40", refunded="60")
    mark_tied(r)
    assert b.FORM1120H_PAGES == 1
    assert r["page_count"] == 1
    assert r["lines"]["20"] == DD("300.00")
    assert r["lines"]["24"] == DD("0.00")
    assert r["lines"]["25"] == DD("100.00")
    assert r["lines"]["26a"] == DD("40.00")
    assert r["lines"]["26b"] == DD("60.00")
    assert r["header"] == {"A": "residential", "B": DD("1700.00"), "C": DD("900.00"),
                           "D": DD("1000.00"), "E": DD("0.00")}
    assert r["tests"]["60pct_test_percent"] == DD("60.71")
    assert r["tests"]["90pct_test_percent"] == DD("90.00")
    with pytest.raises(ValueError, match="lines 26a and 26b"):
        b.form1120h_return(lines, timeshare=False, qualifies=True, reviewed=True,
                           exempt_function_income="1700", test_expenditures="900",
                           total_expenditures="1000", tax_exempt_interest="0",
                           credited_to_2027="40", refunded="50")
    with pytest.raises(ValueError, match="under 60%"):
        b.form1120h_return(lines, timeshare=False, qualifies=True, reviewed=True,
                           exempt_function_income="500", test_expenditures="900",
                           total_expenditures="1000", tax_exempt_interest="0")
    with pytest.raises(ValueError, match="under 90%"):
        b.form1120h_return(lines, timeshare=False, qualifies=True, reviewed=True,
                           exempt_function_income="1700", test_expenditures="800",
                           total_expenditures="1000", tax_exempt_interest="0")
    with pytest.raises(ValueError, match="disagrees with timeshare"):
        b.form1120h_return(lines, timeshare=True, association_type="residential", qualifies=True,
                           reviewed=True, exempt_function_income="1700", test_expenditures="900",
                           total_expenditures="1000", tax_exempt_interest="0")
    with pytest.raises(ValueError, match="header line B is missing"):
        b.form1120h_return(lines, timeshare=False, qualifies=True, reviewed=True,
                           test_expenditures="900", total_expenditures="1000",
                           tax_exempt_interest="0")
    with pytest.raises(ValueError, match="reviewed"):
        b.form1120h_return(lines, timeshare=False, qualifies=True, reviewed=False,
                           exempt_function_income="1700", test_expenditures="900",
                           total_expenditures="1000", tax_exempt_interest="0")


def test_1065_schedule_k_takes_a_rental_loss():
    items = amounts(b.F1065_K_AMOUNT, **{"1": "100", "3a": "10", "3b": "30"})
    r = b.form1065_schedule_k(items, reviewed=True, line23="100", line10="0")
    assert r["lines"]["3c"] == DD("-20.00")
    assert r["analysis"]["line1"] == DD("80.00")


def test_m1_itemizes_amounts_beyond_the_printed_examples():
    # Penalties belong on line 4 but are neither depreciation nor travel.
    r = b.form1065_schedule_m1({"1": "100", "2": "0", "3": "0", "4a": "5", "4b": "6", "4_other": "9",
                                "6a": "2", "6_other": "3", "7a": "4", "7_other": "1"}, reviewed=True)
    assert (r["lines"]["4"], r["lines"]["6"], r["lines"]["7"]) == (DD("20.00"), DD("5.00"), DD("5.00"))
    assert r["lines"]["9"] == DD("110.00")
    r = b.form1120s_schedule_m1({"1": "100", "2": "0", "3a": "5", "3b": "6", "3_other": "9",
                                 "5a": "2", "5_other": "3", "6a": "4", "6_other": "1"}, reviewed=True)
    assert r["lines"]["8"] == DD("110.00")


def test_m1_line_total_alone_is_not_labelled_depreciation():
    r = b.form1065_schedule_m1({"1": "0", "2": "0", "3": "0", "4": "9", "6": "0", "7": "0"}, reviewed=True)
    assert r["lines"]["4a"] == DD("0.00") and r["lines"]["4_other"] == DD("9.00")
    r = b.form1120s_schedule_m1({"1": "0", "2": "0", "3": "0", "5": "8", "6": "7"}, reviewed=True)
    assert r["lines"]["5a"] == DD("0.00") and r["lines"]["6_other"] == DD("7.00")


def test_1065_schedule_b_questions_with_a_second_box():
    r = b.form1065_schedule_b({"8": {"yes": True, "country": "Canada"}, "14": {"yes": "yes", "count": "2"}},
                              reviewed=True)
    assert r["lines"]["8"] == {"yes": True, "country": "Canada"}
    assert r["lines"]["14"] == {"yes": True, "count": 2}
