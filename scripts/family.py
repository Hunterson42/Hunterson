"""
Families of checkpoints (methodology 1.1, section 4.5; selection record, rule
1.23; decision D59). Shared by the assessor, the tracker, the tripwires and
the pages.

A family is declared in candidates.json, under "families", with the day the
rule takes effect and its members in order of release, oldest first:

    "families": [{
      "id": "deepseek/deepseek-v4.1-flash-family",
      "name": "DeepSeek V4.1-Flash, newest checkpoint each provider sells",
      "lab": "DeepSeek",
      "from": "2027-01-11",
      "members": [
        {"checkpoint": "deepseek/deepseek-v4.1-flash", "joined": "2026-09-10", "commit": "5254448..."},
        {"checkpoint": "deepseek/deepseek-v4.1-flash-1017", "joined": "2026-10-17", "commit": "1bae0e1..."}
      ]
    }]

Before "from" nothing changes: each checkpoint is assessed on its own, as
under methodology 1.0. From "from", when the grade's reference is one of the
members, the family is the reference.

A member is admitted by a dated pull request that records, in the selection
record, the tests rule 1.23 sets: the same lab, architecture, tokenizer and
published precision, released as an update, at the lab's price for the newest
member on the day before. "joined" is the day the venue first listed it.

A member stops counting, for good, from the first census day on which either:

- a newer member has had more qualifying providers than it on 20 census days
  in a row, counted as the tracker counts (rule 1.4, Rule 10); or
- the lab's own listings on the venue give the two different prices, that day.
  Only a day on which the lab lists both can show a difference: a lab that no
  longer lists the older member has not changed its price.

The census is taken in the morning, before the window, so a member that stops
counting on a census day is not bought in that day's window.

Uses only the Python standard library.
"""
import datetime as dt
import json
import os

import affiliations

STICKINESS_DAYS = 20


def _day(text):
    return dt.date.fromisoformat(text) if isinstance(text, str) else text


def load(candidates):
    """The declared families, checked, with dates parsed. Each member is a dict with
    checkpoint, joined (a date), commit and accepted (its accepted tags)."""
    grades = {}
    for grade_key, entries in candidates.get("grades", {}).items():
        for e in entries:
            p = e["native_precision"]
            grades[e["openrouter_id"]] = (grade_key, p if isinstance(p, list) else [p], e.get("name"))
    out = []
    for f in candidates.get("families") or []:
        for k in ("id", "name", "lab", "from", "members"):
            if not f.get(k):
                raise ValueError(f"candidates.json: a family needs {k!r}: {f.get('id')}")
        members = []
        for m in f["members"]:
            cp = m.get("checkpoint")
            if cp not in grades:
                raise ValueError(f"candidates.json: family {f['id']} names {cp}, which no grade lists")
            members.append({"checkpoint": cp, "joined": _day(m["joined"]), "commit": m.get("commit"),
                            "accepted": grades[cp][1], "name": grades[cp][2] or cp.split("/")[-1]})
        if len({grades[m["checkpoint"]][0] for m in members}) != 1:
            raise ValueError(f"candidates.json: family {f['id']} must stay in one grade")
        if [m["joined"] for m in members] != sorted(m["joined"] for m in members):
            raise ValueError(f"candidates.json: family {f['id']} must list its members oldest first")
        out.append(dict(f, members=members, start=_day(f["from"]),
                        grade=grades[members[0]["checkpoint"]][0].split(" (")[0].split(",")[0].strip()))
    return out


def of_checkpoint(families, checkpoint):
    return next((f for f in families if any(m["checkpoint"] == checkpoint for m in f["members"])), None)


def in_force(family, day):
    return family is not None and _day(day) >= family["start"]


def member_ids(family):
    return [m["checkpoint"] for m in family["members"]]


class Census:
    """Reads the saved census, once per file: qualifying providers and the lab's own prices."""

    def __init__(self, root, groups=None):
        self.root = root
        self.groups = groups if groups is not None else affiliations.load(os.path.join(root, "affiliations.json"))
        self._cache = {}

    def days(self):
        base = os.path.join(self.root, "data", "census")
        return sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))) if os.path.isdir(base) else []

    def endpoints(self, day, checkpoint):
        key = (day, checkpoint)
        if key not in self._cache:
            path = os.path.join(self.root, "data", "census", day, "endpoints", checkpoint.replace("/", "__") + ".json")
            eps = None
            if os.path.exists(path):
                try:
                    with open(path) as f:
                        eps = ((json.load(f).get("data") or {}).get("endpoints")) or []
                except (OSError, ValueError):
                    eps = None
            self._cache[key] = eps
        return self._cache[key]

    def qualifying(self, day, checkpoint, accepted):
        """Distinct providers at an accepted precision, groups counted once, as the tracker counts;
        None if the census has no listing for the checkpoint that day."""
        eps = self.endpoints(day, checkpoint)
        if eps is None:
            return None
        mapping = affiliations.group_of(self.groups, day)
        return {affiliations.canonical(ep.get("provider_name", "unknown"), mapping)
                for ep in eps if (ep.get("quantization") or "unspecified") in accepted}

    def lab_price(self, day, checkpoint, lab):
        """The lab's own listed prices for a checkpoint that day, as a comparable tuple, or None."""
        for ep in self.endpoints(day, checkpoint) or []:
            if ep.get("provider_name") == lab:
                p = ep.get("pricing") or {}

                def num(x):
                    try:
                        return round(float(x) * 1e6, 6)
                    except (TypeError, ValueError):
                        return None
                over = tuple(sorted((tuple(o.get("utc_days") or ()), o.get("utc_start"), o.get("utc_end"),
                                     num(o.get("prompt")), num(o.get("completion")))
                                    for o in p.get("overrides") or []))
                return (num(p.get("prompt")), num(p.get("completion")), over)
        return None


def first_trigger(family, census, old, new):
    """The first census day on which `new` retires `old`, and why; or None."""
    streak = 0
    for d in census.days():
        pa = census.lab_price(d, new["checkpoint"], family["lab"])
        pb = census.lab_price(d, old["checkpoint"], family["lab"])
        if pa is not None and pb is not None and pa != pb:
            return d, f"{family['lab']}'s own prices for {new['name']} and {old['name']} differ"
        a = census.qualifying(d, new["checkpoint"], new["accepted"])
        b = census.qualifying(d, old["checkpoint"], old["accepted"])
        streak = streak + 1 if (a is not None and b is not None and len(a) > len(b)) else 0
        if streak >= STICKINESS_DAYS:
            return d, f"{new['name']} led it on qualifying providers for {STICKINESS_DAYS} census days in a row"
    return None


def retirements(family, census):
    """{member checkpoint: (first census day it no longer counts, why)}, from every census day saved.
    A trigger depends only on the census up to its own day, so reading every day gives the same answer
    for any earlier day."""
    key = ("retirements", family["id"])
    if key not in census._cache:
        out = {}
        members = family["members"]
        for i, old in enumerate(members[:-1]):
            found = [t for t in (first_trigger(family, census, old, new) for new in members[i + 1:]) if t]
            if found:
                out[old["checkpoint"]] = min(found)
        census._cache[key] = out
    return census._cache[key]


def counting(family, census, day):
    """The members that count on `day`, oldest first: joined on or before it and not retired by it."""
    day = _day(day)
    gone = retirements(family, census)
    return [m for m in family["members"]
            if m["joined"] <= day and not (m["checkpoint"] in gone and gone[m["checkpoint"]][0] <= day.isoformat())]
