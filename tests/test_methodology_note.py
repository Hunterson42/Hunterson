"""
Tests for notes/methodology-1.1.md, the announcement of methodology 1.1, and its site note.

Run from the repository root:  python3 tests/test_methodology_note.py

The announcement's backtest table gives, for each window, the published reference and
1017's own figure beside the family figure. Those two published columns are checked
against the assessment files, and every statistic the announcement quotes is worked out
again from the table. The family column comes from the backtest, which needs the private
probe records; from 24 November it must equal 1017's own figure, as the text says.
"""
import datetime as dt
import json
import os
import re
import statistics
import unittest
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTE = os.path.join(ROOT, "notes", "methodology-1.1.md")
RETIRED_FROM = dt.date(2026, 11, 24)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def cell(text):
    """'$0.8525 (8)' or 'none (0)' -> (Decimal or None, int)."""
    m = re.fullmatch(r"(?:\$(\d+\.\d{4})|none) \((\d+)\)", text.strip())
    if not m:
        raise ValueError("not a figure: " + text)
    return (Decimal(m.group(1)) if m.group(1) else None), int(m.group(2))


def table():
    rows = []
    for line in read("notes", "methodology-1.1.md").splitlines():
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) != 6 or not re.fullmatch(r"\d{1,2} [A-Z][a-z]{2}", parts[0]):
            continue
        day = dt.datetime.strptime(parts[0] + " 2026", "%d %b %Y").date()
        rows.append({"day": day, "status": parts[1], "ref": cell(parts[2]), "new": cell(parts[3]),
                     "family": cell(parts[4]), "on_new": int(parts[5])})
    return rows


def pct(x):
    return str(Decimal(x).quantize(Decimal("0.1"), ROUND_HALF_UP))


class AnnouncementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read("notes", "methodology-1.1.md")
        cls.rows = table()
        cls.published = [r for r in cls.rows if r["status"] == "published"]

    def test_the_table_covers_every_window_from_27_october_to_10_december(self):
        days = [r["day"] for r in self.rows]
        self.assertEqual((days[0], days[-1], len(days)), (dt.date(2026, 10, 27), dt.date(2026, 12, 10), 33))

    def test_the_published_columns_match_the_assessment_files(self):
        for r in self.rows:
            for slug, key in (("deepseek-v4.1-flash", "ref"), ("deepseek-v4.1-flash-1017", "new")):
                a = json.loads(read("data", "assessments", r["day"].isoformat(), slug + ".json"))
                price = Decimal(a["price"]["output"]) if a.get("price") else None
                self.assertEqual(r[key], (price, a["contributors"]), (r["day"], slug))
            status = json.loads(read("data", "assessments", r["day"].isoformat(), "deepseek-v4.1-flash.json"))["status"]
            self.assertEqual(r["status"], status.replace("_", " "), r["day"])

    def test_from_24_november_the_family_is_1017s_own_figure(self):
        for r in self.rows:
            if r["day"] >= RETIRED_FROM and r["status"] == "published":
                self.assertEqual(r["family"], r["new"], r["day"])
                self.assertEqual(r["on_new"], r["family"][1], r["day"])

    def test_every_statistic_quoted_is_worked_out_from_the_table(self):
        pub = self.published
        self.assertIn("Over the %d days with a published reference, from 3 November" % len(pub), self.text)

        def gap(r):
            return (r["family"][0] / r["ref"][0] - 1) * 100
        before = [gap(r) for r in pub if r["day"] < RETIRED_FROM]
        after = [gap(r) for r in pub if r["day"] >= RETIRED_FROM]
        self.assertIn("ran %s per cent above the published reference on average, from %s per cent below to %s per cent above"
                      % (pct(statistics.mean(before)), pct(-min(before)), pct(max(before))), self.text)
        self.assertIn("from %s per cent below to %s per cent above, and %s per cent below on average"
                      % (pct(-min(after)), pct(max(after)), pct(-statistics.mean(after))), self.text)

        def moves(key):
            return [(b[key][0] / a[key][0] - 1) * 100 for a, b in zip(pub, pub[1:])]
        fam, ref = moves("family"), moves("ref")
        self.assertIn("a standard deviation of %s per cent, against the reference's %s per cent"
                      % (pct(statistics.pstdev(fam)), pct(statistics.pstdev(ref))), self.text)
        self.assertIn("a largest move of %s per cent, against %s per cent"
                      % (pct(max(abs(x) for x in fam)), pct(max(abs(x) for x in ref))), self.text)

        at_least = sum(1 for r in pub if r["family"][1] >= r["ref"][1])
        more = sum(1 for r in pub if r["family"][1] > r["ref"][1])
        fam_n, ref_n = [r["family"][1] for r in pub], [r["ref"][1] for r in pub]
        self.assertIn("or more, on %d of the %d days, and more on %d: from %d to %d, against %d to %d"
                      % (at_least, len(pub), more, min(fam_n), max(fam_n), min(ref_n), max(ref_n)), self.text)

    def test_house_style(self):
        self.assertNotRegex(self.text, "[–—]")


class NoticeTests(unittest.TestCase):
    def test_version_1_0_stays_in_force_until_11_january(self):
        # Section 12: the change is announced, not applied; METHODOLOGY.md changes on 11 January.
        self.assertRegex(read("METHODOLOGY.md"), r"(?m)^Version 1\.0, 30 October 2026\.")

    def test_the_site_note_points_to_the_announcement_and_gives_30_days(self):
        notes = json.loads(read("site_notes.json"))["notes"]
        note = [n for n in notes if n["title"] == "A change to the rules, announced today"]
        self.assertEqual(len(note), 1)
        n = note[0]
        self.assertIn("notes/methodology-1.1.md", n["text"])
        self.assertIn("Monday 11 January 2027", n["text"])
        self.assertGreaterEqual((dt.date(2027, 1, 11) - dt.date.fromisoformat(n["date"])).days, 30)
        self.assertTrue(os.path.exists(NOTE))

    def test_the_selection_record_holds_the_rule(self):
        self.assertIn("### 1.23 Families of checkpoints, 11 December 2026", read("notes", "selection.md"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
