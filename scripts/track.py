"""
Candidate tracker.
Reads EVERY day of census already collected and writes data/track.md:
a summary table of the latest day, then one row per candidate per day of
history, then the stickiness streaks, then the watchlist.

Config lives in candidates.json at the repository root. Re-run any time; it
rebuilds the whole history from the saved census, so a fix in the config is
picked up retrospectively.

Providers in one group in affiliations.json count once, on the days the group
applies (Rule 10, decision D29). A group never applies before its "from" day,
so recording one changes no day already counted.

Families of checkpoints (methodology 1.1, scripts/family.py) get a section of
their own: the members that count, the leads between them that retire an older
member, and any member already retired. From the day a family's rule takes
effect, when the grade's reference is a member, stickiness is measured against
the family, counting each provider once whichever members it sells, and its
members are not challengers. Before that day, a member's lead over the
reference is counted and shown as any challenger's, but a run of 20 days starts
no change of reference unless that change was already declared (rule 1.26,
decision D61), and the tracker says so.
"""
import json
import os
import glob
import datetime

import affiliations
import family as families_mod

CONFIG = "candidates.json"
OUT = os.path.join("data", "track.md")
SITE_OUT = os.path.join("data", "site", "track.json")
STICKINESS_DAYS = 20


def load_config():
    with open(CONFIG) as f:
        return json.load(f)


GROUPS = affiliations.load()


def qualifying_count(census_dir, openrouter_id, native_precision):
    """Distinct providers serving this model at an accepted precision, on one day,
    with the members of a provider group counted once (Rule 10).
    native_precision may be a single string or a list of acceptable tags."""
    mapping = affiliations.group_of(GROUPS, os.path.basename(os.path.normpath(census_dir)))
    accepted = native_precision if isinstance(native_precision, list) else [native_precision]
    path = os.path.join(census_dir, "endpoints", openrouter_id.replace("/", "__") + ".json")
    if not os.path.exists(path):
        return None, None
    try:
        with open(path) as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None, None
    endpoints = (data.get("data") or {}).get("endpoints") or []
    if not endpoints:
        return None, None
    all_providers, native_providers = set(), set()
    for ep in endpoints:
        name = affiliations.canonical(ep.get("provider_name", "unknown"), mapping)
        all_providers.add(name)
        if (ep.get("quantization") or "unspecified") in accepted:
            native_providers.add(name)
    return len(native_providers), len(all_providers)


def thinking_mandatory(day):
    """Model id -> True if OpenRouter marks thinking as mandatory on that day,
    False if it can be switched off, missing if the listing does not say.
    Rule 1.8: a checkpoint whose thinking cannot be switched off cannot be a
    reference, because thinking tokens are billed as output."""
    path = os.path.join("data", "census", day, "models.json")
    try:
        with open(path) as f:
            models = json.load(f).get("data") or []
    except (json.JSONDecodeError, OSError):
        return {}
    out = {}
    for m in models:
        r = m.get("reasoning")
        if isinstance(r, dict) and "mandatory" in r:
            out[m.get("id")] = bool(r["mandatory"])
    return out


cfg = load_config()
FAMILIES = families_mod.load(cfg)
CENSUS = families_mod.Census(".", GROUPS)
days = sorted(os.path.basename(p) for p in glob.glob(os.path.join("data", "census", "*"))
              if os.path.isdir(p))
if not days:
    raise SystemExit("no census data found")

mandatory = thinking_mandatory(days[-1])


def eligibility(mid):
    m = mandatory.get(mid)
    return "unknown" if m is None else ("no, thinking mandatory" if m else "yes")


# Pass one: compute every series once, as (qualifying, total) per day.
series = {}
stickiness = {}  # (grade, id) -> (state text, streak); filled below, shared by both outputs
for grade, entries in cfg["grades"].items():
    for e in entries:
        per_day = {}
        for d in days:
            per_day[d] = qualifying_count(os.path.join("data", "census", d),
                                          e["openrouter_id"], e["native_precision"])
        series[(grade, e["openrouter_id"])] = per_day

lines = [f"# Candidate tracking, rebuilt {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
         "",
         "Qualifying providers = distinct providers serving the checkpoint at its native precision.",
         "Bracketed figure in the history tables is the total provider count at any precision.",
         ""]

# Summary of the latest day.
lines += [f"## Latest: {days[-1]}", "",
          "Change is against seven days earlier. Share is qualifying providers as a percentage of all providers serving the model.",
          "Eligible means thinking can be switched off, from the latest listing (rule 1.8). Only an eligible checkpoint can be a reference.",
          "",
          "| Grade | Model | Qualifying | All | Share | 7d change | Eligible |",
          "|---|---|---|---|---|---|---|"]
prev_day = days[-8] if len(days) >= 8 else days[0]
for grade, entries in cfg["grades"].items():
    for e in entries:
        per_day = series[(grade, e["openrouter_id"])]
        latest_q, latest_total = per_day[days[-1]]
        prev_q = per_day[prev_day][0]
        if latest_q is None:
            change = "-"
        elif prev_q is None:
            change = "new"
        else:
            diff = latest_q - prev_q
            change = f"{diff:+d}" if diff else "0"
        share = "-" if not latest_q or not latest_total else f"{100 * latest_q / latest_total:.0f}%"
        marker = " *(reference)*" if e.get("reference") else ""
        lines.append(f"| {grade.split(' (')[0]} | {e['openrouter_id']}{marker} | "
                     f"**{'-' if latest_q is None else latest_q}** | {latest_total or '-'} | {share} | {change} | {eligibility(e['openrouter_id'])} |")
lines.append("")

# History tables and stickiness.
for grade, entries in cfg["grades"].items():
    lines += [f"## {grade}", "",
              "| Model | Native | " + " | ".join(d[5:] for d in days) + " |",
              "|---|---|" + "---|" * len(days)]
    for e in entries:
        row = []
        for d in days:
            q, total = series[(grade, e["openrouter_id"])][d]
            row.append("-" if q is None else f"**{q}** ({total})")
        marker = " *(reference)*" if e.get("reference") else ""
        prec = e["native_precision"]
        prec_str = " or ".join(prec) if isinstance(prec, list) else prec
        lines.append(f"| {e['openrouter_id']}{marker} | {prec_str} | " + " | ".join(row) + " |")
    lines.append("")

    ref = next((e for e in entries if e.get("reference")), None)
    fam = families_mod.of_checkpoint(FAMILIES, ref["openrouter_id"]) if ref else None
    # Rule 1.26 (D61): before the reference's family is in force, a run completed by one of its
    # declared members starts no change of reference, unless the change was already declared.
    announced = fam
    declared = {c.get("to") for c in cfg.get("changes") or []}
    if fam and not families_mod.in_force(fam, days[-1]):
        fam = None
    if ref and fam:
        # From the day the family's rule takes effect: the family's qualifying providers, each counted
        # once, over the members that count that day.
        ref_series = {}
        for d in days:
            sets = [CENSUS.qualifying(d, m["checkpoint"], m["accepted"]) for m in families_mod.counting(fam, CENSUS, d)]
            sets = [x for x in sets if x is not None]
            ref_series[d] = (len(set().union(*sets)) if sets else None, None)
        lines += [f"### Stickiness against {fam['name']}", ""]
        for e in entries:
            if e["openrouter_id"] in families_mod.member_ids(fam):
                stickiness[(grade, e["openrouter_id"])] = ("family member", 0)
    elif ref:
        ref_series = series[(grade, ref["openrouter_id"])]
        lines += [f"### Stickiness against {ref['openrouter_id']}", ""]
        if mandatory.get(ref["openrouter_id"]):
            lines += [f"- **WARNING**: the reference {ref['openrouter_id']} has mandatory thinking and is not eligible under rule 1.8", ""]
        for e in entries:
            if e.get("reference") or (fam and e["openrouter_id"] in families_mod.member_ids(fam)):
                continue
            streak = 0
            for d in reversed(days):
                a = series[(grade, e["openrouter_id"])][d][0]
                b = ref_series[d][0]
                if a is None or b is None or a <= b:
                    break
                streak += 1
            if mandatory.get(e["openrouter_id"]):
                state = "not eligible, thinking mandatory" + (f" (leading {streak} days)" if streak else "")
            elif streak == 0:
                state = "not leading"
            elif (announced and e["openrouter_id"] in families_mod.member_ids(announced)
                  and e["openrouter_id"] not in declared):
                start = announced["start"]
                run = (f"leading {streak} of {STICKINESS_DAYS} consecutive days" if streak < STICKINESS_DAYS
                       else f"leading {streak} consecutive days")
                state = (f"{run}; no change of reference: a member of the "
                         f"{announced.get('short_name') or announced['name']} from {start.day} {start:%B %Y} (rule 1.26)")
            elif streak >= STICKINESS_DAYS:
                state = f"**ROLLOVER TRIGGERED**, {streak} consecutive days"
            else:
                state = f"leading {streak} of {STICKINESS_DAYS} consecutive days"
            stickiness[(grade, e["openrouter_id"])] = (state.replace("**", ""), streak)
            lines.append(f"- {e['openrouter_id']}: {state}")
        lines.append("")

# Families (methodology 1.1).
fam_site = []
if FAMILIES:
    lines += ["## Families", "",
              "Each provider is bought on the newest member it sells, once the family's rule is in force. An older",
              f"member stops counting once a newer one leads it on qualifying providers for {STICKINESS_DAYS} census days",
              "in a row, or at once if the lab's own prices for the two differ.", ""]
for fam in FAMILIES:
    now = families_mod.counting(fam, CENSUS, days[-1])
    gone = families_mod.retirements(fam, CENSUS)
    state = "in force" if families_mod.in_force(fam, days[-1]) else f"in force from {fam['start'].isoformat()}"
    lines += [f"### {fam['name']} ({state})", "",
              "- Counting on " + days[-1] + ": " + ", ".join(m["name"] for m in now)]
    for m in fam["members"]:
        if m["checkpoint"] in gone:
            lines.append(f"- {m['name']}: no longer counting from {gone[m['checkpoint']][0]}; {gone[m['checkpoint']][1]}")
    leads = []
    for i, old in enumerate(now[:-1]):
        for new in now[i + 1:]:
            streak = 0
            for d in reversed(days):
                a = CENSUS.qualifying(d, new["checkpoint"], new["accepted"])
                b = CENSUS.qualifying(d, old["checkpoint"], old["accepted"])
                if a is None or b is None or len(a) <= len(b):
                    break
                streak += 1
            a = CENSUS.qualifying(days[-1], new["checkpoint"], new["accepted"])
            b = CENSUS.qualifying(days[-1], old["checkpoint"], old["accepted"])
            text = (f"leading {streak} of {STICKINESS_DAYS} consecutive days" if streak else "not leading")
            lines.append(f"- {new['name']} against {old['name']}: {text}, "
                         f"{len(a) if a is not None else '-'} to {len(b) if b is not None else '-'} today")
            leads.append({"newer": new["checkpoint"], "older": old["checkpoint"], "streak": streak})
    lines.append("")
    fam_site.append({"id": fam["id"], "name": fam["name"], "from": fam["start"].isoformat(),
                     "in_force": families_mod.in_force(fam, days[-1]),
                     "counting": [m["checkpoint"] for m in now],
                     "retired": [{"checkpoint": k, "from": v[0], "why": v[1]} for k, v in gone.items()],
                     "leads": leads})

# Watchlist.
lines += ["## Watchlist", "",
          "Models seen in the census with five or more providers at a single declared",
          "precision that are not listed above. Check whether they belong in a grade.", ""]
latest_dir = os.path.join("data", "census", days[-1], "endpoints")
known = {e["openrouter_id"] for entries in cfg["grades"].values() for e in entries}
found = []
for path in glob.glob(os.path.join(latest_dir, "*.json")):
    try:
        with open(path) as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        continue
    body = data.get("data") or {}
    mid = body.get("id")
    if not mid or mid in known or mid in cfg.get("ignore", []):
        continue
    by_prec = {}
    for ep in body.get("endpoints") or []:
        by_prec.setdefault(ep.get("quantization") or "unspecified", set()).add(ep.get("provider_name", "unknown"))
    by_prec.pop("unspecified", None)
    if not by_prec:
        continue
    best_prec, best = max(by_prec.items(), key=lambda kv: len(kv[1]))
    if len(best) >= 5:
        found.append((len(best), mid, best_prec))
found.sort(reverse=True)
for n, mid, prec in found[:25]:
    lines.append(f"- {mid}: {n} providers at {prec}")
if not found:
    lines.append("- none")

os.makedirs("data", exist_ok=True)
with open(OUT, "w") as f:
    f.write("\n".join(lines) + "\n")
# Machine-readable copy for the website, built from the SAME series, stickiness
# and watchlist computed above, so the page and track.md cannot disagree.
def _unpublished(name):
    low = name.lower()
    return "not published" in low or "monitoring only" in low


site = {
    "schema_version": 1,
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "first_day": days[0],
    "latest_day": days[-1],
    "days": days,
    "stickiness_days": STICKINESS_DAYS,
    "grades": [],
    "watchlist": [{"id": mid, "providers": n, "precision": prec} for n, mid, prec in found[:25]],
    "families": fam_site,
}
for grade, entries in cfg["grades"].items():
    ref = next((e for e in entries if e.get("reference")), None)
    g = {
        "name": grade,
        "short": grade.split(" (")[0],
        "published": not _unpublished(grade),
        "reference": ref["openrouter_id"] if ref else None,
        "candidates": [],
    }
    for e in entries:
        per_day = series[(grade, e["openrouter_id"])]
        prec = e["native_precision"]
        state, streak = stickiness.get((grade, e["openrouter_id"]), (None, 0))
        g["candidates"].append({
            "id": e["openrouter_id"],
            "reference": bool(e.get("reference")),
            "native_precision": prec if isinstance(prec, list) else [prec],
            "qualifying": [per_day[d][0] for d in days],
            "all": [per_day[d][1] for d in days],
            "stickiness": None if e.get("reference") else {"state": state, "streak": streak},
            "thinking_optional": None if mandatory.get(e["openrouter_id"]) is None else not mandatory[e["openrouter_id"]],
        })
    site["grades"].append(g)

os.makedirs(os.path.dirname(SITE_OUT), exist_ok=True)
with open(SITE_OUT, "w") as f:
    json.dump(site, f, indent=1)

print(f"Tracked {len(days)} days across {sum(len(v) for v in cfg['grades'].values())} candidates.")
