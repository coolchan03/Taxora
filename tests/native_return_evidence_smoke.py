"""Native Tk evidence window smoke using detached synthetic test responses.

The storage adapter is separately exercised against real SQLite in
test_return_evidence. Native widget tests do not open taxpayer files.
"""
from pathlib import Path
from copy import deepcopy
import json,time
from unittest.mock import patch

def run(base):
    import tkinter as tk
    from taxora import return_store
    from taxora.workpaper_viewer import WorkpaperViewer
    from taxora.reviewed_return_binding import inspect_store,preview,attach,replay
    from test_reviewed_return_binding import memory_store,create,args,request
    from taxora.individual_payroll import digest
    with memory_store(return_store) as store:
        s=create(store);q=request(s);before=inspect_store(store);p=preview(store,*args(s,q))
        a=attach(store,*args(s,q));after=inspect_store(store);r=replay(store,s["return_id"],a["record_id"])
    head=before["returns"][0];pin=digest(q)
    root=tk.Tk();root.withdraw();work=None;viewer=None;checks=[]
    def wait():
        deadline=time.monotonic()+35
        while viewer.current_operation is not None and time.monotonic()<deadline:
            root.update();time.sleep(.025)
        root.update()
        assert viewer.current_operation is None,"Native evidence operation timed out"
    def output():return viewer.output.get("1.0","end")
    try:
        work=WorkpaperViewer(root,base,show=False)
        work.open_return_evidence();viewer=work._return_evidence_viewer
        assert viewer.attach_button.instate(["disabled"]) and viewer.preview_button.instate(["disabled"])
        work.open_return_evidence();assert work._return_evidence_viewer is viewer
        checks.append("native launcher opens one evidence window")
        calls=[]
        def operate(mode,*pos,**kw):
            calls.append((mode,pos,kw))
            return deepcopy({"preview":p,"attach":a,"replay":r}[mode])
        with patch("taxora.return_evidence_viewer.inspect_file",side_effect=[deepcopy(before),deepcopy(after)]),patch(
            "taxora.return_evidence_viewer.operate_file",side_effect=operate):
            with patch("taxora.return_evidence_viewer.filedialog.askopenfilename",return_value=str(base/"synthetic.taxora")):
                viewer.open_database()
            wait()
            assert viewer.head["return_id"]==s["return_id"]
            assert viewer.snapshot_text.get()==head["snapshot_digest"]
            checks.append("select database and inspect exact return snapshot")
            with patch("taxora.return_evidence_viewer.filedialog.askopenfilename",return_value=str(base/"review.json")):
                viewer.open_request()
            viewer.expected.set("invalid");root.update()
            assert viewer.preview_button.instate(["disabled"]) and not calls
            viewer.expected.set(pin);root.update()
            assert viewer.preview_button.instate(["!disabled"]) and viewer.attach_button.instate(["disabled"])
            viewer.preview_button.invoke();wait()
            assert "Preview only (not saved)" in output() and viewer.attach_button.instate(["!disabled"])
            assert calls[0][0]=="preview" and calls[0][2]["snapshot_digest"]==s["digest"]
            assert calls[0][2]["review_digest"]==pin
            checks.append("digest-bound preview enables explicit attachment only after recomputation")
            viewer.expected.set("0"*64);root.update()
            assert viewer.attach_button.instate(["disabled"]) and "Preview only" not in output()
            viewer.expected.set(pin);viewer.preview_button.invoke();wait()
            with patch("taxora.return_evidence_viewer.messagebox.askyesno",return_value=False):
                viewer.attach_button.invoke()
            assert [m for m,_,_ in calls]==["preview","preview"]
            checks.append("changed digest invalidates preview and canceled save has no side effect")
            with patch("taxora.return_evidence_viewer.messagebox.askyesno",return_value=True):
                viewer.attach_button.invoke()
            wait()
            assert calls[-1][0]=="attach" and calls[-1][2]["expected_revision"]==1
            assert viewer.head["revision"]==2 and viewer.records.exists(a["record_id"])
            assert viewer.attach_button.instate(["disabled"]) and "Saved evidence" in output()
            checks.append("confirmed attachment refreshes head and displays retained evidence")
            viewer.records.selection_set(a["record_id"]);viewer._controls()
            assert viewer.replay_button.instate(["!disabled"])
            viewer.replay_button.invoke();wait()
            assert calls[-1][0]=="replay" and calls[-1][2]["record_id"]==a["record_id"]
            assert "Current revision requires review: Yes" in output() and "No posting, approval or filing authorization." in output()
            checks.append("historical replay shows original receipt and current revision review requirement")
        viewer.close();assert viewer.closed
        checks.append("evidence window closes cleanly")
        return {"status":"passed","checks":checks,"tk_version":str(root.tk.call("info","patchlevel")),
                "backend":"detached synthetic responses; separate real-file adapter tests"}
    finally:
        if viewer is not None and not viewer.closed:viewer.close()
        if work is not None and not work.closed:work.close()
        root.destroy()

if __name__=="__main__":
    print(json.dumps(run(Path(__file__).resolve().parents[1]/"examples"),indent=2),flush=True)
