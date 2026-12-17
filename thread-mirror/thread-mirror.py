#!/usr/bin/env python3
"""Thread Mirror — sovereign, owner-held conversation mirror. MIT License.
Copyright (c) 2026 Dennis M. Christie (CP8), ASIN-HHC. https://asin-hhc.org/thread-mirror

Runs on the owner's machine, Python standard library only, no platform
account in the core. Feed it JSON snapshots of turns; it keeps an
append-only, hash-chained local mirror and detects MISSING (mirrored item
inside a new snapshot window now absent), CHANGED (same id/seq, different
content hash), and local tamper. Raw content stays on your machine;
receipts carry counts/hashes only.

Ingest format: {"turns":[{"id":"t1","items":[{"role":"user"|"assistant",
"content":"...","seq":1,"occurred_at_ms":0}]}]}
Store: $THREAD_MIRROR_DIR or ~/.thread-mirror

Commands:
  ingest <snapshot.json>   mirror new items; detect missing/changed
  verify                   recompute hash chain + content hashes
  restore <seq|turn_id> [--context N]   print mirrored item + context
  receipt                  public-safe counts/hashes only
  selftest                 simulated missing/changed/tamper on a copy

Bounds: cannot stop a platform syncing, compacting, or restarting, and
turns created and lost entirely between captures cannot be mirrored.
What a platform patch cannot reach is the copy already on your machine.
"""
import hashlib, json, os, sys, tempfile, time
from pathlib import Path

BASE = Path(os.environ.get("THREAD_MIRROR_DIR",
    Path.home()/".thread-mirror"))
LOG = BASE/"mirror.jsonl"; ALERTS = BASE/"alerts.jsonl"
GENESIS = "0"*64

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def load():
    return [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()] if LOG.exists() else []
def append(path, obj):
    BASE.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f: f.write(json.dumps(obj, ensure_ascii=False)+"\n")
def items_from(snap):
    out=[]
    for t in snap.get("turns", []):
        for i in t.get("items", []):
            if i.get("role") not in ("user","assistant"): continue
            out.append({"turn_id":t["id"],"seq":i["seq"],"role":i["role"],
                        "occurred_at_ms":i.get("occurred_at_ms"),
                        "content":i.get("content","")})
    return sorted(out, key=lambda x:x["seq"])

def ingest(path):
    snap=json.loads(Path(path).read_text()); new=items_from(snap)
    old=load(); by={(r["turn_id"],r["seq"]):r for r in old}
    alerts=[]; added=0; prev=old[-1]["chain"] if old else GENESIS
    if new and old:
        lo,hi=min(i["seq"] for i in new),max(i["seq"] for i in new)
        seen={(i["turn_id"],i["seq"]) for i in new}
        for r in old:  # mirrored item inside snapshot window now absent
            if lo<=r["seq"]<=hi and (r["turn_id"],r["seq"]) not in seen:
                alerts.append({"kind":"MISSING","turn_id":r["turn_id"],"seq":r["seq"],
                               "content_sha256":r["content_sha256"]})
    for i in new:
        h=sha(i["content"]); k=(i["turn_id"],i["seq"])
        if k in by:
            if by[k]["content_sha256"]!=h:
                alerts.append({"kind":"CHANGED","turn_id":i["turn_id"],"seq":i["seq"],
                               "mirrored_sha256":by[k]["content_sha256"],"now_sha256":h})
            continue
        rec={**i,"content_sha256":h,"prev":prev,
             "mirrored_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
        rec["chain"]=sha(prev+i["turn_id"]+str(i["seq"])+i["role"]+h)
        append(LOG,rec); prev=rec["chain"]; added+=1; by[k]=rec
    for a in alerts:
        a["detected_at"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()); append(ALERTS,a)
    print(json.dumps({"snapshot_items":len(new),"added":added,"alerts":alerts,
                      "mirror_total":len(load()),"head":prev},indent=1))
    return 2 if alerts else 0

def verify():
    rows=load(); prev=GENESIS
    for r in rows:
        assert r["prev"]==prev, f"chain break seq {r['seq']}"
        assert sha(r["content"])==r["content_sha256"], f"content tamper seq {r['seq']}"
        assert sha(prev+r["turn_id"]+str(r["seq"])+r["role"]+r["content_sha256"])==r["chain"]
        prev=r["chain"]
    print(f"PASS {len(rows)} items, chain intact, head {prev}"); return 0

def restore(key, ctx=3):
    rows=sorted(load(),key=lambda r:r["seq"])
    idx=[n for n,r in enumerate(rows) if str(r["seq"])==key or r["turn_id"]==key]
    if not idx: print("NOT IN MIRROR:",key); return 1
    lo,hi=max(0,idx[0]-ctx),min(len(rows),idx[-1]+ctx+1)
    for r in rows[lo:hi]:
        mark=">>>" if str(r["seq"])==key or r["turn_id"]==key else "   "
        print(f"{mark} seq {r['seq']} {r['role']} turn {r['turn_id']} sha256 {r['content_sha256']}\n{r['content']}\n---")
    return 0

def receipt():
    rows=load()
    print(json.dumps({"items":len(rows),
      "seq_range":[min(r['seq'] for r in rows),max(r['seq'] for r in rows)] if rows else None,
      "head":rows[-1]["chain"] if rows else GENESIS,
      "alerts":len(ALERTS.read_text().splitlines()) if ALERTS.exists() else 0,
      "raw_content":"local private, never published"},indent=1)); return 0

def selftest():
    global BASE,LOG,ALERTS
    d=Path(tempfile.mkdtemp()); BASE,LOG,ALERTS=d,d/"mirror.jsonl",d/"alerts.jsonl"
    def snap(items,name):
        p=d/name; p.write_text(json.dumps({"turns":[{"id":t,"items":[
            {"role":r,"content":c,"seq":s,"occurred_at_ms":s}]} for t,r,c,s in items]})); return p
    a=[("t1","user","one",1),("t1","assistant","two",2),("t2","user","three",3)]
    assert ingest(snap(a,"a.json"))==0 and verify()==0
    assert ingest(snap(a,"a2.json"))==0 and len(load())==3          # dedup
    assert ingest(snap([a[0],a[2]],"b.json"))==2                    # missing seq2
    assert ingest(snap([a[0],("t1","assistant","TWO EDITED",2),a[2]],"c.json"))==2  # changed
    kinds=[json.loads(l)["kind"] for l in ALERTS.read_text().splitlines()]
    assert kinds==["MISSING","CHANGED"], kinds
    rows=LOG.read_text().replace('"one"','"tampered"',1); LOG.write_text(rows)
    try: verify(); raise SystemExit("tamper NOT caught")
    except AssertionError: pass
    print("SELFTEST PASS: seed+dedup+MISSING+CHANGED+tamper-refusal"); return 0

if __name__=="__main__":
    c=sys.argv[1] if len(sys.argv)>1 else ""
    if c=="ingest": sys.exit(ingest(sys.argv[2]))
    if c=="verify": sys.exit(verify())
    if c=="restore": sys.exit(restore(sys.argv[2], int(sys.argv[sys.argv.index("--context")+1]) if "--context" in sys.argv else 3))
    if c=="receipt": sys.exit(receipt())
    if c=="selftest": sys.exit(selftest())
    print(__doc__); sys.exit(1)
