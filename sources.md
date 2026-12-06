# Sources and provenance

Built 2026-12-05. Every domain in `data/domains.csv` has a `basis` column saying why it is on the list. **We did not open any of these websites.** We categorised them from news coverage, search-result descriptions, app-store listings, directory listings and existing open blocklists, and checked DNS with `dig` only.

## How a domain gets on the list

1. **Candidate.** A domain is named in at least one of the sources below.
2. **DNS check.** `dig +short @1.1.1.1 <domain> A` (an unfiltered resolver) must return a real address. Domains with NXDOMAIN, SERVFAIL or empty answers go to `data/excluded.csv`. Many nudify sites have been taken down or seized, so this removes a lot of dead weight.
3. **Parked-domain check.** Domains whose nameservers belong to a domain marketplace or parking service are excluded: Afternic, ParkLogic, Dan.com, DNS-Parking, NameBright, DomainMarket, Atom, Spaceship "launch" and Porkbun parking. A parked name is not a service, and blocking it helps no one.
4. **Tier.**
   - `core`: the site's main purpose is in one of the three categories.
   - `extended`: a general-purpose platform that also hosts a lot of adult or romantic content, such as general AI character chat, model-sharing sites or fan-fiction archives. Blocking these will also block legitimate uses. That is why they are opt-in.
   - `keyword`: automatic matches from the Block List Project porn list. These are not hand-reviewed (see below).

## Basis codes (column `basis`)

| Code | Meaning |
|---|---|
| `NEWS` | Named in news or research coverage of nudify / deepfake tools. Examples: San Francisco City Attorney lawsuit coverage (2024–25); Indicator's nudifier investigations (2025); ISD "ecosystem of nonconsensual intimate deepfake tools" (2025); Graphika "Don't Look at This Photograph" (2023); Fortune/Bloomberg (Dec 2023) |
| `DIR` | Named in a directory listing, app-store listing or review roundup, with a search-result description matching the category. Examples: NSFW AI chat roundups (straight.com advisor, psu.com, latintimes, justainews, 2026); audio-erotica roundups (Bustle, PureWow, mindbodygreen, Romper); Apple App Store listings |
| `AEGIS` | In Aegis blocklist `categories/ai-adult.txt` (CC0-1.0, generated 2026-05-14) |
| `BLP` | Independently present in The Block List Project porn list (Unlicense/MIT, modified 2026-07-18). This is a second, independent adult classification |
| `NAME` | The domain name itself states the purpose (e.g. `nudifyai.com`, `pornimagegenerator.com`). We found no independent description, but it resolves and is not parked. Lowest-confidence core entries. Reviewers should check these first |
| `BLP-KEYWORD` | Keyword tier only: a domain in the BLP porn list whose name matches AI-porn, nudify, deepfake or erotica keywords. Not hand-reviewed |

## Per category

### A. AI nudify / undress and NSFW AI image generators (74 core, 10 extended)
- **Primary sources:** news and research coverage of "nudify" tools (codes `NEWS`), Aegis `ai-adult` (`AEGIS`), and AI-porn-generator roundups (`DIR`).
- **Caveat:** these services change domains often (Indicator and 60 Minutes/Bellingcat describe redirect domains and rotating payment sites). Expect churn; re-run `verify_dns.py` monthly.
- **Extended tier:** general image platforms with large NSFW sections or face-swap features (e.g. `civitai.com`, `tensor.art`, `reface.ai`). These are not nudify tools, which is why they are opt-in.

### B. NSFW AI companion / AI girlfriend / NSFW character chat (65 core, 14 extended)
- **Primary sources:** Aegis `ai-adult`, NSFW AI chat roundups (2026), and BLP cross-checks.
- **Extended tier:** mainstream AI companion or character apps that allow romantic roleplay but are not primarily sexual (e.g. `character.ai`, `replika.com`, `kindroid.ai`, `nomi.ai`, `talkie-ai.com`, `polybuzz.ai`). Some people in recovery want these blocked and many don't, so it is the user's choice.
- **Not covered:** companion apps that run only inside a phone app without a distinct web domain. Block those with Screen Time app limits or Android app blocking.

### C. Audio and written erotica (32 core, 1 extended)
- **Audio:** apps named in audio-erotica roundups (Dipsea, Quinn, Audiodesires, Femtasy, Bloom) plus `soundgasm.net`. Ferly's candidate domains were parked, so they are not listed. Some audio apps (e.g. Yuu, OhCleo, Audero, Xstaxy) are app-only or their web domain could not be confirmed. Block them as apps instead.
- **Written:** long-running erotic story archives (Literotica, Lush Stories, Storiesonline, Nifty, CHYOA, MCStories and others), confirmed by BLP.
- **Excluded on purpose:** sexual-wellness apps whose main purpose is health education. **Extended:** `archiveofourown.org` (a general fan-fiction archive with a lot of explicit work).

## Lists we checked (licence, and whether we used them)

| List | Licence | Used? |
|---|---|---|
| Aegis blocklist (0xDarkMatter) | CC0-1.0 | **Yes**: `ai-adult` category as a source |
| The Block List Project | Unlicense (repo); "MIT" in list header | **Yes**: cross-check + keyword tier. Notice kept in `LICENSE-THIRD-PARTY` |
| StevenBlack/hosts | MIT (repo); porn extension aggregates others' lists | No (mixed upstream terms). Recommended alongside ours |
| hagezi/dns-blocklists (NSFW) | GPL-3.0 | No (copyleft is incompatible with CC0). Recommended alongside ours |
| OISD (nsfw) | GPL-3.0 | No. Recommended alongside ours |
| NextDNS built-in lists | Third-party; no redistribution licence | No. Use NextDNS's own "Porn" category alongside ours |
| uBlockOrigin HUGE AI Blocklist (laylavish) | checked; general AI-content list, not NSFW | No (different purpose) |

## Known gaps
- No list keeps up with nudify domain churn. A lapsed list will miss new mirrors.
- Domain blocking does not see inside apps (Telegram bots, Discord servers, in-app browsers using their own DNS).
- `NAME`-basis entries (26) were not independently described; they are the first candidates for removal if anyone reports a false positive.
- Excluded domains are kept in `data/excluded.csv` with a reason, so a site that comes back can be re-added quickly.

## Adult tier: The Block List Project porn list (added 2026-12-05)

- **Source:** `alt-version/porn-nl.txt` from https://github.com/blocklistproject/Lists at commit `4f5fb53d6c5c2ed75d5378cdee12f640b0f6f2c7` (2026-07-18), SHA-256 `5e876678…2dd4`. Repository licence verified as The Unlicense (the list header says MIT). The raw file, its licence and `PROVENANCE.json` are in `vendor/blocklistproject/`. The file was only parsed as text.
- **Upstream entries:** 953,393. **Kept:** 950,636 (of which 950,498 are not already in core/extended).
- **What cleaning removed** (1,615 entries; every one is listed with its reason in `data/blp_removed.csv`):
  - 196 invalid host names (underscores and similar);
  - 118 hand-reviewed false positives (`data/blp_overrides.csv`): mainstream sites (canalblog.com, nicovideo.jp, dmm.com, ok.co.uk, cosmopolitan.com, reddit.com subdomains), mainstream dating services (match.com, okcupid.com, pof.com, badoo.com, grindr.com, taimi.com, ashleymadison.com), and sexual-health, sex-education, recovery, survivor-support, LGBTQ-support, faith and health organisations (e.g. scarleteen.com, kinseyinstitute.org, roo.plannedparenthood.org, sa.org, sca-recovery.org, yourbrainonporn.com, traffickinghubpetition.com, thetrevorproject.tumblr.com);
  - 1209 names whose only adult-looking text sits inside an ordinary word (Essex, Sussex, Middlesex, Wessex, unisex, sextant, Sexton, analytics, cocktail, grape, Pornic, "business expo"...). A keep-list protects real adult names that contain these words;
  - 53 government, school and university domains (mostly hijacked pages; also sex-offender registries);
  - 22 shared servers of mainstream platforms (DeviantArt and FC2 image/blog servers) and recycled AWS EC2 IP host names;
  - 17 domains our own DNS check had already found dead or parked (`data/excluded.csv`).
  - Also folded: 1,188 `www.` names into their parent domain (every list format except hosts matches subdomains), and 1,142 duplicates.
- **Not removed, for the owner to decide:** about 1,250 gambling/casino names that the upstream list files under adult; dating-adjacent adult retailers (adameve.com, lovehoney.com, annsummers.com); and the rest of the long tail. The substring rule is deliberately conservative, so some small businesses with "sex" inside a word remain.
- **Not DNS-checked:** unlike the curated tiers, these 950k names were not resolved one by one. Many are dead; dead names cost nothing to block.
- Curated decisions win: a domain we put in `extended` (e.g. character.ai, which the upstream list includes) stays opt-in and is not part of `adult`.
