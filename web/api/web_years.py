"""Other years, states and the desktop's JSON workpaper routes. Each call goes to the desktop module unchanged."""
import contextlib
import io
import os
from pathlib import Path

from taxora import entry_states, print_states, screens_2026
from taxora.prior_years import engine
from taxora.release_scope import STATES_ENV_VAR
from taxora_web import method

OUT = Path("/tmp/out")
FORMS_2026 = Path("/tmp/forms2026")

# Desktop command-line routes that take one JSON file (taxora/__main__.py).
ROUTES = ("individual-workpaper", "employment-tax", "corporate-workpaper", "corporate-return-chain", "corporate-package",
          "hoa-return", "scorp-allocation", "shareholder-basis", "partnership-allocation", "partnership-basis", "form1065",
          "form1065-schedules", "form1065-print", "form1120s-print", "form8990", "form3800-detail", "la-credits",
          "loss-limitations", "excess-business-loss", "individual-nol", "linked-k1", "linked-k1-basis", "linked-k1-loss",
          "linked-k1-nol", "linked-k1-income", "linked-k1-tax", "reviewed-package", "calculate")


@method
def screens_2026_list():
    return [{"key": key, "title": s.title, "printable": bool(s.print_form)} for key, s in screens_2026.SCREENS.items()]


@method
def screens_2026_fields(key):
    return [{"name": f.name, "label": f.caption, "kind": f.kind, "choices": list(f.choices)}
            for section in screens_2026.sections_for(key) for f in section.fields]


@method
def screens_2026_run(key, values):
    result = screens_2026.calculate(key, values)
    return {"text": screens_2026.describe(result), "printable": bool(screens_2026.SCREENS[key].print_form)}


@method
def screens_2026_pdf(key, values):
    pdf, manifest = screens_2026.review_pdf(key, screens_2026.calculate(key, values), FORMS_2026)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "review-2026.pdf"
    target.write_bytes(pdf)
    return {"path": str(target), "manifest": manifest}


@method
def prior_years_list():
    return {"years": list(engine.YEARS), "statuses": list(engine.STATUSES)}


@method
def prior_year_1040(year, status, data):
    """data: the keyword arguments of prior_years.engine.form1040; schedule_b/c/se entries are computed by the engine first."""
    args = dict(data)
    if "schedules" in args:
        args["schedules"] = {int(k): v for k, v in args["schedules"].items()}
    if "schedule_b" in args:
        args["schedule_b_result"] = engine.schedule_b(year, **args.pop("schedule_b"))
    if "schedule_c" in args:
        args["schedule_c_results"] = [engine.schedule_c(year, **c) for c in args.pop("schedule_c")]
    if "schedule_se" in args:
        args["schedule_se_results"] = [engine.schedule_se(year, **s) for s in args.pop("schedule_se")]
    return engine.form1040(year, status, **args)


@contextlib.contextmanager
def _states(enabled):
    """The desktop's TAXORA_STATES switch, on only for this call and only when the user turned states on."""
    before = os.environ.get(STATES_ENV_VAR)
    if enabled:
        os.environ[STATES_ENV_VAR] = "1"
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(STATES_ENV_VAR, None)
        else:
            os.environ[STATES_ENV_VAR] = before


@method
def state_list():
    return [{"key": k, "label": f.label, "unverified": f.code in entry_states.UNVERIFIED,
             "printable": bool(print_states.printable(k))} for k, f in entry_states.FORMS.items()]


@method
def state_fields(key, enabled):
    with _states(enabled):
        data = print_states.printable(key)
        return {"fields": [vars(f) for f in entry_states.fields(key)],
                "template": None if data is None else {"file": data["file"], "url": data["url"]}}


@method
def state_compute(key, values, enabled):
    with _states(enabled):
        return {"rows": entry_states.result_rows(entry_states.compute(key, values)), "label": entry_states.FORMS[key].label}


@method
def state_pdf(key, values, template, enabled):
    with _states(enabled):
        result = entry_states.compute(key, values)
        pdf, printed = print_states.fill(key, template, result)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "state.pdf"
    target.write_bytes(pdf)
    return {"path": str(target), "printed": printed,
            "missed": sorted(set(print_states.line_values(result)) - set(printed))}


@method
def routes():
    return list(ROUTES)


@method
def run_route(route, text, review_digest):
    from taxora.__main__ import main
    if route not in ROUTES:
        raise ValueError("Unknown workpaper route.")
    source = Path("/tmp/workpaper.json")
    source.write_text(text, encoding="utf-8")
    argv = [f"--{route}", str(source), "--workspace", "/tmp/cli"]
    if review_digest.strip():
        argv += ["--review-digest", review_digest.strip()]
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
    except SystemExit as exc:
        code = exc.code
    finally:
        source.unlink(missing_ok=True)
    if code:
        raise ValueError(err.getvalue().strip() or out.getvalue().strip() or "The engine refused the workpaper.")
    return {"output": out.getvalue()}
