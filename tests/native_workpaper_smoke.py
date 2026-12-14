"""Opt-in native Tk smoke: use bundled synthetic inputs only, never client files."""
from pathlib import Path
import json,sys,time
from unittest.mock import patch

def run(base):
    import tkinter as tk
    from taxora.workpaper_viewer import WorkpaperViewer,EXAMPLES
    root=tk.Tk();root.withdraw();viewer=None
    checks=[]
    def wait():
        deadline=time.monotonic()+45
        while viewer.pending is not None and time.monotonic()<deadline:
            root.update()
            time.sleep(.025)
        root.update()
        assert viewer.pending is None,"Native calculation did not finish"
    def group(name):
        return [i for i in viewer.lines.get_children() if viewer.lines.item(i,"text")==name]
    try:
        viewer=WorkpaperViewer(root,base,show=False)
        assert len(viewer.combo["values"])==len(EXAMPLES)==27
        key="linked-k1-income-portfolio";e=EXAMPLES[key]
        viewer.choice.set(e["label"]);viewer.calculate()
        assert viewer.button.instate(["disabled"]) and viewer.open_button.instate(["disabled"])
        wait()
        assert viewer.display is not None and viewer.result_mode=="synthetic"
        assert dict(viewer.display.summary)["Adjusted gross income"]=="$26,050.00"
        g=group("Form 1040 - Income and AGI")
        assert len(g)==1
        assert any(viewer.lines.item(i,"text")=="11a" and viewer.lines.item(i,"values")[-1]=="$26,050.00"
                   for i in viewer.lines.get_children(g[0]))
        checks.append("synthetic calculation and real Treeview rows")
        viewer.filter.set("Social Security benefits worksheet");root.update()
        assert len(group("Social Security benefits worksheet"))==1
        assert not group("Form 1040 - Income and AGI")
        viewer.filter.set("");root.update()
        checks.append("live search and reset")
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value=str(base/e["file"])),patch(
            "taxora.workpaper_viewer.simpledialog.askstring",return_value=e["review_digest"]):
            viewer.open_reviewed()
        wait()
        assert viewer.result_mode=="external" and viewer.display is not None
        assert "Integrity check only" in viewer.source_mode.get()
        assert any(viewer.review.item(i,"text")=="PACKAGE.INTEGRITY_ONLY" for i in viewer.review.get_children())
        assert any(viewer.sources.item(i,"text")=="Imported canonical request SHA-256" and
                   viewer.sources.item(i,"values")[0]==e["review_digest"] for i in viewer.sources.get_children())
        assert viewer.open_button.instate(["!disabled"])
        checks.append("external import, asynchronous recomputation and integrity evidence")
        viewer.clear_results();root.update()
        assert viewer.display is None and not viewer.lines.get_children() and not viewer.review.get_children() and not viewer.sources.get_children()
        checks.append("clear imported results")
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value=str(base/e["file"])),patch(
            "taxora.workpaper_viewer.simpledialog.askstring",return_value="0"*64):
            viewer.open_reviewed()
        wait()
        assert viewer.display is None and viewer.summary.get()=="Calculation unavailable"
        assert not viewer.lines.get_children() and viewer.open_button.instate(["!disabled"])
        checks.append("digest mismatch clears stale results and re-enables controls")
        viewer.close();assert viewer.closed
        checks.append("close cancels window lifecycle")
        return {"status":"passed","checks":checks,"tk_version":str(root.tk.call("info","patchlevel"))}
    finally:
        if viewer is not None and not viewer.closed:viewer.close()
        root.destroy()

if __name__=="__main__":
    project=Path(__file__).resolve().parents[1]
    result=run(project/"examples")
    print(json.dumps(result,indent=2),flush=True)
