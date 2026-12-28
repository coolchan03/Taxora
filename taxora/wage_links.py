"""2025 W-2 controls. Use each wage statement once federally and each state row once."""
from decimal import Decimal
from .diagnostics import refuse
from .money import money
from .state_transfers import RESIDENT
from .release_scope import states_active
from .entry_states import fields

DESTINATIONS = {k:"withholding" for k in RESIDENT if k != "IN IT-40"}
DESTINATIONS.update({
    "HI N-11":"withholding", "NC D-400":"nc_withholding", "NJ NJ-1040":"withholding",
    "NM PIT-1":"withholding", "RI RI-1040":"withholding", "SC SC1040":"sc_withholding",
    "VA Form 760":"line19a_va_withholding", "WV IT-140":"withholding",
    "AL Form 40NR":"withholding", "MD Form 515":"withholding", "WI Form 1NPR":"withholding",
    "KY Form 740-NP":"line_31a_withholding", "OK Form 511":"line_21_withholding",
    "DE PIT-NON":"line_49_withholding", "OR Form OR-40-N":"line_58_oregon_withholding",
    "OR Form OR-40-P":"line_57_oregon_withholding", "AZ Form 140PY":"line_63_withholding",
    "MT Form 2":"w2_withholding", "NE Form 1040N":"w2_withholding", "NY IT-201":"state_withholding",
    "MS Form 80-105":"withholding", "MS Form 80-205":"withholding",
    "CA Form 540NR":"withholding", "HI N-15":"withholding", "MD Form 505":"withholding",
    "CT CT-1040NR/PY":"withholding", "NJ NJ-1040NR":"withholding",
    "RI RI-1040NR":"withholding", "SC SC1040 with Schedule NR":"sc_withholding",
    "OK Form 511-NR":"line_24_withholding", "AZ Form 140NR":"line_62_withholding"})


def need(ok, field, message):
    if not ok:
        raise refuse("W-2",field,message,"Reconcile reviewed wages and withholding to the selected returns.")


def amount(value):
    n = money(value)
    need(n >= 0, "Amount", "Use nonnegative reviewed amounts.")
    return n


def put(target,key,value,label):
    if key in target:
        need(money(target[key]) == value,label,"Entered amount differs from the statement total.")
    target[key] = format(value,".2f")


def wages(federal, states, records, year):
    need(year == 2025 and type(records) is list and records, "Year","Supply 2025 W-2 statements.")
    need(federal.get("filing_status")=="single","Filer","Single-filer wage bridge only. Review spouse splits separately.")
    need(type(federal.get("lines")) is dict,"Federal","Federal lines are required.")
    ms_rows = []
    totals = {"1z":Decimal("0.00"),"25d":Decimal("0.00")}
    local, ids, trace, used = {}, set(), [], {}
    city = {}
    for doc in records:
        need(type(doc) is dict and set(doc)=={"id","year","box1","box2","states","reviewed"}
             and doc["reviewed"] is True and type(doc["year"]) is int and doc["year"]==year,
             "Review","Require one reviewed 2025 record for each W-2.")
        name = doc["id"]
        need(type(name) is str and name.strip() and name.strip() not in ids,"ID","Duplicate or missing W-2 reference.")
        ids.add(name.strip())
        for key, dest in (("box1","1z"),("box2","25d")):
            value = amount(doc[key])
            totals[dest] += value
            trace.append({"from":name+" "+key,"to":"1040 "+dest,"amount":format(value,".2f")})
        need(type(doc["states"]) is list,"15","State entries must be a list.")
        seen = set()
        for row in doc["states"]:
            need(type(row) is dict and set(row) in ({"box15","box16","box17","return"}, {"box15","box16","box17","return","local"}),
                 "15-17","Each row requires the state, state wages, withholding and destination.")
            code, form = row["box15"], row["return"]
            need(type(form) is str and form in DESTINATIONS and form[:2]==code and form in states
                 and type(states[form]) is dict,"15","State must match an explicitly selected supported draft.")
            need(code not in seen and used.setdefault(code,form)==form,"15","Duplicate state or conflicting destination.")
            seen.add(code)
            if "local" in row:
                need(form=="NY IT-201" and type(row["local"]) is dict and row["local"]
                     and row["local"].keys() <= {"NYC","Yonkers"},"19","Only NYC and Yonkers IT-201 amounts are supported.")
                for place, raw in row["local"].items():
                    local_field = place.lower()+"_withholding"
                    withheld = amount(raw)
                    city[local_field] = city.get(local_field,Decimal("0.00")) + withheld
                    trace.append({"from":name+" box19 "+place,"to":form+" "+local_field,
                                  "amount":format(withheld,".2f")})
            dest = DESTINATIONS[form]
            value = amount(row["box17"])
            if code=="MS":
                ms_rows.append((name.strip(),value))
            local[form] = local.get(form,Decimal("0.00")) + value
            trace.append({"from":name+" box17","to":form+" "+dest,"amount":format(value,".2f"),
                          "state_wages_for_review":format(amount(row["box16"]),".2f")})
    lines = dict(federal["lines"])
    for key, value in totals.items():
        put(lines,key,value,"1040 "+key)
    out = dict(states)
    for form, value in local.items():
        dest = DESTINATIONS[form]
        if states_active():
            need(any(f.name==dest and f.kind=="text" for f in fields(form)),dest,"Destination is unavailable.")
        out[form] = dict(states[form])
        put(out[form], dest, value, form)
    if ms_rows:
        draft = out[used["MS"]]
        need(not any(k=="statements_107" or k.startswith("statements_107.") for k in draft),
             "80-107","Do not supply Form 80-107 twice.")
        for i, (name,value) in enumerate(ms_rows,1):
            prefix = f"statements_107.{i}."
            draft[prefix+"statement_id"] = name
            draft[prefix+"kind"] = "W-2"
            draft[prefix+"ms_withholding"] = format(value,".2f")
    for name, value in city.items():
        put(out["NY IT-201"], name, value, "NY IT-201 "+name)
    return dict(federal, lines=lines), out, trace
