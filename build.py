#!/usr/bin/env python3
"""Build the Stillguard open blocklist in several formats.

Standard library only. Reads data/*.csv, writes dist/*.
Usage:  python3 build.py            (writes dist/)
        python3 build.py --site ../site/lists   (also copies dist/ there)

Code: MIT licence. List data: CC0-1.0 (see LICENSE and sources.md).
"""
import csv
import datetime as dt
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
DIST = os.path.join(HERE, "dist")
VERSION_FILE = os.path.join(HERE, "VERSION")
HOMEPAGE = "https://stillguard.restnotelabs.com/lists/"
REPO = ""  # set once the company-owned GitHub org exists; the header line is omitted while empty
CONTACT = "hello@restnotelabs.com"

CATEGORY_NAMES = {
    "g": "General adult sites (The Block List Project porn list, cleaned)",
    "a": "AI nudify / undress and NSFW AI image generators",
    "b": "NSFW AI companion / AI girlfriend / NSFW character chat",
    "c": "Audio and written erotica platforms",
}

# name -> (description, filter on rows)
VARIANTS = {
    "core": ("All three categories, hand-curated core tier (recommended)",
             lambda r: r["tier"] == "core"),
    "ai-images": ("Category A only: " + CATEGORY_NAMES["a"] + " (core tier)",
                  lambda r: r["tier"] == "core" and r["category"] == "a"),
    "ai-companions": ("Category B only: " + CATEGORY_NAMES["b"] + " (core tier)",
                      lambda r: r["tier"] == "core" and r["category"] == "b"),
    "erotica": ("Category C only: " + CATEGORY_NAMES["c"] + " (core tier)",
                lambda r: r["tier"] == "core" and r["category"] == "c"),
    "adult": ("General adult sites: The Block List Project porn list, cleaned (invalid names, "
              "mainstream sites, health/recovery resources and institutions removed; see "
              "data/blp_removed.csv). Excludes core and extended entries: use alongside core",
              lambda r: r["tier"] == "adult"),
    "extended": ("Core plus general adult sites (the adult list) plus general-purpose platforms "
                 "that host a lot of adult or romantic content (e.g. general AI character chat, "
                 "model-sharing sites). Expect more false positives",
                 lambda r: r["tier"] in ("core", "extended", "adult")),
    "max": ("Extended plus automatic keyword matches from an earlier Block List Project snapshot "
            "(not hand-reviewed). Largest, least precise",
            lambda r: r["tier"] in ("core", "extended", "adult", "keyword")),
}

FORMATS = {
    "hosts": ("hosts", "#"),
    "domains": ("txt", "#"),
    "adblock": ("txt", "!"),
    "dnsmasq": ("conf", "#"),
}


def read_blp_removed():
    path = os.path.join(DATA, "blp_removed.csv")
    if not os.path.exists(path):
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {r["domain"].strip().lower() for r in csv.DictReader(f)}


def read_adult():
    """data/adult_blp.txt (made by tools/clean_blp.py) -> rows in the 'adult' tier."""
    path = os.path.join(DATA, "adult_blp.txt")
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            d = line.strip().lower().rstrip(".")
            if d and not d.startswith("#"):
                rows.append({"domain": d, "category": "g", "tier": "adult", "basis": "BLP",
                             "dns_checked": "", "priority": ""})
    return rows


def read_rows():
    rows = []
    for name in ("domains.csv", "keyword_matches.csv"):
        path = os.path.join(DATA, name)
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["domain"] = r["domain"].strip().lower().rstrip(".")
                if r["domain"] and not r["domain"].startswith("#"):
                    rows.append(r)
    # The cleaning step's removals (mainstream sites, resources, institutions) also apply to the
    # older BLP-derived keyword tier.
    removed = read_blp_removed()
    rows = [r for r in rows if not (r["tier"] == "keyword" and r["domain"] in removed)]
    rows.extend(read_adult())
    # de-duplicate, keeping the most specific tier (core > extended > adult > keyword)
    rank = {"core": 0, "extended": 1, "adult": 2, "keyword": 3}
    best = {}
    for r in rows:
        d = r["domain"]
        if d not in best or rank[r["tier"]] < rank[best[d]["tier"]]:
            best[d] = r
    return sorted(best.values(), key=lambda r: r["domain"])


def version():
    if os.path.exists(VERSION_FILE):
        return open(VERSION_FILE, encoding="utf-8").read().strip()
    return dt.date.today().strftime("%Y.%m.%d")


def header(comment, title, desc, ver, today, count):
    lines = [
        f"Title: Stillguard open blocklist - {title}",
        f"Description: {desc}",
        f"Version: {ver}",
        f"Last modified: {today}",
        f"Entries: {count}",
        "License: CC0-1.0 (public domain dedication). Includes data from",
        "  Aegis blocklist (CC0-1.0) and The Block List Project (Unlicense/MIT;",
        "  porn list, commit 4f5fb53d, 2026-07-18, cleaned: tools/clean_blp.py).",
        "  See sources.md and LICENSE-THIRD-PARTY in the repository.",
        f"Homepage: {HOMEPAGE}",
    ] + ([f"Repository: {REPO}"] if REPO else []) + [
        f"False positive? Email {CONTACT}"
        + (" or open an issue using the 'false positive' template." if REPO else "."),
        "This list blocks access; it is not a judgement of anyone who uses these sites.",
    ]
    return "\n".join(f"{comment} {l}" if l else comment for l in lines) + "\n" + comment + "\n"


def www_variant(domain):
    # hosts files have no wildcards; add www. for registrable apex domains
    return domain.count(".") == 1


def render(fmt, domains):
    out = []
    for d in domains:
        if fmt == "hosts":
            out.append(f"0.0.0.0 {d}")
            if www_variant(d):
                out.append(f"0.0.0.0 www.{d}")
        elif fmt == "domains":
            out.append(d)
        elif fmt == "adblock":
            out.append(f"||{d}^")
        elif fmt == "dnsmasq":
            out.append(f"address=/{d}/0.0.0.0")
    return "\n".join(out) + "\n"


def screentime(rows, ver, today):
    top = sorted((r for r in rows if r.get("priority")), key=lambda r: int(r["priority"]))[:50]
    lines = [
        "# Stillguard open blocklist - Apple Screen Time short list",
        f"# Version: {ver}  Last modified: {today}  Entries: {len(top)}",
        "# Type these by hand into Screen Time's blocked-websites list:",
        "#   iOS/iPadOS 26: Settings > Screen Time > Content & Privacy Restrictions >",
        "#     App Store, Media, Web, & Games > Web Content > Limit Adult Websites >",
        "#     Never Allow > Add Website",
        "#   macOS 26: System Settings > Screen Time > Content & Privacy >",
        "#     App Store, Media, Web, & Games > Safari: Limit Adult Websites > Customize",
        "# We keep this short on purpose: entering sites by hand is slow, and long custom",
        "# lists have been reported to misbehave. Apple does not publish a limit (unverified).",
        "# Apple's own adult filter already covers many mainstream porn sites; this list adds",
        "# AI and erotica sites it may miss. License: CC0-1.0.",
        "#",
    ]
    for r in top:
        lines.append(f"{r['domain']}    # {r['category'].upper()}")
    return "\n".join(lines) + "\n", top


def main(argv):
    rows = read_rows()
    ver, today = version(), dt.date.today().isoformat()
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    summary = []
    for vname, (desc, keep) in VARIANTS.items():
        domains = [r["domain"] for r in rows if keep(r)]
        for fmt, (ext, comment) in FORMATS.items():
            fname = f"{vname}.{fmt}.{ext}" if fmt != "hosts" else f"{vname}.hosts"
            body = header(comment, f"{vname} ({fmt})", desc, ver, today, len(domains)) + render(fmt, domains)
            with open(os.path.join(DIST, fname), "w", encoding="utf-8") as f:
                f.write(body)
        summary.append((vname, len(domains)))
    st, top = screentime(rows, ver, today)
    with open(os.path.join(DIST, "screentime-top50.txt"), "w", encoding="utf-8") as f:
        f.write(st)
    summary.append(("screentime-top50", len(top)))

    if "--site" in argv:
        target = os.path.abspath(argv[argv.index("--site") + 1])
        if os.path.isdir(target):
            shutil.rmtree(target)
        shutil.copytree(DIST, target)
        print("copied to", target)
    for name, n in summary:
        print(f"{name:20s} {n:6d} domains")
    print("version", ver, "->", DIST)


if __name__ == "__main__":
    main(sys.argv[1:])
