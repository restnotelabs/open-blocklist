#!/usr/bin/env python3
"""Clean The Block List Project porn list (porn-nl.txt) into data/adult_blp.txt.

Usage (run with -I; the input is untrusted data, it is only parsed, never executed):
    python3 -I tools/clean_blp.py vendor/blocklistproject/raw/porn-nl.txt

Writes:
    data/adult_blp.txt     cleaned, sorted, one domain per line (comment header with provenance)
    data/blp_removed.csv   every dropped entry with its rule and reason
    data/blp_clean_stats.json  counts per rule

Rules, in order (first match wins):
  invalid-hostname   not an RFC 1123 host name (underscores, bad labels, no TLD, IPs)
  www-fold           "www.X" is stored as "X" (all consumers match subdomains), so not a removal
  duplicate          same name twice after folding
  override           data/blp_overrides.csv: mainstream sites, dating, sexual-health, recovery,
                     survivor-support, faith/LGBTQ and other resources (hand-reviewed)
  our-excluded       data/excluded.csv: domains our own DNS check found dead or parked
  infrastructure     shared image/blog servers of mainstream platforms, recycled cloud IP hosts
  institutional      .gov/.edu/.mil/.int and ac./gov./edu./sch./k12. second-level domains
  substring          the only adult-looking text sits inside an ordinary word ("Essex",
                     "Sussex", "unisex", "sextant", "Sexton", "analytics", "grape", "cocktail",
                     "Pornic" (a French town), "business expo"...), on a domain that is not a
                     user page on a blog/host platform. A keep-list guards real adult names
                     that happen to contain these words (e.g. "...sextonight", "gangrape").

Standard library only. MIT licence (code). Output data: Unlicense/MIT upstream, see LICENSE-THIRD-PARTY.
"""
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
PROVENANCE = os.path.join(HERE, "vendor", "blocklistproject", "PROVENANCE.json")

LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")
TLD = re.compile(r"^(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$")

INFRA = [
    (re.compile(r"^fc\d+\.deviantart\.com$"), "DeviantArt shared image server"),
    (re.compile(r"^blog-imgs-\d+\.fc2\.com$"), "FC2 shared blog image server"),
    (re.compile(r"^blog\d+\.fc2\.com$"), "FC2 shared blog server"),
    (re.compile(r"^(?:rentalserver|video)\.fc2\.com$"), "FC2 shared service host"),
    (re.compile(r"^ec2-[0-9-]+\..*amazonaws\.com$"), "recycled AWS EC2 IP host name (now someone else's)"),
]
INSTITUTIONAL = re.compile(
    r"\.(?:gov|edu|mil|int)$|\.(?:ac|gov|edu|sch|k12|gob|govt|nhs)\.[a-z]{2,3}$|\.go\.(?:cr|id|th|jp|kr|ke|tz|ug)$"
    r"|\.k12\.[a-z]{2}\.us$")
# An institutional name that itself carries an adult word is a hijacked or look-alike host: keep it.
# Thai personal names often end in "-porn" (e.g. Jutiporn), so .th is exempt from this check.
INSTITUTIONAL_KEEP = re.compile(r"porn|sex(?!-?offender)|xxx|cams?|fuck")

# User pages on blog/host platforms: the label is a person's page, classified by content, not by
# keyword, so the substring rule does not apply to them.
PLATFORM = re.compile(
    r"\.(?:tumblr\.com|blogspot\.[a-z.]+|pages\.dev|canalblog\.com|over-blog\.com|free\.fr|wordpress\.com|"
    r"livejournal\.com|tripod\.com|skyblog\.com|centerblog\.net|startspot\.nl|jouwpagina\.nl|maakjestart\.nl|"
    r"startplezier\.nl|startbewijs\.nl|unblog\.fr|itch\.io|fc2\.com|narod\.ru|sapo\.pt|cjb\.net|voila\.fr|"
    r"online\.fr|webcindario\.com|allmanpages\.com|myblogvoice\.com|startertjes\.nl)$")
BENIGN = re.compile(
    r"(?:^|[-.0-9]|west|east|north|south|mid|surrey|kent|and|in|of)(?:sussex|essex|middlesex|wessex)"
    r"|sextant|sexton|sextet|unisex|grapes?|drapes?|drapery|scrapers?|scrape|trapeze|parapet|rapeseed"
    r"|therapeut\w*|therapist|analysis|analytics?|analog\w*|arsenal|cocktail|peacock|hancock|babcock|woodcock"
    r"|shuttlecock|cockpit|assassin|embassy|massachusetts|cumulus|documents?|circumstance|cucumber|dickens"
    r"|benedict|dickinson|scunthorpe|penistone|pornicaise|pornichet|(?:^|[-.])pornic(?:[-.]|$)"
    r"|business(?=ex)|loneliness(?=ex)|readiness(?=ex)|fitness(?=ex)")
# After the ordinary word is removed, any of these left over means "keep it listed".
EXPLICIT = re.compile(
    r"sex|porn|xxx|rape|fuck|cum|cock|puss|dick|slut|whore|anal|tit|boob|nud|naked|horn|milf|bdsm|fetish"
    r"|hentai|cam|escort|shemale|trann|gang|blow|orgasm|erot|nsfw|jizz|bang|tube|lesb|gay|teen|babe|hot"
    r"|kink|spank|strip|dirt|nast|naught|bond|slave|lust|ass|69|xx|girl|chick|bitch|cunt|penis|vagin|clit"
    r"|fap|matur|grann|mom|mum|wife|wives|virgin|lolit|incest|voyeur|upskirt|pant|bikini|thong|nylon|feet"
    r"|foot|leg|butt|booty|culo|puta|seks|xnxx|xvid|hard|wet|squirt|domin|mistress|sissy|cuck|swing|adult"
    r"|love|dat|amor|chat|show|film|movie|vid|pic|photo|galler|stor|club|toy|model|tgp|thumb|hub|sexy"
    r"|cochon|salope|chaud|baise|suce|nue|nackt|geil|fick|tetas|desi|bhabhi|maid|nurse|young|ebony|asian"
    r"|latina|blond|busty|bbw|hairy|latex|rubber|cosplay|toon|pron|onlyfan|fans|sugar|daddy|boy|twink|stud"
    r"|hunk|smut|mastur|perv|sin|tabu|taboo|lewd|bare|skin|flesh|body|bust|curv|sensual|intim|pleasure"
    r"|desire|passion|seduc|tease|flirt|hook|affair|spice|spicy|wild|freak|rough|bad|single|doll|glamour"
    r"|companion|sperm|bestial|couple|petite|fuzoku")
# Real adult names that contain an ordinary word: never dropped by the substring rule.
KEEP = re.compile(r"(?:gang|bound|forced|gaping|need|punished|screaming|weird|wild|young|tied|hd|wurg)rape"
                  r"|3drape|parapetite|grapesex|dickensex|hollywoodcock|cucumber|sextonight|sextetki|sextong|happinessex|\.xxx$|\.sex$|\.porn$|\.adult$")


def valid(d):
    if len(d) > 253:
        return False
    labels = d.split(".")
    if len(labels) < 2 or not TLD.match(labels[-1]):
        return False
    return all(LABEL.match(l) for l in labels)


def load_overrides():
    exact, subtree = {}, {}
    with open(os.path.join(DATA, "blp_overrides.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            (subtree if r["scope"] == "subtree" else exact)[r["domain"].strip().lower()] = r["reason"]
    return exact, subtree


def load_excluded():
    out = {}
    p = os.path.join(DATA, "excluded.csv")
    if os.path.exists(p):
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[r["domain"].strip().lower()] = r.get("reason", "")
    return out


def classify(d, exact, subtree, excluded):
    """Return (rule, reason) if d is dropped, else None. d is already valid and www-folded."""
    if d in exact:
        return "override", exact[d]
    for root, why in subtree.items():
        if d == root or d.endswith("." + root):
            return "override", why
    if d in excluded:
        return "our-excluded", excluded[d]
    for rx, why in INFRA:
        if rx.search(d):
            return "infrastructure", why
    if INSTITUTIONAL.search(d) and (d.endswith(".th") or not INSTITUTIONAL_KEEP.search(d)):
        return "institutional", "government, school or university domain"
    if not PLATFORM.search(d) and BENIGN.search(d) and not KEEP.search(d):
        rest = BENIGN.sub(" ", d)
        rest = re.sub(r"\.(?:(?:co|com|org|net|ac|gov|or|ltd|me|plc)\.)?[a-z]{2,}$", "", rest)
        if not EXPLICIT.search(rest):
            word = BENIGN.search(d).group(0).strip("-.0123456789")
            return "substring", f"only adult-looking text is inside the ordinary word '{word}'"
    return None


def main(argv):
    if not argv:
        sys.exit(__doc__)
    src = argv[0]
    raw = open(src, "rb").read()
    sha256 = hashlib.sha256(raw).hexdigest()
    text = raw.decode("ascii", errors="replace")
    header = {}
    for line in text.splitlines()[:20]:
        m = re.match(r"#\s*([A-Za-z ]+):\s*(.*)$", line)
        if m:
            header[m.group(1).strip().lower()] = m.group(2).strip()
    exact, subtree = load_overrides()
    excluded = load_excluded()
    stats = {"input_lines": 0, "input_entries": 0}
    removed, kept, folded = [], set(), 0
    for line in text.splitlines():
        stats["input_lines"] += 1
        t = line.strip().lower()
        if not t or t.startswith("#"):
            continue
        stats["input_entries"] += 1
        if not valid(t):
            removed.append((t, "invalid-hostname", "not a valid host name (underscore, bad label or no TLD)"))
            continue
        d = t
        if d.startswith("www.") and d.count(".") >= 2:
            d = d[4:]
            folded += 1
        if d in kept:
            stats["duplicate"] = stats.get("duplicate", 0) + 1
            continue
        c = classify(d, exact, subtree, excluded)
        if c:
            removed.append((d, c[0], c[1]))
            continue
        kept.add(d)
    # A www-folded name can repeat a dropped one; keep removed unique.
    seen, uniq = set(), []
    for r in removed:
        if r[0] not in seen:
            seen.add(r[0]); uniq.append(r)
    removed = uniq
    by_rule = {}
    for _, rule, _ in removed:
        by_rule[rule] = by_rule.get(rule, 0) + 1
    stats.update({"www_folded": folded, "removed_by_rule": by_rule, "removed_total": len(removed),
                  "output_entries": len(kept), "sha256": sha256, "upstream_header": header})
    prov = {}
    if os.path.exists(PROVENANCE):
        prov = json.load(open(PROVENANCE, encoding="utf-8"))
    out = [
        "# The Block List Project porn list, cleaned for the Stillguard open blocklist (tier: adult)",
        f"# Upstream: {prov.get('source_url', 'https://github.com/blocklistproject/Lists')}",
        f"# Upstream commit: {prov.get('commit', '?')} ({prov.get('commit_date', '?')})",
        f"# Upstream SHA-256: {sha256}",
        f"# Upstream entries: {header.get('entries', '?')}; kept after cleaning: {len(kept)}",
        "# Licence: The Unlicense (repository LICENSE); list header says MIT. See LICENSE-THIRD-PARTY.",
        "# Cleaning rules: tools/clean_blp.py; removals with reasons: data/blp_removed.csv",
        "#",
    ]
    with open(os.path.join(DATA, "adult_blp.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n" + "\n".join(sorted(kept)) + "\n")
    with open(os.path.join(DATA, "blp_removed.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["domain", "rule", "reason"])
        for r in sorted(removed, key=lambda r: (r[1], r[0])):
            w.writerow(r)
    with open(os.path.join(DATA, "blp_clean_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: v for k, v in stats.items() if k != "upstream_header"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
