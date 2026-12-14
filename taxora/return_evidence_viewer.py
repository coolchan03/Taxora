"""Explicit synthetic return evidence inventory and native review window.

No discovery of taxpayer files. Inspection exposes only eligible immutable
return identities and review receipt metadata. Preview cannot save; attach
requires an exact successful preview plus a separate user confirmation.
"""
from pathlib import Path
import queue,threading,tkinter as tk
from tkinter import ttk,filedialog,messagebox
from .reviewed_package import normalize_digest,ReviewedPackageError
from .reviewed_return_binding import (
    ReviewBindingError,operate_file,inspect_file,
)

class ReturnEvidenceViewer:
    def __init__(self,parent,*,show=True):
        self.window=tk.Toplevel(parent);self.window.withdraw()
        self.window.title("Taxora | Return review evidence")
        self.window.geometry("1060x760");self.window.minsize(800,620)
        self.window.transient(parent);self.window.protocol("WM_DELETE_WINDOW",self.close)
        self.closed=False;self.pending=None;self.generation=0;self.results=queue.Queue()
        self.database=None;self.request_path=None;self.inventory=None;self.head=None
        self.preview_key=None;self.current_operation=None;self.labels={}
        self.db_text=tk.StringVar(self.window,value="No synthetic database selected")
        self.return_text=tk.StringVar(self.window,value="")
        self.snapshot_text=tk.StringVar(self.window,value="")
        self.request_text=tk.StringVar(self.window,value="No reviewed JSON selected")
        self.expected=tk.StringVar(self.window,value="")
        self.status=tk.StringVar(self.window,value="Open an existing synthetic versioned return database.")
        self._build()
        self.expected.trace_add("write",lambda *_:self._invalidate())
        if show:self.window.deiconify()

    def _build(self):
        f=ttk.Frame(self.window,padding=14);f.pack(fill="both",expand=True)
        f.columnconfigure(1,weight=1);f.rowconfigure(8,weight=2);f.rowconfigure(10,weight=3)
        ttk.Label(f,text="Return review evidence",style="Title.TLabel").grid(row=0,column=0,columnspan=3,sticky="w")
        ttk.Label(f,text="Synthetic 2025 federal Form 1040 only | Review metadata, never tax posting or filing",
                  style="Warning.TLabel",wraplength=850).grid(row=1,column=0,columnspan=3,sticky="w",pady=(4,12))
        self.db_button=ttk.Button(f,text="Open database",command=self.open_database)
        self.db_button.grid(row=2,column=0,sticky="ew",padx=(0,8),pady=3)
        ttk.Label(f,textvariable=self.db_text,wraplength=760).grid(row=2,column=1,sticky="ew")
        self.refresh_button=ttk.Button(f,text="Refresh",command=self.refresh)
        self.refresh_button.grid(row=2,column=2,padx=(8,0),sticky="ew")
        ttk.Label(f,text="Return / revision").grid(row=3,column=0,sticky="w")
        self.return_combo=ttk.Combobox(f,textvariable=self.return_text,state="readonly",values=())
        self.return_combo.grid(row=3,column=1,columnspan=2,sticky="ew",pady=3)
        self.return_combo.bind("<<ComboboxSelected>>",self._return_selected)
        ttk.Label(f,text="Source snapshot SHA-256").grid(row=4,column=0,sticky="w")
        self.snapshot_entry=ttk.Entry(f,textvariable=self.snapshot_text,state="readonly")
        self.snapshot_entry.grid(row=4,column=1,columnspan=2,sticky="ew",pady=3)
        self.request_button=ttk.Button(f,text="Open reviewed JSON",command=self.open_request)
        self.request_button.grid(row=5,column=0,sticky="ew",padx=(0,8),pady=3)
        ttk.Label(f,textvariable=self.request_text,wraplength=760).grid(row=5,column=1,columnspan=2,sticky="ew")
        ttk.Label(f,text="Expected request SHA-256").grid(row=6,column=0,sticky="w")
        self.digest_entry=ttk.Entry(f,textvariable=self.expected)
        self.digest_entry.grid(row=6,column=1,sticky="ew",pady=3)
        bar=ttk.Frame(f);bar.grid(row=7,column=0,columnspan=3,sticky="ew",pady=(8,5))
        self.preview_button=ttk.Button(bar,text="Preview (no save)",style="Primary.TButton",command=self.preview)
        self.preview_button.pack(side="left")
        self.attach_button=ttk.Button(bar,text="Attach review evidence",command=self.attach)
        self.attach_button.pack(side="left",padx=8)
        ttk.Label(bar,text="Retained reviews",style="Heading.TLabel").pack(side="right")
        history=ttk.Frame(f);history.grid(row=8,column=0,columnspan=3,sticky="nsew")
        history.columnconfigure(0,weight=1);history.rowconfigure(0,weight=1)
        self.records=ttk.Treeview(history,columns=("source","attached","matched","schema"),show="tree headings",selectmode="browse")
        self.records.heading("#0",text="Record ID (select to replay)");self.records.column("#0",width=220)
        for k,label,width in (("source","Source revision",105),("attached","Saved revision",105),("matched","Reconciled",100),("schema","Request schema",250)):
            self.records.heading(k,text=label);self.records.column(k,width=width,stretch=k=="schema")
        self.records.grid(row=0,column=0,sticky="nsew")
        y=ttk.Scrollbar(history,orient="vertical",command=self.records.yview);y.grid(row=0,column=1,sticky="ns")
        self.records.configure(yscrollcommand=y.set)
        self.records.bind("<<TreeviewSelect>>",lambda *_:self._controls())
        self.replay_button=ttk.Button(f,text="Replay selected review",command=self.replay)
        self.replay_button.grid(row=9,column=0,columnspan=3,sticky="w",pady=6)
        out=ttk.Frame(f);out.grid(row=10,column=0,columnspan=3,sticky="nsew");out.columnconfigure(0,weight=1);out.rowconfigure(0,weight=1)
        self.output=tk.Text(out,wrap="word",height=10,state="disabled")
        self.output.grid(row=0,column=0,sticky="nsew")
        sy=ttk.Scrollbar(out,orient="vertical",command=self.output.yview);sy.grid(row=0,column=1,sticky="ns")
        self.output.configure(yscrollcommand=sy.set)
        ttk.Label(f,textvariable=self.status,style="Muted.TLabel",wraplength=900).grid(row=11,column=0,columnspan=3,sticky="ew",pady=(8,0))
        self.window.bind("<Escape>",lambda *_:self.close())
        self._controls()

    def _write(self,text):
        self.output.configure(state="normal");self.output.delete("1.0","end")
        if text:self.output.insert("1.0",text)
        self.output.configure(state="disabled")

    def _key(self):
        if self.database is None or self.head is None or self.request_path is None:return None
        try:h=normalize_digest(self.expected.get())
        except ReviewedPackageError:return None
        return (self.database,self.head["return_id"],self.head["revision"],self.head["snapshot_digest"],self.request_path,h)

    def _controls(self):
        busy=self.current_operation is not None
        def state(widget,enabled):widget.state(["!disabled"] if enabled else ["disabled"])
        state(self.db_button,not busy);state(self.refresh_button,not busy and self.database is not None)
        self.return_combo.configure(state="readonly" if not busy and self.labels else "disabled")
        state(self.request_button,not busy and self.head is not None)
        self.digest_entry.configure(state="normal" if not busy and self.head is not None else "disabled")
        key=self._key()
        state(self.preview_button,not busy and key is not None)
        state(self.attach_button,not busy and key is not None and key==self.preview_key)
        state(self.replay_button,not busy and self.head is not None and bool(self.records.selection()))

    def _invalidate(self):
        self.preview_key=None;self._write("");self._controls()

    def _clear_head(self):
        self.inventory=None;self.labels={};self.head=None
        self.return_combo.configure(values=());self.return_text.set("");self.snapshot_text.set("")
        self.records.delete(*self.records.get_children());self._invalidate()

    def _set_inventory(self,inventory,preferred=None):
        self.inventory=inventory;self.labels={}
        for head in inventory["returns"]:
            label=head["return_id"]+"  |  revision "+str(head["revision"])+"  |  "+head["filing_status"]
            self.labels[label]=head
        self.return_combo.configure(values=tuple(self.labels))
        label=next((k for k,v in self.labels.items() if v["return_id"]==preferred),next(iter(self.labels),""))
        self.return_text.set(label);self._return_selected()

    def _return_selected(self,event=None):
        self.head=self.labels.get(self.return_text.get())
        self.snapshot_text.set(self.head["snapshot_digest"] if self.head else "")
        self.records.delete(*self.records.get_children())
        if self.head:
            for row in self.head["records"]:
                r=row["receipt"];rid=row["record_id"]
                self.records.insert("","end",iid=rid,text=rid[:24]+"...",values=(r["source_revision"],r["attachment_revision"],
                    "Yes" if r["component_reconciled"] else "No",r["request_schema"]))
        self._invalidate()
        self.status.set("Select an independently reviewed request or replay retained evidence." if self.head else
                        "No confirmed native 2025 original federal Form 1040 returns in this synthetic file.")

    def open_database(self):
        if self.closed or self.current_operation is not None:return
        path=filedialog.askopenfilename(parent=self.window,title="Open synthetic versioned return database",
            filetypes=(("Taxora return database","*.taxora"),))
        if not path:return
        self.database=Path(path);self.db_text.set(str(self.database))
        self.request_path=None;self.request_text.set("No reviewed JSON selected")
        self.expected.set("");self._clear_head();self.refresh()

    def refresh(self):
        if self.closed or self.current_operation is not None or self.database is None:return
        database=self.database;preferred=self.head["return_id"] if self.head else None
        self._clear_head()
        self._start("inspect",lambda:inspect_file(database),preferred)

    def open_request(self):
        if self.closed or self.current_operation is not None or self.head is None:return
        path=filedialog.askopenfilename(parent=self.window,title="Open independently reviewed JSON",
            filetypes=(("JSON request","*.json"),))
        if not path:return
        self.request_path=Path(path);self.request_text.set(str(self.request_path));self.expected.set("")
        self._invalidate();self.status.set("Enter the separately reviewed canonical request SHA-256.")

    @staticmethod
    def _operate(mode,key):
        db,rid,rev,snapshot,path,h=key
        return operate_file(mode,db,rid,request_path=path,expected_revision=rev,snapshot_digest=snapshot,review_digest=h)

    def preview(self):
        if self.closed or self.current_operation is not None:return
        key=self._key()
        if key is None:return
        self.preview_key=None;self._write("")
        self._start("preview",lambda:self._operate("preview",key),key)

    def attach(self):
        if self.closed or self.current_operation is not None:return
        key=self._key()
        if key is None or self.preview_key!=key:return
        if not messagebox.askyesno("Attach synthetic review evidence",
             "Append a new metadata-only return revision? The request will be recomputed and the original tax inputs will not be posted or changed.",
             parent=self.window):return
        self.preview_key=None;self._write("")
        def job():
            result=self._operate("attach",key)
            try:inventory=inspect_file(key[0])
            except Exception:inventory=None
            return {"result":result,"inventory":inventory}
        self._start("attach",job,key)

    def replay(self):
        if self.closed or self.current_operation is not None or self.head is None:return
        sel=self.records.selection()
        if len(sel)!=1:return
        db,rid,record=self.database,self.head["return_id"],sel[0]
        self.preview_key=None;self._write("")
        self._start("replay",lambda:operate_file("replay",db,rid,record_id=record),rid)

    def _start(self,mode,compute,context):
        if self.closed or self.current_operation is not None:return
        self.current_operation=mode;self.generation+=1;g=self.generation
        self.status.set({"inspect":"Reading eligible synthetic return revisions...",
            "preview":"Recomputing review preview; no save.","attach":"Recomputing and saving review metadata...",
            "replay":"Recomputing historical review evidence..."}[mode])
        self._controls()
        def job():
            try:self.results.put((g,mode,context,compute(),None))
            except (ValueError,OSError) as exc:
                # Binding exceptions are intentionally safe review messages.
                self.results.put((g,mode,context,None,str(exc) if isinstance(exc,ReviewBindingError) else "Operation failed. Check the synthetic file, request and revision."))
            except Exception:self.results.put((g,mode,context,None,"Operation unavailable. Refresh the return and verify the reviewed request."))
        threading.Thread(target=job,name="Taxora synthetic return evidence",daemon=True).start()
        self.pending=self.window.after(60,self._poll)

    def _poll(self):
        self.pending=None
        if self.closed:return
        try:g,mode,context,result,error=self.results.get_nowait()
        except queue.Empty:self.pending=self.window.after(60,self._poll);return
        if g!=self.generation:return
        self.current_operation=None
        if error:
            self.preview_key=None;self._write("");self.status.set(error)
            self._controls();return
        if mode=="inspect":self._set_inventory(result,context)
        elif mode=="preview":
            if context==self._key() and result["attachment_saved"] is False:
                self.preview_key=context;self._render(result)
                self.status.set("Preview complete. No return version was saved.")
            else:self._invalidate();self.status.set("Return selection changed. Preview again.")
        elif mode=="attach":
            saved=result["result"];inv=result["inventory"]
            if inv is not None:self._set_inventory(inv,context[1])
            else:self._clear_head()
            self._render(saved)
            self.status.set("Review evidence saved as revision "+str(saved["receipt"]["attachment_revision"])+
                            (". Original tax inputs unchanged." if inv is not None else ". Refresh to inspect the current return head."))
        else:
            self._render(result);self.status.set("Historical request recomputed. Review is not approval for the current revision.")
        self._controls()

    def _render(self,binding):
        from .workpaper_viewer import build_display
        r=binding["receipt"]
        lines=["Saved evidence" if binding["attachment_saved"] else "Preview only (not saved)",
               "Source revision: "+str(r["source_revision"])+"  |  Reconciled: "+("Yes" if r["component_reconciled"] else "No"),
               "Record ID: "+binding["record_id"],"Source snapshot SHA-256: "+r["source_snapshot_digest"],
               "Request SHA-256: "+r["request_digest"],"Result SHA-256: "+r["result_digest"]]
        if "head_revision" in binding:
            lines += ["Current revision: "+str(binding["head_revision"]),
                      "Current substantive payload matches source: "+("Yes" if binding["head_substantive_payload_matches_source"] else "No"),
                      "Current revision requires review: "+("Yes" if binding["requires_current_revision_review"] else "No")]
        lines += ["No posting, approval or filing authorization."]
        try:
            d=build_display(binding["result"]);lines.extend(["","Calculation review"]+[k+": "+v for k,v in d.summary])
            lines.extend(["","Diagnostics"]+[c+" | "+severity+" | "+msg for c,severity,msg in d.diagnostics])
            for title,rows in d.groups:
                lines.extend(["",title]+[str(k)+" | "+str(label)+" | "+str(v) for k,label,v in rows])
        except (ValueError,KeyError,TypeError):
            lines+=["","Detailed calculation display unavailable; immutable receipt remains visible."]
        self._write("\n".join(lines))

    def raise_window(self):
        if self.closed or not self.window.winfo_exists():return False
        self.window.deiconify();self.window.lift();self.window.focus_set();return True

    def close(self):
        if self.closed:return
        if self.current_operation is not None:
            self.status.set("An explicit operation is in progress. Wait for its result before closing.")
            return
        self.closed=True;self.generation+=1
        if self.pending is not None:
            try:self.window.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=None
        if self.window.winfo_exists():self.window.destroy()
