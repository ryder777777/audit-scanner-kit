#!/usr/bin/env python3
"""audit-pipeline/watch.py — commit-watch + rescan-diff for audit targets.
Checklist Section-6 tasks 116 (collector) / 121 (change-diff) / 124 (alert) / 125 (health audit),
wired to the highest-EV lane we have (Immunefi bug-bounties).

For each target in watch-targets.json:
  1. git ls-remote origin HEAD (cheap, read-only, no merge risk)
  2. on change: git pull --ff-only, slither rescan, diff against seen.json fingerprints
  3. append ALERT record to alerts.jsonl (new High/Medium counts) + update watch-targets.json
No-change runs cost one network call. Read-only until the target actually changes.
"""
import json, os, subprocess, time, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
WT = os.path.join(HERE, "watch-targets.json")
SEEN = os.path.join(HERE, "seen.json")
ALERTS = os.path.join(HERE, "alerts.jsonl")

def run(cmd, cwd=None, timeout=60):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except Exception as e:
        return 1, "", str(e)

def main():
    cfg = json.load(open(WT))
    repo = os.path.join(HERE, cfg["repo"].split("/")[-1])
    code, out, _ = run(["git", "ls-remote", f"https://github.com/{cfg['repo']}.git", "HEAD"], timeout=45)
    if code != 0 or not out:
        print("watch: ls-remote failed (network?), keeping last state")
        return
    head = out.split()[0]
    if head == cfg.get("last_seen_sha"):
        print(f"watch: {cfg['repo']} unchanged @ {head[:10]}")
        return
    # target changed: pull + rescan + diff
    rc, _, _ = run(["git", "pull", "--ff-only"], cwd=repo, timeout=180)
    if rc != 0:
        print("watch: pull failed (upstream history rewrite?); keeping old sha")
        return
    env = dict(os.environ,
               PATH=os.path.expanduser("~/.foundry/bin:~/.local/bin:") + os.environ.get("PATH", ""),
               SOLC_VERSION="0.8.28")
    try:
        subprocess.run(["slither", "src", "--json", "/tmp/watch-out.json"], cwd=repo,
                       capture_output=True, timeout=900, env=env)
        d = json.load(open("/tmp/watch-out.json"))
        finds = d.get("results", {}).get("detectors", [])
    except Exception:
        finds = []
    seen = json.load(open(SEEN)) if os.path.exists(SEEN) else {}
    new = []
    for el in finds:
        k = hashlib.sha256(el.get("description", "").encode()).hexdigest()[:16]
        if k not in seen:
            seen[k] = {"first": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "check": el.get("check"), "impact": el.get("impact")}
            new.append({"impact": el.get("impact"), "check": el.get("check")})
    json.dump(seen, open(SEEN, "w"), indent=1)
    cfg.update({"last_seen_sha": head, "last_seen_date": time.strftime("%Y-%m-%d"),
                "last_new_findings": len(new)})
    json.dump(cfg, open(WT, "w"), indent=1)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "repo": cfg["repo"],
           "new_sha": head[:12], "total_findings": len(finds), "new_findings": len(new),
           "new_high": sum(1 for n in new if n.get("impact") == "High"),
           "new_medium": sum(1 for n in new if n.get("impact") == "Medium"),
           "new_checks": [n["check"] for n in new if n.get("impact") in ("High", "Medium")][:10]}
    with open(ALERTS, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print("ALERT:", json.dumps(rec)[:400])

if __name__ == "__main__":
    main()
