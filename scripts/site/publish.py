"""
Builds the public price pages, the data files and the daily post from the
assessor's files, after each assessment, in the private repository's Publish
workflow; the mirror then copies docs/ to the public repository, which GitHub
Pages serves at hunterson.org. Nothing is built before a grade's launch date.

Reads one file per checkpoint per day, data/assessments/DATE/SLUG.json, in
the contract described in launch/sample.py (kept private). For each grade,
the file marked "reference": true gives the price; of the others, the one
with the most providers is shown beside it as the leading challenger, for
information (decision D40).

The headline is the input and the output price together, with the blend
beneath (decision D49). Notes for the site, such as the stale-reference note
(D40, tripwire 11), are read from site_notes.json. They sit below the price,
each collapsed to its title and date, with one line above the price saying
they are there; a note dated the page's own day is open. Notices that change
how the day's figure is read, such as the parallel period or a suspension,
stay above the price. Every note is also on the notes page, notes/, in full.
If oversight has not been
confirmed within 45 days, publication is suspended (decision D50, see
oversight.py and CONTINUITY.md).

Writes, under OUT, for each grade (GRADE is its key, such as "standard"):
    GRADE/index.html            the grade's latest day; rewritten daily
    GRADE/DATE/index.html       the permanent page for each assessment day; written once
    card/GRADE/DATE.html        the image card for the day, rendered to og/GRADE/DATE.png
                                by scripts/site/render_cards.py; written once
    tweet/GRADE/DATE.txt        the daily post; written once
and once for the site:
    tweet/notice/DATE.txt       the notice that publication is suspended from DATE, posted
                                once by scripts/post.py; written once
    index.html                  the home page: the live grade's latest day; rewritten daily
    data/assessments.json       every day of every grade, for anyone to download
    data/assessments.csv        the same as CSV, with a grade column
    about/index.html            about Hunterson; rewritten daily
    assets/                     styles, the chart script, the fonts and the icon
and, through sitepages.py, the methodology and its versions, the statements,
the licence, the evidence and data pages, each grade's archive, a page for
addresses that do not exist, a feed, the latest figure as JSON and a sitemap.

Day pages and cards are written once. Each carries the fingerprint of the record
it shows, in a meta tag "hunterson-record": if the record is unchanged, a page
already written is kept exactly as it was, even when the site's design has
changed since; if the record would change, the build stops.

While one grade is live, the home page is that grade's latest day. When a
second grade goes live, the build stops until the home page table described
in launch/README.md is added; it never quietly drops a grade.

Usage:
    python3 scripts/site/publish.py ASSESSMENTS_DIR OUT_DIR [--preview]
        [--base-url https://hunterson.org] [--census-url URL] [--contact ADDRESS]
        [--oversight data/oversight.json] [--notes site_notes.json] [--today YYYY-MM-DD]

--preview builds a private preview: it marks every page "noindex", shows a
banner, and is the only mode that accepts illustrative files. Without it, the
build refuses illustrative files and refuses to change any file that is
written once. Uses only the Python standard library.
"""
import argparse
import csv
import datetime as dt
import hashlib
import datetime
import html
import io
import json
import os
import re
import shutil
import sys
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)        # for oversight.py, beside this file
SHOW_SHADOW = True          # show the shadow period in the history, labelled; see README
BLEND = "16 input tokens to 1 output token"
REPO_HOME = "https://github.com/Hunterson42/Hunterson"
DOCS_ROOT = os.path.dirname(os.path.dirname(HERE))      # the repository, for METHODOLOGY.md and the rest
# The site's menu and footer links, the same on every page. Paths are from the site's root.
NAV = [("", "Price"), ("methodology/", "Methodology"), ("census/", "Census"), ("data/", "Data"), ("cite/", "Cite"),
       ("about/", "About")]
FOOT = [("about/", "About"), ("methodology/", "Methodology"), ("evidence/", "Evidence"),
        ("notes/", "Notes"), ("conflicts/", "Interests and conflicts"), ("continuity/", "Continuity"), ("iosco/", "IOSCO statement"),
        ("licence/", "Licence"), (REPO_HOME, "Source code")]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
# The grades, in the fixed order used everywhere: pages, tables and the colours
# of any future comparison chart (categorical slots 1, 2 and 3). Bands follow
# the methodology; the Frontier floor is provisional.
GRADES = [
    {"key": "standard", "name": "Standard", "product": "Hunterson Standard Inference, Europe",
     "band": "Standard covers models that use 30 billion active parameters or fewer for each token."},
    {"key": "heavy", "name": "Heavy", "product": "Hunterson Heavy Inference, Europe",
     "band": "Heavy covers models that use more than 30 billion and up to 70 billion active parameters for each token."},
    {"key": "frontier", "name": "Frontier", "product": "Hunterson Frontier Inference, Europe",
     "band": "Frontier covers models that use more than 70 billion active parameters for each token."},
]
TWEET_LIMIT = 280
URL_WEIGHT = 23             # X counts every link as 23 characters
# Prices against who delivered (methodology, section 16; decision D55), defined in this public note.
LIKE_FOR_LIKE_NOTE = REPO_HOME + "/blob/main/notes/like-for-like.md"
LIKE_FOR_LIKE_MIN = 5       # providers in both figures, the floor of five for a price


class WriteOnceError(Exception):
    pass


# Formatting ---------------------------------------------------------------

def e(s):
    return html.escape(str(s), quote=True)


def d_of(s):
    return dt.date.fromisoformat(s)


def long_date(s):
    d = d_of(s)
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def weekday_date(s):
    return DAYS[d_of(s).weekday()] + " " + long_date(s)


def day_month(s):
    d = d_of(s)
    return "%d %s" % (d.day, MONTHS[d.month - 1])


def money(s):
    return "$" + str(Decimal(s).quantize(Decimal("0.0001")))


def hero_money(s):
    return '<span class="cur">$</span>' + e(Decimal(s).quantize(Decimal("0.0001")))


def pct(x):
    return str(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def change(cur, prev, key="output"):
    """Change against the previous published assessment: (direction, dollars, percent)."""
    a, b = Decimal(cur["price"][key]), Decimal(prev["price"][key])
    diff = a - b
    if diff == 0:
        return "unchanged", "$0.0000", "0.00"
    p = abs(diff) / b * 100
    return ("up" if diff > 0 else "down"), money(abs(diff)), pct(p)


def changes(cur, prev):
    """[(label, direction, dollars, percent)] for the input and the output price (D49)."""
    return [(k,) + change(cur, prev, k) for k in ("input", "output")]


def ratio(a, b):
    """a / b to four places, halves up, as a string; None without both."""
    if not a or not b or Decimal(b) == 0:
        return None
    return str((Decimal(a) / Decimal(b)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def signed_pct(x):
    """A fraction as a signed percentage to two places, halves up: "+5.82", "-8.35", "0.00"."""
    q = (x * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return "0.00" if q == 0 else ("+%s" % q if q > 0 else str(q))


def next_assessment_day(date):
    """The assessment day after `date`: the next weekday that is not 25 December or 1 January."""
    d = d_of(date)
    while True:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5 and (d.month, d.day) not in ((12, 25), (1, 1)):
            return d.isoformat()


def iqm4(values):
    """The methodology's interquartile mean (section 7): a quarter of the count, rounded down, dropped at each end."""
    v = sorted(values)
    k = len(v) // 4
    kept = v[k:len(v) - k] if k else v
    return sum(kept, Decimal(0)) / len(kept)


def family_members(rec):
    """The checkpoints of the family a record names, if it is a family's (methodology 1.1), else []."""
    return [m.get("checkpoint") for m in ((rec or {}).get("family") or {}).get("members") or []] + \
           [m.get("checkpoint") for m in ((rec or {}).get("family") or {}).get("retired") or []]


def like_for_like(day, before):
    """What moved a figure since the assessment day before (methodology, section 16; notes/like-for-like.md):
    the change in the price paid among the providers that contributed on both days, worked out by the same
    interquartile mean from the prices paid as each day's page shows them, and the rest of the published change,
    put down to who delivered. Each as a signed percentage, for input and for output. None unless both days
    have a price, `before` is the assessment day just before for the same checkpoint, and at least five
    providers contributed on both."""
    if not day or not before or not day.get("price") or not before.get("price"):
        return None
    same = before.get("checkpoint") == day.get("checkpoint") or before.get("checkpoint") in family_members(day)
    if not same or next_assessment_day(before["date"]) != day["date"]:
        return None

    def paid(rec):
        return {q["provider"]: q for q in rec.get("providers") or []
                if q.get("result") == "contributor" and q.get("input") and q.get("output")}
    a, b = paid(before), paid(day)
    both = sorted(set(a) & set(b))
    if len(both) < LIKE_FOR_LIKE_MIN:
        return None
    out = {"providers": len(both), "since": before["date"]}
    for side in ("input", "output"):
        prices = iqm4([Decimal(b[q][side]) for q in both]) / iqm4([Decimal(a[q][side]) for q in both])
        total = Decimal(day["price"][side]) / Decimal(before["price"][side])
        out[side] = {"prices": signed_pct(prices - 1), "delivered": signed_pct(total / prices - 1)}
    return out


def moved_words(v):
    return "unchanged" if v == "0.00" else ("up %s%%" % v[1:] if v.startswith("+") else "down %s%%" % v[1:])


def moved_text(lfl):
    """"Prices paid by the 12 providers in both figures: input down 8.16%, output down 8.35%. Who delivered:
    input up 6.42%, output up 5.82%." """
    return ("Prices paid by the %d providers in both figures: input %s, output %s. Who delivered: input %s, output %s."
            % (lfl["providers"], moved_words(lfl["input"]["prices"]), moved_words(lfl["output"]["prices"]),
               moved_words(lfl["input"]["delivered"]), moved_words(lfl["output"]["delivered"])))


def moved_any(lfl):
    """Whether any part moved; when nothing did, the change line already says "Unchanged"."""
    return bool(lfl) and any(lfl[side][part] != "0.00" for side in ("input", "output") for part in ("prices", "delivered"))


def moved_html(lfl):
    if not moved_any(lfl):
        return ""
    return ('<p class="fix-moved">What moved it since %s. %s <a href="%s">How this is worked out</a></p>'
            % (day_month(lfl["since"]), e(moved_text(lfl)), LIKE_FOR_LIKE_NOTE))


def day_before(days, idx):
    """The assessment day just before days[idx], if it is in the record with a price; otherwise None."""
    if idx <= 0:
        return None
    b = days[idx - 1]
    return b if b.get("status") == "published" and next_assessment_day(b["date"]) == days[idx]["date"] else None


def discount_depth(day):
    u, p = Decimal(day["undiscounted"]["output"]), Decimal(day["price"]["output"])
    if u <= 0:
        return None
    return pct((u - p) / u * 100)


# Loading ------------------------------------------------------------------

def grade_of(rec):
    for g in GRADES:
        if str(rec.get("grade", "")).lower() == g["name"].lower():
            return g
    raise ValueError("%s: unknown grade %r" % (rec.get("date"), rec.get("grade")))


def leading(others):
    """The leading challenger among a day's other assessments in a grade: the most
    providers in the panel, then the most contributors, then by name (D40)."""
    if not others:
        return None
    return sorted(others, key=lambda r: (-int(r.get("panel") or 0), -int(r.get("contributors") or 0),
                                         str(r.get("name") or r.get("checkpoint"))))[0]


def parallel(rec):
    """The record's parallel period, if it is in one (methodology section 4.5), else None."""
    r = (rec or {}).get("rollover") or {}
    return r if r.get("kind") == "parallel" else None


def switch(rec):
    """The record's change of reference, on the incoming checkpoint's first day as the reference, else None."""
    r = (rec or {}).get("rollover") or {}
    return r if r and r.get("kind") != "parallel" else None


def load(assess_dir):
    """The reference assessment for each grade on each day: {grade key: [day, ...]} in date order.
    Each day carries the leading challenger's assessment, if any, as day["challenger"]; in a parallel
    period, the incoming reference's instead, as day["incoming"], and no challenger."""
    by_grade = {g["key"]: [] for g in GRADES}
    for name in sorted(os.listdir(assess_dir)):
        folder = os.path.join(assess_dir, name)
        if not os.path.isdir(folder):
            continue
        seen, others = {}, {}
        for fn in sorted(os.listdir(folder)):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(folder, fn)) as f:
                rec = json.load(f)
            g = grade_of(rec)
            if not rec.get("reference"):
                others.setdefault(g["key"], []).append(rec)
                continue
            if g["key"] in seen:
                raise ValueError("%s: more than one %s file is marked as the reference" % (name, g["name"]))
            seen[g["key"]] = rec
        for key, rec in seen.items():
            members = set(family_members(rec))
            rest = [r for r in others.get(key) or [] if r.get("checkpoint") not in members]
            incoming = next((r for r in rest if parallel(r) and r.get("status") != "shadow"
                             and parallel(r).get("to_checkpoint") == r.get("checkpoint")), None)
            if incoming:
                rec = dict(rec, incoming=incoming, challenger=None)
            else:
                rec = dict(rec, challenger=leading(rest))
            by_grade[key].append(rec)
    return {k: v for k, v in by_grade.items() if v}


def grade(key):
    return next(g for g in GRADES if g["key"] == key)


def previous_published(days, idx):
    for j in range(idx - 1, -1, -1):
        if days[j]["status"] == "published":
            return days[j]
    return None


# Pieces of the page -------------------------------------------------------

def series(days):
    out = []
    for d in days:
        if d["status"] == "shadow" and not SHOW_SHADOW:
            continue
        p = d.get("price") or {}
        out.append({
            "d": d["date"], "s": d["status"], "ref": d["name"], "c": d["contributors"], "n": d["panel"],
            "r": d.get("reason"),
            "o": float(p["output"]) if p.get("output") else None,
            "i": float(p["input"]) if p.get("input") else None,
            "b": float(p["blended"]) if p.get("blended") else None,
            "roll": (d.get("rollover") or {}).get("ratio"),
        })
    # Keep "</" out of the script block.
    return json.dumps(out, separators=(",", ":")).replace("</", "<\\/")


def change_html(day, prev, g):
    if not day.get("price"):
        if not prev:
            return ""
        return ('<p class="fix-change">The last assessment was input %s and output %s per million tokens, on '
                '<a href="%s">%s</a>.</p>' % (money(prev["price"]["input"]), money(prev["price"]["output"]),
                                             "{{root}}%s/%s/" % (g["key"], prev["date"]), long_date(prev["date"])))
    if switch(day):
        r = switch(day)
        rs = r.get("ratios")
        conv = (" To convert a price on %s, multiply it by %s for output, %s for input or %s blended, the averages over "
                "the parallel period." % (e(r["from"]), e(rs["output"]), e(rs["input"]), e(rs["blended"])) if rs
                else " Conversion ratio %s." % e(r["ratio"]) if r.get("ratio") else "")
        return ('<p class="fix-change">The reference changed today, from %s to %s.%s</p>'
                % (e(r["from"]), e(day["name"]), conv))
    if not prev:
        return '<p class="fix-change">The first assessment.</p>' if day["status"] == "published" else ""
    parts = changes(day, prev)
    if all(p[1] == "unchanged" for p in parts):
        return '<p class="fix-change">Unchanged since %s.</p>' % day_month(prev["date"])
    out = []
    for i, (key, direction, dollars, p) in enumerate(parts):
        label = key.capitalize() if i == 0 else key
        if direction == "unchanged":
            out.append("%s unchanged" % label)
        else:
            glyph = "&#9650;" if direction == "up" else "&#9660;"
            out.append('<span class="dir" aria-hidden="true">%s</span>%s %s %s, or %s%%' % (glyph, label, direction, dollars, p))
    return '<p class="fix-change">%s, since %s</p>' % ("; ".join(out), day_month(prev["date"]))


def change_and_moved_html(days, idx, prev, g):
    """The change line, and beneath it what moved the figure, where section 16's split can be made."""
    day = days[idx]
    line = change_html(day, prev, g)
    if not line or switch(day):
        return line
    moved = moved_html(like_for_like(day, day_before(days, idx)))
    return line + "\n" + moved if moved else line


def record_html(day):
    rows = []

    def row(label, value, note=None):
        rows.append('      <dt>%s</dt><dd>%s%s</dd>' % (e(label), value, "<small>%s</small>" % e(note) if note else ""))

    if day.get("price"):
        row("Blended", e(money(day["price"]["blended"])), BLEND)
    if not day.get("suspended"):
        row("Contributors", "%d of %d" % (day["contributors"], day["panel"]), "providers tested")
    fam = day.get("family")
    if fam:
        mix = ", ".join("%s on %s" % (m.get("contributors") or "none", m["name"]) for m in fam.get("members") or [])
        row("Model", e(day["name"]), "the reference family; contributors bought " + mix if mix else "the reference family")
    else:
        row("Model", e(day["name"]), "the reference, as the lab published it")
    w = day.get("window") or {}
    if w.get("start_utc") and w.get("end_utc"):
        row("Bought", "%s to %s UTC" % (w["start_utc"][11:16], w["end_utc"][11:16]), "through OpenRouter, from London")
    if day.get("undiscounted") and day.get("price"):
        dd = discount_depth(day)
        row("Before discounts", "%s input, %s output" % (e(money(day["undiscounted"]["input"])), e(money(day["undiscounted"]["output"]))),
            "discounts take off %s%% of the output price" % dd if dd else None)
    return "\n".join(rows)


def panel_html(day):
    if day.get("suspended"):
        return ("No figure was published for this day, because publication was suspended. The purchases were made "
                "and recorded, and are kept privately with their fingerprints."), ""
    contributors = sorted([p for p in day["providers"] if p["result"] == "contributor"],
                          key=lambda p: Decimal(p["output"]))
    excluded = sorted([p for p in day["providers"] if p["result"] != "contributor"], key=lambda p: p["provider"].lower())
    first_in = next((i for i, p in enumerate(contributors) if p.get("in_mean")), 0)
    rows = []

    def on(p):
        return '<span class="why">on %s</span>' % e(p["member"]) if p.get("member") else ""
    for i, p in enumerate(contributors):
        if p.get("in_mean"):
            res, short = "In the average", "In the average"
        else:
            end = "Lowest" if i < first_in else "Highest"
            res = "Left out of the average<span class=\"why\">%s quarter of prices</span>" % end
            short = "Left out: %s quarter" % end.lower()
        rows.append('          <tr><th scope="row">%s%s<span class="why res-m">%s</span></th><td class="r">%s</td><td class="r">%s</td><td class="res">%s</td></tr>'
                    % (e(p["provider"]), on(p), short, e(money(p["input"])), e(money(p["output"])), res))
    for p in excluded:
        why = e(p.get("reason") or "")
        rows.append('          <tr class="out"><th scope="row">%s%s<span class="why res-m">Excluded: %s</span></th><td class="r"></td><td class="r"></td>'
                    '<td class="res">Excluded<span class="why">%s</span></td></tr>' % (e(p["provider"]), on(p), why, why))
    n_c = len(contributors)
    k = n_c // 4
    intro = "%d providers were tested. %d passed every test and contributed" % (day["panel"], n_c)
    if not day.get("price"):
        intro += ", fewer than the five needed to publish a price."
    elif k:
        intro += "; the price is the average of the middle %d, leaving out the lowest %d and the highest %d." % (n_c - 2 * k, k, k)
    else:
        intro += "; the price is the average of all of them."
    if excluded:
        intro += " %d %s excluded, for the reason shown." % (len(excluded), "was" if len(excluded) == 1 else "were")
    fam = day.get("family")
    if fam:
        bought = [m for m in fam.get("members") or [] if m.get("bought")]
        intro += (" Each provider was bought on the newest member of the family that it sells: "
                  + "; ".join("%d on %s, %d of them contributing" % (m["bought"], m["name"], m.get("contributors") or 0)
                              for m in bought) + ".")
    return intro, "\n".join(rows)


def recent_html(days, upto_idx, root, g):
    pool = [d for d in days[:upto_idx + 1] if d["status"] != "shadow"] or days[:upto_idx + 1]
    rows = []
    for d in reversed(pool[-10:]):
        label = long_date(d["date"]) + (" (shadow)" if d["status"] == "shadow" else "")
        link = '<a href="%s%s/%s/">%s</a>' % (root, g["key"], d["date"], e(label)) if d["status"] != "shadow" else e(label)
        if d.get("price"):
            cells = '<td class="r">%s</td><td class="r">%s</td><td class="r wide">%s</td>' % (
                e(money(d["price"]["input"])), e(money(d["price"]["output"])), e(money(d["price"]["blended"])))
        elif d["status"] == "shadow":
            cells = '<td class="r" colspan="2">No figure yet</td><td class="r wide"></td>'
        else:
            cells = '<td class="r" colspan="2">Not published</td><td class="r wide"></td>'
        count = "" if d.get("suspended") else "%d of %d" % (d["contributors"], d["panel"])
        rows.append('          <tr><th scope="row">%s</th>%s<td class="r">%s</td></tr>' % (link, cells, count))
    return "\n".join(rows)


def parallel_tweet_body(day, short=False):
    """The post's body in a parallel period: both references, the ratio and the day of the period."""
    r = parallel(day)
    inc = day.get("incoming") or {"name": r["to"], "contributors": 0, "price": None}

    def line(rec, label):
        if rec.get("price"):
            return "%s: input %s, output %s" % (label, money(rec["price"]["input"]), money(rec["price"]["output"]))
        return "%s: not published, %d contributors" % (label, rec["contributors"])
    lines = ["Per million tokens:", line(day, "Reference" if short else day["name"]),
             line(inc, "Incoming" if short else inc["name"])]
    ratio_out = (r.get("daily_ratio") or {}).get("output")
    if r["day"] == r["days"]:
        avg = r.get("average")
        lines.append("Last day side by side. Average ratio %s over %d days." % (avg["output"], avg["days"]) if avg
                     else "Last day side by side.")
    else:
        lines.append(("Ratio %s. " % ratio_out if ratio_out else "No ratio today. ") +
                     ("Day 1 of %d: the reference is changing." % r["days"] if r["day"] == 1
                      else "Day %d of %d side by side." % (r["day"], r["days"])))
    return "\n".join(lines) + "\n"


def tweet_text(day, prev, base_url, g):
    url = "%s/%s/%s/" % (base_url, g["key"], day["date"])
    head = "%s\n%s\n\n" % (g["product"], long_date(day["date"]))
    if parallel(day):
        for short in (False, True):
            text = head + parallel_tweet_body(day, short) + "\n" + url
            if len(text) - len(url) + URL_WEIGHT <= TWEET_LIMIT:
                return text
        raise ValueError("post for %s is over %d characters" % (day["date"], TWEET_LIMIT))
    if not day.get("price"):
        body = "Not published: %s.\n" % (day.get("reason") or "too few contributors")
        if prev:
            body += "Last assessment: input %s, output %s per million tokens, %s.\n" % (
                money(prev["price"]["input"]), money(prev["price"]["output"]), day_month(prev["date"]))
    else:
        p = day["price"]
        lines = ["Input %s, output %s per million tokens" % (money(p["input"]), money(p["output"]))]
        if switch(day):
            lines.append("New reference, ratio %s" % switch(day)["ratio"] if switch(day).get("ratio") else "New reference")
        elif prev:
            parts = changes(day, prev)
            if all(x[1] == "unchanged" for x in parts):
                lines.append("Unchanged")
            else:
                lines.append(", ".join("%s %s" % (k if i else k.capitalize(), "unchanged" if d == "unchanged" else "%s %s%%" % (d, pc))
                                       for i, (k, d, _, pc) in enumerate(parts)))
        else:
            lines.append("The first assessment")
        body = "%s\nBlended %s. %d contributors. %s.\n" % ("\n".join(lines), money(p["blended"]), day["contributors"], day["name"])
    text = head + body + "\n" + url
    weight = len(text) - len(url) + URL_WEIGHT
    if weight > TWEET_LIMIT:
        raise ValueError("post for %s is %d characters, over %d" % (day["date"], weight, TWEET_LIMIT))
    return text


def notice_text(opts, g):
    """The post announcing that publication is suspended (D50, CONTINUITY.md)."""
    text = ("%s\nPublication is suspended from %s: oversight of the figures has not been confirmed within %d days. "
            "No figure is published until it is.\n\nWhat happens when Hunterson cannot continue:\n%s"
            % (g["product"], long_date(opts["suspended_since"]), opts.get("lapse_days") or 45, opts["base_url"] + "/continuity/"))
    if len(text) - len(opts["base_url"] + "/continuity/") + URL_WEIGHT > TWEET_LIMIT:
        raise ValueError("the suspension notice is over %d characters" % TWEET_LIMIT)
    return text


# Assembly -----------------------------------------------------------------

def fill(template, values):
    out = template
    for k, v in values.items():
        out = out.replace("{{%s}}" % k, v)
    return out


def href(root, path):
    if "://" in path:
        return path
    return root + path if (root or path) else "./"


def nav_html(root, current=None):
    links = "\n".join('    <a href="%s"%s>%s</a>' % (e(href(root, p)), ' aria-current="page"' if t == current else "", t)
                      for p, t in NAV)
    return '  <nav aria-label="Site">\n%s\n  </nav>' % links


def foot_links_html(root):
    return "".join('<a href="%s">%s</a>' % (e(href(root, p)), t) for p, t in FOOT)


def head_links(root):
    return ('<link rel="icon" href="%sassets/favicon.svg" type="image/svg+xml">\n'
            '<link rel="icon" href="%sassets/favicon-32.png" sizes="32x32" type="image/png">\n'
            '<link rel="apple-touch-icon" href="%sassets/apple-touch-icon.png">\n'
            '<link rel="alternate" type="application/atom+xml" title="Hunterson, the daily price" href="%sfeed.xml">\n'
            % (root, root, root, root))


def record_of(day, prev):
    """The fingerprint of what a day's page and card show: its figures, its providers, the challenger
    and the change from the previous published day. Not the design of the page."""
    fields = {k: day.get(k) for k in ("date", "status", "reason", "name", "checkpoint", "price", "undiscounted",
                                      "contributors", "panel", "published_utc", "methodology_version", "rollover",
                                      "window", "suspended")}
    fields["providers"] = [[q.get("provider"), q.get("result"), q.get("input"), q.get("output"), q.get("in_mean"),
                            q.get("reason")] for q in day.get("providers") or []]
    c = day.get("challenger") or {}
    fields["challenger"] = [c.get("name") or c.get("checkpoint"), c.get("price"), c.get("contributors"), c.get("panel")] if c else None
    fields["previous"] = [prev["date"], prev.get("price")] if prev else None
    i = day.get("incoming")
    if i:                       # only in a parallel period, so the records of other days are unchanged
        fields["incoming"] = [i.get("name"), i.get("status"), i.get("price"), i.get("contributors"), i.get("panel"),
                              i.get("rollover"), [[q.get("provider"), q.get("result"), q.get("input"), q.get("output"),
                                                   q.get("in_mean"), q.get("reason")] for q in i.get("providers") or []]]
    return "sha256:" + hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def record_meta(record):
    return '<meta name="hunterson-record" content="%s">\n' % record


def legacy_marks(day):
    """What a page written before records were fingerprinted must still show, to be kept."""
    if day.get("price"):
        return [long_date(day["date"]), day["price"]["input"], day["price"]["output"]]
    return [long_date(day["date"]), "Not published"]


def figure_html(day, prev):
    if not day.get("price"):
        reason = day.get("reason") or "too few contributors"
        return '<p class="fix-figure closed">Not published</p>', e(reason[0].upper() + reason[1:] + ".")
    p = day["price"]
    return ('<div class="fix-pair"><div><p class="fix-label">Input</p><p class="fix-figure">%s</p></div>'
            '<div><p class="fix-label">Output</p><p class="fix-figure">%s</p></div></div>'
            % (hero_money(p["input"]), hero_money(p["output"])), "per million tokens, input and output")


def challenger_html(day, g):
    """The leading challenger, beside the reference, for information (D40)."""
    c = day.get("challenger")
    if not c or day["status"] == "shadow" and not day.get("price") and not c.get("price"):
        return ""
    name = e(c.get("name") or c.get("checkpoint"))
    if c.get("price"):
        r = ratio(c["price"]["output"], (day.get("price") or {}).get("output"))
        text = ("%s has the most providers after the reference. Assessed in the same way today: input %s, output %s "
                "per million tokens, from %d of %d contributors" % (name, e(money(c["price"]["input"])),
                                                                    e(money(c["price"]["output"])), c["contributors"], c["panel"]))
        text += ("; its output price is %s times the reference's." % e(Decimal(r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
                 if r else ".")
    else:
        text = ("%s has the most providers after the reference. Assessed in the same way today, it had %d of %d "
                "contributors, fewer than the five needed for a figure." % (name, c["contributors"], c["panel"]))
    text += " Shown for information: it is not an assessment of the grade, and it does not change the figures above."
    return ('<section class="block" id="challenger" aria-labelledby="ch-h">\n    <h2 id="ch-h">The leading challenger</h2>\n'
            '    <p>%s</p>\n  </section>' % text)


def period_notice(day, root):
    """In a parallel period, what is happening and until when (methodology section 4.5)."""
    r = parallel(day)
    if not r:
        return ""
    method = '<a href="%smethodology/">section 4.5 of the methodology</a>' % root
    text = ("The reference is changing. %s, under %s, %s is published beside %s for %d assessment days, from %s to %s; "
            "today is day %d. From %s, %s is the reference." % (
                "From today" if r["day"] == 1 else "Since %s" % long_date(r["first_day"]), method, e(r["to"]), e(r["from"]),
                r["days"], long_date(r["first_day"]), long_date(r["last_day"]), r["day"], weekday_date(r["switch_day"]),
                e(r["to"])))
    if r.get("emergency"):
        text += (" The period was shortened under the emergency rule of the same section, because %s had fewer than "
                 "five contributors on five assessment days in a row." % e(r["from"]))
    if r["day"] == r["days"]:
        avg = r.get("average")
        if avg:
            text += (" Today is the last day of the period. Over the %d days on which both were published, the average "
                     "of the daily ratios is %s for output, %s for input and %s blended: multiply a price on %s by "
                     "these to convert it to %s." % (avg["days"], e(avg["output"]), e(avg["input"]), e(avg["blended"]),
                                                     e(r["from"]), e(r["to"])))
        else:
            text += " Today is the last day of the period. There was no day on which both were published, so there is no average ratio."
    return '<p class="notice" role="note">%s</p>' % text


def incoming_before(before, c):
    """The incoming reference's record on the day before: its incoming or challenger record, same checkpoint."""
    if not before or not c:
        return None
    for r in (before.get("incoming"), before.get("challenger")):
        if r and r.get("checkpoint") == c.get("checkpoint") and r.get("price"):
            return dict(r, date=before["date"])
    return None


def incoming_html(day, before=None):
    """In a parallel period, the incoming reference, published beside the reference: its figures and the
    ratio near the top of the page, and its providers below the reference's. Two pieces of HTML."""
    c = day.get("incoming")
    if not c:
        return "", ""
    r = parallel(c)
    name, old = e(c["name"]), e(r["from"])
    if c.get("price"):
        p = c["price"]
        text = ("Published beside %s in this period, assessed in the same way: input %s, output %s and blended %s "
                "per million tokens, from %d of %d contributors." % (old, e(money(p["input"])), e(money(p["output"])),
                                                                  e(money(p["blended"])), c["contributors"], c["panel"]))
        dr = r.get("daily_ratio")
        text += (" Its prices are %s times %s's for output, %s for input and %s blended." % (
            e(dr["output"]), old, e(dr["input"]), e(dr["blended"])) if dr else
            " %s has no price today, so there is no ratio." % old)
        lfl = like_for_like(dict(c, date=day["date"]), incoming_before(before, c))
        if moved_any(lfl):
            text += " What moved it since %s. %s" % (day_month(lfl["since"]), moved_text(lfl))
    else:
        text = ("Published beside %s in this period, assessed in the same way. Today it had %d of %d contributors, "
                "fewer than the five needed for a price, so there is no ratio." % (old, c["contributors"], c["panel"]))
    summary = ('<section class="block" id="incoming" aria-labelledby="in-h">\n    <h2 id="in-h">The incoming reference: %s</h2>\n'
               '    <p>%s</p>\n    <p class="links"><a href="#incoming-panel">The providers behind its figure</a></p>\n'
               '  </section>' % (name, text))
    intro, rows = panel_html(c)
    table = ('<section class="block" id="incoming-panel" aria-labelledby="inp-h">\n    <h2 id="inp-h">The providers behind %s</h2>\n'
             '    <p>%s</p>\n    <div class="tablewrap">\n      <table>\n'
             '        <thead><tr><th scope="col">Provider</th><th scope="col" class="r">Input</th><th scope="col" class="r">Output</th>'
             '<th scope="col" class="res">Result</th></tr></thead>\n        <tbody>\n%s\n        </tbody>\n      </table>\n    </div>\n'
             '  </section>' % (name, e(intro), rows))
    return summary, table


def notes_for(notes, g, day_date, kind):
    """The notes a page shows, newest first: on a day page, those dated that day; on the
    grade's latest page, those from the previous 30 days."""
    out = []
    for n in notes or []:
        if n.get("grade", g["key"]) != g["key"]:
            continue
        nd = n.get("date")
        if kind == "day" and nd != day_date:
            continue
        if kind != "day" and not (nd and 0 <= (d_of(day_date) - d_of(nd)).days <= 30):
            continue
        out.append(n)
    return sorted(out, key=lambda n: n.get("date") or "", reverse=True)


def note_anchor(n):
    """A note's permanent anchor, the same on every page: its date and its title."""
    return "note-%s-%s" % (n.get("date") or "", re.sub(r"[^a-z0-9]+", "-", (n.get("title") or "note").lower()).strip("-"))


def notes_html(notes, g, day_date, kind, root=""):
    """The page's notes, below the price, newest first, each collapsed to its title and date and
    opened with a tap; a note dated the page's own day is open. Empty when there are none."""
    shown = notes_for(notes, g, day_date, kind)
    if not shown:
        return ""
    items = []
    for n in shown:
        a = note_anchor(n)
        items.append('    <details class="note" id="%s"%s><summary><span class="note-title">%s</span> '
                     '<span class="note-date">%s</span></summary>\n      <p>%s</p>\n'
                     '      <p class="note-link"><a href="%snotes/#%s">Permanent link to this note</a></p>\n    </details>'
                     % (a, " open" if n.get("date") == day_date else "", e(n.get("title", "Note")),
                        e(day_month(n["date"])), e(n.get("text", "")), root, a))
    return ('<section class="block notes" id="notes" aria-labelledby="notes-h">\n    <h2 id="notes-h">%s</h2>\n%s\n'
            '    <p class="notes-all"><a href="%snotes/">Every note</a></p>\n  </section>'
            % ("Note" if len(shown) == 1 else "Notes", "\n".join(items), root))


def notes_line(notes, g, day_date, kind):
    """One line above the price, saying the page has notes below it, and naming the newest."""
    shown = notes_for(notes, g, day_date, kind)
    if not shown:
        return ""
    n, more = shown[0], len(shown) - 1
    title = '<a href="#notes">%s</a>' % e(n.get("title", "Note"))
    if n.get("date") == day_date:
        text = "New note today: %s, below the price%s." % (
            title, "" if not more else ", with %s" % ("one earlier note" if more == 1 else "%d earlier notes" % more))
    else:
        text = "%s: %s, %s%s, below the price." % ("Note" if not more else "Notes", title, e(day_month(n["date"])),
                                                     "" if not more else ", and %d more" % more)
    return '<p class="notes-line">%s</p>' % text


def methodology_line(version, root, opts):
    """'methodology version N', linked to that version's page where the site has one."""
    if version and version in opts.get("methodology_versions", ()):
        return '<a href="%smethodology/%s/">methodology version %s</a>' % (root, e(version), e(version))
    return "methodology version %s" % e(version or "")


def page(days, idx, kind, opts, template, g):
    """kind: "home" (the site's front page), "grade" (GRADE/, its latest day) or "day" (GRADE/DATE/)."""
    day, prev = days[idx], previous_published(days, idx)
    root = {"home": "", "grade": "../", "day": "../../"}[kind]
    base = opts["base_url"]
    permalink = "%s/%s/%s/" % (base, g["key"], day["date"])
    canonical = {"home": base + "/", "grade": "%s/%s/" % (base, g["key"]), "day": permalink}[kind]
    fig, unit = figure_html(day, prev)
    cite = ""
    if day.get("price"):
        cite_text = "%s, %s: input %s, output %s per million tokens. %s" % (
            g["product"], long_date(day["date"]), money(day["price"]["input"]), money(day["price"]["output"]), permalink)
        cite = ('<div class="cite"><p id="cite-text">%s</p><p class="cite-act"><button type="button" id="copy-cite">Copy</button>'
                '<a href="%scite/">How to cite</a></p></div>' % (e(cite_text), root))
    intro, panel_rows = panel_html(day)
    if not day.get("price"):
        title_fig = "not published"
        description = "No assessment on %s: %s." % (long_date(day["date"]), day.get("reason") or "too few contributors")
    else:
        title_fig = "input %s, output %s per million tokens" % (money(day["price"]["input"]), money(day["price"]["output"]))
        description = ("Delivered open-weight AI inference, %s: %s per million output tokens, %s input, %s blended. %d contributors."
                       % (long_date(day["date"]), money(day["price"]["output"]), money(day["price"]["input"]),
                          money(day["price"]["blended"]), day["contributors"]))
    notice = ""
    if opts["preview"]:
        notice = ('<p class="notice" role="note">Private preview. %s Not published.</p>'
                  % ("Illustrative figures for design only; these are not assessments." if day.get("illustrative")
                     else "Shadow period figures; these are not assessments." if day["status"] == "shadow" else ""))
    elif kind == "day":
        notice = ('<p class="notice" role="note">This is the permanent record for %s. It is never changed. '
                  '<a href="../">See the latest assessment</a>.</p>' % long_date(day["date"]))
    if kind != "day" and opts.get("suspended_since"):
        notice += ('\n<p class="notice" role="note">Publication is suspended. Oversight of these figures was last '
                   'confirmed on %s, so no figure has been published since %s; when it resumes, the gap will show as a '
                   'break in the series. The figures below are from the last assessment published. '
                   '<a href="%s">What happens when Hunterson cannot continue</a>.</p>'
                   % (long_date(opts["last_confirmed"]), long_date(opts["suspended_since"]), root + "continuity/"))
    if parallel(day):
        notice += "\n" + period_notice(day, root)
    date_line = weekday_date(day["date"])
    if day.get("published_utc") and day["status"] == "published":
        date_line += ", published %s UTC" % day["published_utc"][11:16]
    about = ("The price of AI inference, measured by buying it. Each weekday between 14:00 and 15:00 UTC, from London, "
             "Hunterson buys the same test job from every provider serving %s through one marketplace, and keeps the receipts. "
             "The figures are the averages of what the middle half of qualifying providers charged, per million input and per million output tokens. "
             "%s A token is about three quarters of a word." % (e(day["name"]), e(g["band"])))
    values = {
        "title": e("%s: %s, %s" % (g["product"], title_fig, long_date(day["date"]))), "product": e(g["product"]),
        "description": e(description), "canonical": e(canonical), "og_title": e("%s, %s" % (title_fig[0].upper() + title_fig[1:], long_date(day["date"]))),
        "og_image": e("%s/og/%s/%s.png" % (base, g["key"], day["date"])),
        "og_alt": e("%s, %s: %s" % (g["product"], long_date(day["date"]), title_fig)),
        "robots": '<meta name="robots" content="noindex">\n' if opts["preview"] else "",
        "root": root, "home": root or "./", "nav": nav_html(root, "Price" if kind == "home" else None),
        "head_links": head_links(root), "record_meta": record_meta(record_of(day, prev)),
        "methodology_url": e(root + "methodology/"), "evidence_url": e(root + "evidence/"),
        "archive_url": e("%s%s/archive/" % (root, g["key"])), "foot_links": foot_links_html(root),
        "methodology_line": methodology_line(day.get("methodology_version"), root, opts),
        "notice": notice, "date_long": e(long_date(day["date"])), "date_line": e(date_line),
        "notes_line": notes_line(opts.get("notes"), g, day["date"], kind),
        "notes": notes_html(opts.get("notes"), g, day["date"], kind, root),
        "figure": fig, "unit_line": unit, "change": change_and_moved_html(days, idx, prev, g).replace("{{root}}", root), "cite": cite,
        "record": record_html(day), "about": about,
        "challenger": incoming_html(day, day_before(days, idx))[0] if day.get("incoming") else challenger_html(day, g),
        "incoming_panel": incoming_html(day, day_before(days, idx))[1],
        "panel_heading": "The providers behind this figure", "panel_intro": e(intro), "panel_rows": panel_rows,
        "recent_rows": recent_html(days, idx, root, g), "series_json": series(days[:idx + 1]),
        "base_url": e(base), "contact": e(opts["contact"]),
        "permalink_line": 'Permanent link for this assessment: <a href="%s">%s</a>' % (e(permalink), e(permalink)),
    }
    out = fill(template, values)
    if "{{" in out:
        raise ValueError("unfilled placeholder in page for " + day["date"])
    return out


def card_name(day):
    """The name on the image card: a family's short name, since its full name does not fit."""
    return ((day.get("family") or {}).get("short_name")) or day["name"]


def card(days, idx, opts, template, g):
    day, prev = days[idx], previous_published(days, idx)
    fig, unit = figure_html(day, prev)
    fig = fig.replace("fix-figure", "fig").replace("fix-pair", "pair").replace("fix-label", "lab")
    chg = re.sub(r"</?a[^>]*>", "", change_html(day, prev, g).replace("fix-change", "chg"))
    published = [d for d in days[:idx + 1] if d["status"] == "published"]
    side, wide = "", ""
    if not day.get("price"):
        wide = " wide"
    elif len(published) >= 10:
        last30 = published[-30:]
        side = '<div class="side"><p class="label">Last %d assessments, output</p><div id="chart"></div></div>' % len(last30)
    else:
        p = day["price"]
        side = ('<div class="side"><dl><dt>Blended</dt><dd>%s</dd>'
                '<dt>Contributors</dt><dd>%d of %d</dd></dl></div>' % (money(p["blended"]), day["contributors"], day["panel"]))
    chart_days = published[-30:] if side and 'id="chart"' in side else []
    values = {
        "title": e("Hunterson card %s %s" % (g["key"], day["date"])), "product": e(g["product"]), "root": "../../",
        "date_long": e(long_date(day["date"])), "figure": fig,
        "unit_line": unit, "change": chg, "side": side, "wide": wide,
        "url_short": e("%s/%s/%s/" % (opts["base_url"].replace("https://", ""), g["key"], day["date"])),
        "contributors_line": e(card_name(day) if "<dl>" in side else "%d contributors. %s" % (day["contributors"], card_name(day))),
        "stamp": '<span class="stamp">Illustrative</span>' if day.get("illustrative") else "",
        "record_meta": record_meta(record_of(day, prev)),
        "series_json": series(chart_days),
    }
    out = fill(template, values)
    if "{{" in out:
        raise ValueError("unfilled placeholder in card for " + day["date"])
    return out


def exports(by_grade, base):
    rows, groups = [], []
    for g in GRADES:
        days = by_grade.get(g["key"], [])
        if not days:
            continue
        grows = export_rows(days, base, g)
        rows += grows
        groups.append({"grade": g["key"], "name": g["name"], "product": g["product"], "band": g["band"], "days": grows})
    rows.sort(key=lambda r: (r["date"], [x["key"] for x in GRADES].index(r["grade"])))
    doc = {"schema": 3, "publisher": "Hunterson",
           "licence": base + "/licence/",
           "licence_terms": "Free to use with credit. Use in contracts, financial products or indices needs a "
                            "free registration. Distribution as a data service needs an agreement.",
           "unit": "US dollars per million tokens", "blend": BLEND,
           "note": "Rows with status 'shadow' were produced before a grade's first assessment and are not assessments. "
                   "The challenger columns give the leading challenger's figures, for information; they are not "
                   "assessments of the grade, except in a parallel period (a parallel_day is given), when they give "
                   "the incoming reference, published beside the reference (methodology, section 4.5).",
           "grades": groups}
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()) if rows else ["date"], lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    return json.dumps(doc, indent=1) + "\n", buf.getvalue()


def export_rows(days, base, g):
    rows = []
    for idx, d in enumerate(days):
        if d["status"] == "shadow" and not SHOW_SHADOW:
            continue
        p, u = d.get("price") or {}, d.get("undiscounted") or {}
        rows.append({
            "date": d["date"], "grade": g["key"], "status": d["status"], "reference": d["name"],
            "output": p.get("output"), "input": p.get("input"), "blended": p.get("blended"),
            "contributors": d["contributors"], "panel": d["panel"], "reason": d.get("reason"),
            "output_before_discounts": u.get("output"), "input_before_discounts": u.get("input"),
            "blended_before_discounts": u.get("blended"),
            "rollover_ratio": (d.get("rollover") or {}).get("ratio"),
            "url": "%s/%s/%s/" % (base, g["key"], d["date"]) if d["status"] != "shadow" else None,
        })
        c = d.get("incoming") or d.get("challenger") or {}
        cp = c.get("price") or {}
        par, sw = parallel(d) or {}, switch(d) or {}
        conv = sw.get("ratios") or (par.get("average") if par.get("day") == par.get("days") else None) or {}
        rows[-1].update({
            "challenger": c.get("name") or c.get("checkpoint"), "challenger_input": cp.get("input"),
            "challenger_output": cp.get("output"), "challenger_contributors": c.get("contributors"),
            "challenger_panel": c.get("panel"), "challenger_output_ratio": ratio(cp.get("output"), p.get("output")),
            "challenger_status": c.get("status"),
            "challenger_input_ratio": ratio(cp.get("input"), p.get("input")),
            "challenger_blended_ratio": ratio(cp.get("blended"), p.get("blended")),
            "parallel_day": par.get("day"), "parallel_days": par.get("days"),
            "conversion_output_ratio": conv.get("output"), "conversion_input_ratio": conv.get("input"),
            "conversion_blended_ratio": conv.get("blended"),
        })
        lfl = like_for_like(d, day_before(days, idx)) or {}
        rows[-1].update({
            "like_for_like_providers": lfl.get("providers"),
            "input_change_from_prices": (lfl.get("input") or {}).get("prices"),
            "output_change_from_prices": (lfl.get("output") or {}).get("prices"),
            "input_change_from_delivery": (lfl.get("input") or {}).get("delivered"),
            "output_change_from_delivery": (lfl.get("output") or {}).get("delivered"),
        })
    return rows


RECORD = re.compile(r'<meta name="hunterson-record" content="([^"]+)">')


def write(path, text, once, preview, legacy=()):
    """Write a file. A written-once file that exists is kept as it is: unchanged, or showing the same
    record (the same "hunterson-record" fingerprint, or, if it was written before records were
    fingerprinted, the same date and figures); anything else stops the build."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if once and not preview and os.path.exists(path):
        with open(path) as f:
            old = f.read()
        if old != text:
            new = RECORD.search(text)
            had = RECORD.search(old)
            same = (new and had and had.group(1) == new.group(1)) or \
                   (new and not had and legacy and all(m in old for m in legacy))
            if not same:
                raise WriteOnceError("%s already exists and would change; written-once files are never changed" % path)
        return False
    with open(path, "w") as f:
        f.write(text)
    return True


SUSPENDED_REASON = "publication was suspended, because oversight was not confirmed within 45 days"


def apply_oversight(by_grade, st):
    """Days within a past suspension become days not published; days from the start of
    a current suspension are left out until oversight is confirmed (D50)."""
    import oversight
    out = {}
    for key, days in by_grade.items():
        kept = []
        for d in days:
            if d["status"] != "shadow" and oversight.excluded(d["date"], st):
                if st["suspended_since"] and d["date"] >= st["suspended_since"]:
                    continue
                # Nothing measured that day is shown, not even the providers' prices.
                d = dict(d, status="not_published", price=None, undiscounted=None, reason=SUSPENDED_REASON,
                         challenger=None, suspended=True, providers=[])
            kept.append(d)
        if kept:
            out[key] = kept
    return out


def about_page(opts, template, g):
    values = {"root": "../", "product": e(g["product"]), "methodology_url": "../methodology/",
              "census_url": e(opts["census_url"] if "://" in opts["census_url"] else "../" + opts["census_url"]),
              "evidence_url": "../evidence/", "conflicts_url": "../conflicts/", "continuity_url": "../continuity/",
              "iosco_url": "../iosco/", "base_url": e(opts["base_url"]), "contact": e(opts["contact"]),
              "nav": nav_html("../", "About"), "head_links": head_links("../"), "foot_links": foot_links_html("../"),
              "robots": '<meta name="robots" content="noindex">\n' if opts["preview"] else ""}
    out = fill(template, values)
    if "{{" in out:
        raise ValueError("unfilled placeholder in the about page")
    return out


def build(assess_dir, out_dir, preview=False, base_url="https://hunterson.org",
          census_url="census/", contact="malcolm@hunterson.org", methodology_url=None,
          oversight_status=None, notes=None, docs_root=None):
    import sitepages
    docs_root = docs_root or DOCS_ROOT
    by_grade = load(assess_dir)
    if not by_grade:
        raise ValueError("no reference assessments found in " + assess_dir)
    if not preview and any(d.get("illustrative") for days in by_grade.values() for d in days):
        raise ValueError("illustrative files can only be built as a preview")
    if oversight_status:
        by_grade = apply_oversight(by_grade, oversight_status)
    live = [k for k, days in by_grade.items() if any(d["status"] != "shadow" for d in days)]
    if not live and not preview:
        return 0                          # before the first publication, nothing is built
    if len(live) > 1 and not preview:
        raise ValueError("more than one grade is live (%s); add the home page table described in launch/README.md first"
                         % ", ".join(live))
    home_key = live[0] if live else next(iter(by_grade))
    opts = {"preview": preview, "base_url": base_url.rstrip("/"), "census_url": census_url,
            "contact": contact, "methodology_url": methodology_url, "notes": notes or [],
            "suspended_since": (oversight_status or {}).get("suspended_since"),
            "last_confirmed": (oversight_status or {}).get("last_confirmed"),
            "lapse_days": (oversight_status or {}).get("lapse_days")}
    with open(os.path.join(docs_root, "METHODOLOGY.md"), encoding="utf-8") as f:
        version = sitepages.methodology_version(f.read())[0]
    mdir = os.path.join(out_dir, "methodology")
    opts["methodology_versions"] = {version} | ({v for v in os.listdir(mdir) if os.path.isdir(os.path.join(mdir, v))}
                                               if os.path.isdir(mdir) else set())
    with open(os.path.join(HERE, "page.html")) as f:
        page_t = f.read()
    with open(os.path.join(HERE, "card.html")) as f:
        card_t = f.read()
    with open(os.path.join(HERE, "about.html")) as f:
        about_t = f.read()
    shutil.copytree(os.path.join(HERE, "assets"), os.path.join(out_dir, "assets"), dirs_exist_ok=True)
    built = 0
    for key, days in by_grade.items():
        g = grade(key)
        if key not in live and not preview:
            continue                      # a grade still in its shadow period gets no public pages
        last = len(days) - 1
        if key == home_key:
            write(os.path.join(out_dir, "index.html"), page(days, last, "home", opts, page_t, g), False, preview)
        write(os.path.join(out_dir, key, "index.html"), page(days, last, "grade", opts, page_t, g), False, preview)
        for i, d in enumerate(days):
            if d["status"] == "shadow" and not preview:
                continue
            write(os.path.join(out_dir, key, d["date"], "index.html"), page(days, i, "day", opts, page_t, g), True,
                  preview, legacy_marks(d))
            write(os.path.join(out_dir, "card", key, d["date"] + ".html"), card(days, i, opts, card_t, g), True,
                  preview, legacy_marks(d))
            write(os.path.join(out_dir, "tweet", key, d["date"] + ".txt"),
                  tweet_text(d, previous_published(days, i), opts["base_url"], g), True, preview)
        built += len(days)
    if opts["suspended_since"]:
        write(os.path.join(out_dir, "tweet", "notice", opts["suspended_since"] + ".txt"),
              notice_text(opts, grade(home_key)), True, preview)
    write(os.path.join(out_dir, "about", "index.html"), about_page(opts, about_t, grade(home_key)), False, preview)
    js, csv_text = exports(by_grade if preview else {k: v for k, v in by_grade.items() if k in live}, opts["base_url"])
    write(os.path.join(out_dir, "data", "assessments.json"), js, False, preview)
    write(os.path.join(out_dir, "data", "assessments.csv"), csv_text, False, preview)
    public = by_grade if preview else {k: v for k, v in by_grade.items() if k in live}
    opts["product"] = grade(home_key)["product"]
    sitepages.build(sys.modules[__name__], opts, out_dir, docs_root, public, home_key,
                    csv_text.split("\n", 1)[0].split(","))
    return built


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Hunterson price pages.")
    ap.add_argument("assessments")
    ap.add_argument("out")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--base-url", default="https://hunterson.org")
    ap.add_argument("--census-url", default="census/")
    ap.add_argument("--contact", default="malcolm@hunterson.org")
    ap.add_argument("--oversight", help="data/oversight.json: suspend publication if oversight has lapsed (D50)")
    ap.add_argument("--notes", help="site_notes.json: notes shown on the pages, such as the stale-reference note")
    ap.add_argument("--today", help="YYYY-MM-DD, for the tests; otherwise today in UTC")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone.utc).date()
    st, notes = None, None
    try:
        if a.oversight:
            import oversight
            st = oversight.status(oversight.load(a.oversight), today)
            if st["suspended_since"]:
                print("Publication is suspended: oversight last confirmed %s." % st["last_confirmed"])
        if a.notes and os.path.exists(a.notes):
            with open(a.notes) as f:
                notes = json.load(f).get("notes") or []
        n = build(a.assessments, a.out, a.preview, a.base_url, a.census_url, a.contact,
                  oversight_status=st, notes=notes)
    except (ValueError, WriteOnceError) as err:
        print("STOPPED: %s" % err)
        return 1
    if n == 0:
        print("Nothing to build: no grade has reached its launch date.")
        return 0
    print("Built %d days into %s%s." % (n, a.out, " (preview)" if a.preview else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
