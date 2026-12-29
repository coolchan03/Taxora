"""Attach reviewed calculation evidence to immutable synthetic return versions.

A reviewed request must name the exact permanent client, return, tax year,
filing status, and SHA-256 of its historical source version. Attachments
are metadata-only new revisions, never posting calculation values or
approving a return. Historical replay verifies the stored request, source
version, attachment revision and recomputed result. No live taxpayer data.
"""
from taxora.diagnostics import DiagnosticError
from copy import deepcopy
from pathlib import Path
import json,sys,sqlite3
from .individual_payroll import digest
from .reviewed_package import decode,calculate_bytes,normalize_digest,ReviewedPackageError,LIMIT_BYTES,read_request_file
from .return_store import ReturnStore,NATIVE_SCHEME,StorageError

SCHEMA="taxora/return-review-receipt/1"
KEY="_reviewed_workpapers"
LIMIT_RECORDS=32
LIMIT_TOTAL=4*1024*1024
SUPPORTED={
    "taxora/reviewed-linked-k1/1",
    "taxora/reviewed-linked-k1-income/1",
    "taxora/reviewed-linked-k1-tax/1",
    "taxora/reviewed-individual-nol/1",
}
STATUSES={"single","mfj","mfs","hoh","qss"}
RECEIPT_KEYS={"schema","client_id","return_id","tax_year","filing_status","source_revision",
              "source_snapshot_digest","attachment_revision","request_schema","request_digest",
              "result_schema","result_digest","component_reconciled","can_finalize","can_file","can_efile"}

class ReviewBindingError(DiagnosticError):
    default_form = 'Reviewed return binding'
    default_fix = 'Supply valid stored reviewed workpaper JSON as named in the message.'
def _need(ok,msg):
    if not ok:raise ReviewBindingError(msg)

def _encode(q):
    try:return json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise ReviewBindingError("Invalid stored reviewed workpaper JSON.") from None

def _hash(v):
    try:return normalize_digest(v)
    except ReviewedPackageError:raise ReviewBindingError("An independently reviewed SHA-256 is required.") from None

def _store(store):
    _need(isinstance(store,ReturnStore) and store.client["synthetic"] is True,
          "Only the synthetic versioned return store is supported.")

def _scope(s):
    _need(type(s) is dict and s.get("digest_scheme")==NATIVE_SCHEME,
          "Select a native immutable return revision; legacy migrated versions require review.")
    i=s["identity"];data=s["data"]
    _need(i.get("tax_year")==2025 and i.get("jurisdiction")=="US" and i.get("primary_form")=="1040"
          and i.get("period_kind")=="calendar" and i.get("filing_kind")=="original"
          and i.get("confirmed") is True and not s.get("identity_issues"),
          "Select a confirmed 2025 original calendar-year federal individual return.")
    _need(type(data) is dict and type(data.get("filing_status")) is str and data["filing_status"] in STATUSES,
          "An explicit stored individual filing status is required.")
    return data["filing_status"]

def _records(data):
    records=data.get(KEY,[])
    _need(type(records) is list and len(records)<=LIMIT_RECORDS and len(_encode(records))<=LIMIT_TOTAL,
          "Invalid or oversized reviewed-workpaper attachment inventory.")
    used=set()
    for row in records:
        _need(type(row) is dict and set(row)=={"record_id","receipt","request"}
              and type(row["receipt"]) is dict and set(row["receipt"])==RECEIPT_KEYS
              and type(row["request"]) is dict,"Invalid stored reviewed-workpaper record.")
        receipt=row["receipt"]
        _need(receipt["schema"]==SCHEMA and type(receipt["source_revision"]) is int and receipt["source_revision"]>=1
              and receipt["attachment_revision"]==receipt["source_revision"]+1
              and type(receipt["component_reconciled"]) is bool
              and all(receipt[k] is False for k in ("can_finalize","can_file","can_efile")),
              "Invalid stored review receipt.")
        _need(row["record_id"]==digest({"receipt":receipt,"request":row["request"]})
              and row["record_id"] not in used,"Duplicate or altered stored review receipt.")
        _need(type(receipt["request_schema"]) is str and receipt["request_schema"] in SUPPORTED
              and type(receipt["result_schema"]) is str
              and row["request"].get("schema")==receipt["request_schema"]
              and receipt["request_digest"]==digest(row["request"])
              and _hash(receipt["source_snapshot_digest"])==receipt["source_snapshot_digest"]
              and _hash(receipt["result_digest"])==receipt["result_digest"],
              "Stored request or receipt digests do not reconcile.")
        used.add(row["record_id"])
    return records

def _current(store,return_id,expected_revision,expected_snapshot_digest):
    _store(store)
    _need(type(expected_revision) is int and expected_revision>=1,"Positive expected return revision required.")
    expected=_hash(expected_snapshot_digest)
    s=store.get_return(return_id)
    _need(s is not None and s["revision"]==expected_revision and s["digest"]==expected,
          "Return revision or snapshot digest changed; reload before reviewing.")
    _scope(s)
    _records(s["data"])
    return s

def _compute(snapshot,raw,expected_request_digest):
    status=_scope(snapshot);h=_hash(expected_request_digest)
    try:
        q=decode(raw,h)
        _need(q["schema"] in SUPPORTED,"This workpaper has no supported explicit individual return binding.")
        expected={"client_id":snapshot["client_id"],"return_id":snapshot["return_id"],
                  "tax_year":2025,"filing_status":status,"revision_id":snapshot["digest"]}
        _need(all(q.get(k)==v for k,v in expected.items()),
              "Reviewed request does not identify the exact stored client, return, filing status and revision digest.")
        # Canonical storage/replay must remain within the same strict size limit.
        _need(len(_encode(q))<=LIMIT_BYTES,"Canonical reviewed request exceeds the package size limit.")
        result=calculate_bytes(raw,h)
    except ReviewedPackageError as exc:raise ReviewBindingError(str(exc)) from None
    _need(all(result.get(k)==v for k,v in expected.items()) and
          type(result.get("component_reconciled")) is bool and type(result.get("schema")) is str,
          "Unexpected recomputed return identity or review result.")
    receipt={"schema":SCHEMA,"client_id":snapshot["client_id"],"return_id":snapshot["return_id"],
        "tax_year":2025,"filing_status":status,"source_revision":snapshot["revision"],
        "source_snapshot_digest":snapshot["digest"],"attachment_revision":snapshot["revision"]+1,
        "request_schema":q["schema"],"request_digest":h,"result_schema":result["schema"],
        "result_digest":digest(result),"component_reconciled":result["component_reconciled"],
        "can_finalize":False,"can_file":False,"can_efile":False}
    record={"receipt":receipt,"request":q}
    return {"record_id":digest(record),**record},result

def _assert_head(store,s):
    now=store.get_return(s["return_id"])
    _need(now is not None and now["revision"]==s["revision"] and now["digest"]==s["digest"],
          "Return changed while the workpaper was being recomputed.")

def preview(store,return_id,expected_revision,expected_snapshot_digest,raw,expected_request_digest):
    """Read-only preview; result and attachment receipt are not yet saved."""
    s=_current(store,return_id,expected_revision,expected_snapshot_digest)
    row,result=_compute(s,raw,expected_request_digest)
    _assert_head(store,s)
    return {"attachment_saved":False,"record_id":row["record_id"],"receipt":row["receipt"],
            "result":result,"can_finalize":False,"can_file":False,"can_efile":False}

def attach(store,return_id,expected_revision,expected_snapshot_digest,raw,expected_request_digest):
    """Explicit metadata-only save; recompute, then use store revision CAS."""
    s=_current(store,return_id,expected_revision,expected_snapshot_digest)
    row,result=_compute(s,raw,expected_request_digest)
    data=deepcopy(s["data"]);old=_records(data)
    for existing in old:_historical_origin(store,s,existing)
    _need(len(old)<LIMIT_RECORDS and all(x["record_id"]!=row["record_id"] for x in old),
          "Reviewed-workpaper attachment limit or duplicate record.")
    data[KEY]=old+[row]
    _records(data)
    _assert_head(store,s)
    # A concurrent edit between _assert_head and save_return is rejected by
    # ReturnStore's transactional compare-and-swap, not silently overwritten.
    saved=store.save_return(return_id,data,expected_revision=expected_revision)
    _need(saved["revision"]==row["receipt"]["attachment_revision"] and saved["data"]==data,
          "Unexpected saved review metadata revision.")
    return {"attachment_saved":True,"record_id":row["record_id"],"receipt":row["receipt"],
            "attached_snapshot_digest":saved["digest"],"result":result,
            "can_finalize":False,"can_file":False,"can_efile":False}

def _substantive(data):return {k:v for k,v in data.items() if k!=KEY}

def _historical_origin(store,head,row):
    receipt=row["receipt"];return_id=head["return_id"]
    _need(receipt["return_id"]==return_id and receipt["client_id"]==head["client_id"]
          and receipt["attachment_revision"]<=head["revision"],
          "Review receipt belongs to a different return, client or future revision.")
    source=store.get_return(return_id,receipt["source_revision"])
    saved=store.get_return(return_id,receipt["attachment_revision"])
    _need(source is not None and saved is not None and source["digest"]==receipt["source_snapshot_digest"],
          "Historical source or attachment version is missing or differs.")
    _scope(source);_scope(saved)
    _need(saved["identity"]==source["identity"] and _substantive(saved["data"])==_substantive(source["data"])
          and _records(saved["data"])==_records(source["data"])+[row],
          "Stored attachment was not a metadata-only addition to its source version.")
    return source,saved

def inspect_store(store):
    """Return eligible source anchors and retained receipt metadata only."""
    _store(store);result=[]
    for head in store.list_returns(tax_year=2025):
        try:status=_scope(head)
        except ReviewBindingError:continue
        rows=[]
        for row in _records(head["data"]):
            source,_=_historical_origin(store,head,row)
            rows.append({"record_id":row["record_id"],"receipt":deepcopy(row["receipt"]),
                "head_substantive_payload_matches_source":head["identity"]==source["identity"] and
                    _substantive(head["data"])==_substantive(source["data"]),
                "requires_current_revision_review":head["digest"]!=source["digest"]})
        _assert_head(store,head)
        result.append({"return_id":head["return_id"],"client_id":head["client_id"],"revision":head["revision"],
                       "snapshot_digest":head["digest"],"filing_status":status,"tax_year":2025,"records":rows})
    return {"schema":"taxora/synthetic-return-review-inventory/1","returns":result,
            "can_finalize":False,"can_file":False,"can_efile":False}

def replay(store,return_id,record_id):
    """Recompute a retained attachment from its exact immutable source.

    A matching substantive payload does not authorize current-head use:
    the receipt always describes the original source revision.
    """
    _store(store);rid=_hash(record_id)
    head=store.get_return(return_id)
    _need(head is not None,"Return is absent.")
    _scope(head)
    matches=[r for r in _records(head["data"]) if r["record_id"]==rid]
    _need(len(matches)==1,"Reviewed workpaper is not present at this return head.")
    row=matches[0];receipt=row["receipt"]
    source,saved=_historical_origin(store,head,row)
    recomputed,result=_compute(source,_encode(row["request"]),receipt["request_digest"])
    _need(recomputed==row,"Historical request or calculation version differs; review again.")
    _assert_head(store,head)
    return {"attachment_saved":True,"record_id":rid,"receipt":receipt,
            "attached_snapshot_digest":saved["digest"],"head_revision":head["revision"],
            "head_snapshot_digest":head["digest"],
            "head_substantive_payload_matches_source":head["identity"]==source["identity"] and
                _substantive(head["data"])==_substantive(source["data"]),
            "requires_current_revision_review":head["digest"]!=source["digest"],
            "result":result,"can_finalize":False,"can_file":False,"can_efile":False}


def _database_path(database):
    _need(database is not None,"Select an existing synthetic return database.")
    try:p=Path(database)
    except (TypeError,ValueError):raise ReviewBindingError("Select an existing synthetic return database.") from None
    _need(not p.is_symlink() and p.suffix.lower()==".taxora" and p.is_file(),
          "Select an existing ordinary synthetic .taxora return database.")
    return p

def inspect_file(database):
    p=_database_path(database)
    try:
        with ReturnStore(p) as store:return inspect_store(store)
    except StorageError as exc:raise ReviewBindingError(str(exc)) from None
    except sqlite3.Error:raise ReviewBindingError("Synthetic return database inspection failed.") from None

def operate_file(operation,database,return_id,*,request_path=None,expected_revision=None,
                 snapshot_digest=None,review_digest=None,record_id=None):
    """Explicit adapter for existing synthetic versioned client files."""
    _need(operation in ("preview","attach","replay") and type(return_id) is str and bool(return_id.strip()),
          "Explicit operation, return database and return ID are required.")
    p=_database_path(database)
    if operation=="replay":
        _need(record_id is not None and request_path is None and expected_revision is None
              and snapshot_digest is None and review_digest is None,
              "Replay requires only the database, return ID and saved record ID.")
        _hash(record_id)
    else:
        _need(request_path is not None and type(expected_revision) is int and expected_revision>=1
              and snapshot_digest is not None and review_digest is not None and record_id is None,
              "Preview/attach requires the request, database, return ID, expected revision and both digests.")
        _hash(snapshot_digest);_hash(review_digest)
    try:
        if operation!="replay":raw=read_request_file(request_path)
        with ReturnStore(p) as store:
            if operation=="replay":return replay(store,return_id,record_id)
            fn=preview if operation=="preview" else attach
            return fn(store,return_id,expected_revision,snapshot_digest,raw,review_digest)
    except (StorageError,ReviewedPackageError) as exc:
        raise ReviewBindingError(str(exc)) from None
    except sqlite3.Error:raise ReviewBindingError("Synthetic return database operation failed.") from None
