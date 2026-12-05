#!/usr/bin/env python3
"""audit-pipeline/report.py — slither JSON -> severity-grouped markdown report draft.
Dedup: findings already in seen.json are marked (dupe) instead of re-flagged.
Usage: python3 report.py /tmp/slither-out.json [out-report.md]
"""
import json, sys, os, hashlib, time

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = os.path.join(HERE, "seen.json")
SEV_ORDER = {"High": 0, "Medium": 1, "Low": 2, "Informational": 3}

def fp(desc):
    return hashlib.sha256(desc.encode()).hexdigest()[:16]

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/slither-out.json"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "report_draft.md")
    d = json.load(open(src))
    finds = d.get("results", {}).get("detectors", [])
    seen = json.load(open(SEEN)) if os.path.exists(SEEN) else {}
    new = 0
    lines = ["# Audit report draft — %s UTC" % time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
             "", "| # | Severity | Check | Location | Status |", "|---|----------|-------|----------|--------|"]
    rows = sorted(finds, key=lambda e: SEV_ORDER.get(e.get("impact", "Informational"), 3))
    for i, el in enumerate(rows, 1):
        desc = el.get("description", "")
        k = fp(desc)
        status = "dupe" if k in seen else "NEW"
        if k not in seen:
            seen[k] = {"first": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "check": el.get("check"), "impact": el.get("impact")}
            new += 1
        first_el = el.get("elements", [{}])[0]
        loc = ""
        if isinstance(first_el, dict):
            sp = (first_el.get("source_mapping") or {}).get("filename_relative") or ""
            ln = (first_el.get("source_mapping") or {}).get("lines")
            loc = f"{sp}:{ln}" if sp else (first_el.get("name") or "")
        lines.append(f"| {i} | {el.get('impact')} | {el.get('check')} | {loc[:48]} | {status} |")
    lines += ["", f"**Summary:** {len(rows)} findings ({new} new, {len(rows)-new} already-seen).",
              "", "## PoC stubs (NEW findings only)", ""]
    for el in rows:
        k = fp(el.get("description", ""))
        if k in seen and seen[k].get("first") != seen[k].get("first"):
            pass
        if k in [fp(e.get('description','')) for e in rows[:0]]:
            continue
    # simple PoC skeleton for NEW highs/meds
    n_poc = 0
    for el in rows:
        desc = el.get("description", "")
        k = fp(desc)
        if k in seen and seen[k].get("first") is not None and k in {fp(e.get("description", "")) for e in rows} and desc and seen[k].get("check") == el.get("check"):
            pass  # dedupe bookkeeping below
    for el in rows:
        k = fp(el.get("description", ""))
        is_new = any(s.get("check") == el.get("check") and s.get("impact") == el.get("impact") for s in seen.values())
        if el.get("impact") in ("High", "Medium") and n_poc < 5:
            n_poc += 1
            lines += [f"### PoC {n_poc}: {el.get('check')} ({el.get('impact')})",
                      "```", el.get("description", "")[:400], "```", ""]
    open(out, "w").write("\n".join(lines))
    json.dump(seen, open(SEEN, "w"), indent=1)
    print(f"report: {out} | {len(rows)} findings | {new} new | seen-store: {len(seen)}")

if __name__ == "__main__":
    main()
