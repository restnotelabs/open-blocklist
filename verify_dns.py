#!/usr/bin/env python3
"""Re-check that every domain in data/domains.csv still resolves.

Standard library only; shells out to `dig` (macOS/Linux). Does NOT open any website.
Usage: python3 verify_dns.py [--resolver 1.1.1.1] [--update]
  --update  rewrites dns_checked to today's date for domains that resolve, and
            prints the ones that do not (move those to data/excluded.csv by hand).
Note: query an unfiltered resolver (e.g. 1.1.1.1, not 1.1.1.3), or blocked
domains will look dead.
"""
import concurrent.futures as cf
import csv
import datetime as dt
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "data", "domains.csv")


def resolves(domain, resolver):
    try:
        out = subprocess.run(["dig", "+short", "+time=3", "+tries=2", f"@{resolver}", domain, "A"],
                             capture_output=True, text=True, timeout=15).stdout
    except Exception:
        return False
    answers = [l for l in out.splitlines() if l and not l.startswith(";")]
    return bool(answers) and not all(a.startswith("0.0.0.0") for a in answers)


def main(argv):
    resolver = argv[argv.index("--resolver") + 1] if "--resolver" in argv else "1.1.1.1"
    with open(CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0].keys())
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        ok = dict(zip([r["domain"] for r in rows], ex.map(lambda r: resolves(r["domain"], resolver), rows)))
    dead = [d for d, good in ok.items() if not good]
    print(f"{len(rows) - len(dead)} resolve, {len(dead)} do not (resolver {resolver})")
    for d in dead:
        print("  no answer:", d)
    if "--update" in argv:
        today = dt.date.today().isoformat()
        for r in rows:
            if ok[r["domain"]]:
                r["dns_checked"] = today
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    return 1 if dead else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
