# Stillguard open blocklist

A small, curated, public-domain (CC0) list of domains in three categories that general porn blocklists often miss:

- **A. AI "nudify" / undress tools and NSFW AI image generators**
- **B. NSFW AI companion / "AI girlfriend" / NSFW character-chat sites**
- **C. Audio and written erotica platforms**

It is meant to be added **alongside** a general adult-content filter (Apple's "Limit Adult Websites", Cloudflare 1.1.1.3, NextDNS's porn category, CleanBrowsing, hagezi/OISD NSFW). It does not replace one.

> **Honest limits.** A blocklist adds friction; it is not a lock. Anyone who controls the device or the network can turn it off. A VPN or a different DNS server skips it, and phones on mobile data skip your home router. Nudify sites change domains often. We make no claim that blocking reduces anyone's use. See "What this can't do" on https://stillguard.restnotelabs.com.

## Files (in `dist/`)

| List | What's in it | Entries |
|---|---|---|
| `core` | All three categories, curated core tier. **Start here** | 171 |
| `ai-images` | Category A only | 74 |
| `ai-companions` | Category B only | 65 |
| `erotica` | Category C only | 32 |
| `adult` | General adult sites: The Block List Project porn list (commit `4f5fb53d`, 2026-07-18), cleaned. Excludes entries already in core/extended | 950,498 |
| `extended` | Core + adult + general platforms with a lot of adult or romantic content (e.g. character.ai, replika, civitai, AO3). More false positives | 950,694 |
| `max` | Extended + automatic keyword matches from an earlier Block List Project snapshot (not hand-reviewed) | 950,703 |
| `screentime-top50.txt` | 50 highest-priority domains for typing into Apple Screen Time | 50 |

Each list comes in four formats:

| Format | File | Line looks like | Use with |
|---|---|---|---|
| hosts | `core.hosts` | `0.0.0.0 example.com` | Pi-hole, AdGuard Home, `/etc/hosts`, many routers |
| plain domains | `core.domains.txt` | `example.com` | NextDNS (Denylist), Pi-hole, Technitium, scripts |
| AdGuard / uBlock | `core.adblock.txt` | `\|\|example.com^` | AdGuard Home, AdGuard DNS, uBlock Origin, Blokada |
| dnsmasq | `core.dnsmasq.conf` | `address=/example.com/0.0.0.0` | OpenWrt, dnsmasq, many custom router firmwares |

Every file starts with a comment header showing its version, date, entry count and licence. The adblock and dnsmasq formats also block subdomains; hosts files cannot do wildcards, so we add `www.` for each apex domain.

**Where to get them.** The small lists (`core`, `ai-images`, `ai-companions`, `erotica`, `screentime-top50`) are in `dist/` in this repository and at `https://stillguard.restnotelabs.com/lists/`. The three large lists (`adult`, `extended`, `max`; 20–42 MB each) are too big to keep in git, so they are attached to each [GitHub Release](https://github.com/restnotelabs/open-blocklist/releases/latest). Stable download URL pattern: `https://github.com/restnotelabs/open-blocklist/releases/latest/download/adult.adblock.txt`. Rebuild them locally with `python3 build.py`.

## How to use it

### NextDNS
1. In your NextDNS profile, open **Privacy > Blocklists**. Keep a general list there (e.g. "OISD" or "HaGeZi").
2. Open **Parental Control > Categories** and turn on **Porn**.
3. NextDNS doesn't currently take arbitrary list URLs (as of 2026-12; unverified whether that has changed). Copy the lines from `core.domains.txt` into **Denylist**. Paste a few at a time; the Denylist blocks subdomains too.
4. Install NextDNS on each device (the iOS/macOS configuration profile, Android Private DNS hostname, or router). See https://stillguard.restnotelabs.com/guides/nextdns-setup.html.

### AdGuard DNS (hosted) / AdGuard Home
- **AdGuard Home:** **Filters > DNS blocklists > Add blocklist > Add a custom list**. Paste the URL of `core.adblock.txt` and save. It updates automatically.
- **AdGuard DNS (hosted):** in the server's settings, add the list's lines under **User rules**. Whether custom list URLs are accepted depends on your plan (unverified).

### Pi-hole
**Adlists** (v5) or **Lists** (v6): add the URL of `core.hosts` (or `core.domains.txt`). Then run **Tools > Update Gravity**, or `pihole -g`.

### Router
- **OpenWrt / dnsmasq firmware:** copy `core.dnsmasq.conf` to `/etc/dnsmasq.d/` (or add it via the "Additional configuration" field), then restart dnsmasq.
- **Consumer routers (eero, Nest Wifi, Netgear, TP-Link, ASUS, ISP gateways):** most can't import lists. Point the router's DNS at a filtering resolver instead (Cloudflare 1.1.1.3, or your NextDNS / AdGuard DNS profile that contains this list). Some ISP gateways (Xfinity, AT&T) do not let you change DNS. Per-brand steps are at https://stillguard.restnotelabs.com/guides/block-porn-on-router.html.

### Apple Screen Time (iPhone, iPad, Mac)
Screen Time can't import a list, so `screentime-top50.txt` exists for typing by hand.
- **iOS / iPadOS 26:** Settings > Screen Time > Content & Privacy Restrictions (turn on) > App Store, Media, Web, & Games > Web Content > **Limit Adult Websites** > under **Never Allow**, tap **Add Website**.
- **iOS 27:** Apple reorganised Screen Time. Its iOS 27 user guide no longer documents where the adult-website filter is for your own device (unverified as of 2026-12-05). Look under Settings > Screen Time > Content & Privacy Restrictions.
- **macOS 26:** System Settings > Screen Time > Content & Privacy > App Store, Media, Web, & Games > Safari: **Limit Adult Websites** > **Customize** > add each domain under Restricted. Apple's Mac filter is reported not to cover Chrome or Firefox.
- We keep it to 50 because typing is slow and long custom lists have been reported to misbehave. Apple publishes no limit.

### Browser only (uBlock Origin)
Go to **Dashboard > Filter lists > Import**, paste the URL of `core.adblock.txt`, then click **Apply changes**. This covers one browser profile only, and the extension can be switched off.

## Building it yourself

```sh
python3 -I tools/clean_blp.py vendor/blocklistproject/raw/porn-nl.txt   # re-clean the vendored BLP list
python3 build.py                      # writes dist/ from data/*.csv and data/adult_blp.txt
python3 build.py --site ../site/lists # also copies dist/ into the website
python3 verify_dns.py                 # re-checks every domain still resolves (uses dig)
```

Only the standard library is used. Data lives in `data/domains.csv` (curated core and extended tiers, one row per domain with `category`, `tier`, `basis`, `dns_checked`, `priority`), `data/keyword_matches.csv` (automatic tier), `data/adult_blp.txt` (the cleaned Block List Project list, `adult` tier), `data/blp_removed.csv` (what cleaning removed, and why), `data/blp_overrides.csv` (the hand-reviewed false-positive list), and `data/excluded.csv` (dead or parked domains, with reasons). The raw upstream file, its licence and its provenance (URL, commit, SHA-256) are in `vendor/blocklistproject/`.

## Contribution policy

- **One category, one purpose.** A domain qualifies for `core` only if its *main* purpose is A, B or C. General platforms that host some adult content go in `extended`, never `core`.
- **Evidence without exposure.** Every suggestion needs a public, non-explicit description: a news article, an app-store listing, or a search-result snippet. Don't send screenshots of explicit content, and don't ask maintainers to visit the site. We don't open the sites ourselves.
- **It has to resolve.** We add a domain only if it resolves on an unfiltered resolver and isn't parked or for sale.
- **No people.** We don't accept entries targeting a person, a creator's personal site, or anyone's social-media profile.
- **Plain, neutral wording** in commits and issues. This list is about access, not about judging anyone.
- Pull requests: edit `data/domains.csv` (keep it sorted), run `python3 build.py`, and commit both `data/` and `dist/`.

## False-positive process

1. Open an issue using the **False positive** template (or email `hello@restnotelabs.com`). Site owners are welcome.
2. A maintainer replies within **7 days**. If the report is plausible, the domain is moved to `extended` or removed in the next build. We don't wait to argue about it: a wrong block costs the site more than a missed block costs us.
3. We record the change and the reason in `data/excluded.csv`, so the decision is visible and reversible.
4. A domain that changes purpose (for example, sold and repurposed) is removed when the change is reported, and can be re-added with new evidence.

`NAME`-basis entries (no independent description) are the first to go if anyone questions them.

## Licence

- **List data** (`data/`, `dist/`): **CC0 1.0** (public domain). Use it for anything, no attribution needed.
- **Code** (`build.py`, `verify_dns.py`): **MIT**.
- Includes data from the Aegis blocklist (CC0) and The Block List Project (Unlicense; list header says MIT). The `adult`, `extended` and `max` lists are mostly Block List Project data. Notices are in `LICENSE-THIRD-PARTY`, and per-category provenance is in `sources.md`.

## Maintainer

Maintained by the team behind Stillguard (an iPhone app, coming soon). There is no personal maintainer name here by design. Contact: `hello@restnotelabs.com`.
