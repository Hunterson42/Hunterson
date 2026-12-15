"""
Tests for families of checkpoints (methodology 1.1, rule 1.23): scripts/family.py and
its use by the assessor, the pages, the tracker and the tripwires.
Run from the repository root:  python3 tests/test_family.py

The regression test is the backtest in the announcement, notes/methodology-1.1.md:
the code must give every family figure in its table, and the number bought on 1017,
from the private probe records. Tests that need those records are skipped where
they are not kept.
"""
import copy
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "site"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import affiliations  # noqa: E402
import assess as A  # noqa: E402
import family as F  # noqa: E402
import publish  # noqa: E402
import tripwires  # noqa: E402
from test_methodology_note import table  # noqa: E402

V41, N1017, N1214 = ("deepseek/deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-1017",
                     "deepseek/deepseek-v4.1-flash-1214")
FAMILY_ID = "deepseek/deepseek-v4.1-flash-family"
HAVE_PROBES = os.path.isdir(os.path.join(ROOT, "data", "probes", "2026-11-23"))
HAVE_CENSUS = os.path.isdir(os.path.join(ROOT, "data", "census", "2026-11-24"))


def load(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return json.load(f)


CANDIDATES = load("candidates.json")
PANEL = load("panel.json")
INFO = A.checkpoints_info(CANDIDATES)
FAMILY = F.load(CANDIDATES)[0]


class ConfigTests(unittest.TestCase):
    def test_the_declared_family(self):
        self.assertEqual(FAMILY["id"], FAMILY_ID)
        self.assertEqual(F.member_ids(FAMILY), [V41, N1017, N1214], "oldest first")
        self.assertEqual(FAMILY["start"], dt.date(2027, 1, 11), "in force on 11 January 2027 (D59)")
        self.assertEqual(FAMILY["grade"], "Standard")
        self.assertEqual(FAMILY["lab"], "DeepSeek")
        self.assertEqual([m["commit"][:7] for m in FAMILY["members"]], ["5254448", "1bae0e1", "1589eba"],
                         "the pinned commits of the selection record, sections 3.4, 3.5 and 3.13")
        self.assertFalse(F.in_force(FAMILY, dt.date(2027, 1, 8)))
        self.assertTrue(F.in_force(FAMILY, dt.date(2027, 1, 11)))

    def test_a_member_must_be_a_listed_checkpoint(self):
        c = copy.deepcopy(CANDIDATES)
        c["families"][0]["members"].append({"checkpoint": "deepseek/not-listed", "joined": "2026-12-20"})
        with self.assertRaises(ValueError):
            F.load(c)

    def test_members_must_be_oldest_first(self):
        c = copy.deepcopy(CANDIDATES)
        c["families"][0]["members"].reverse()
        with self.assertRaises(ValueError):
            F.load(c)

    def test_members_must_share_a_grade(self):
        c = copy.deepcopy(CANDIDATES)
        c["families"][0]["members"].append({"checkpoint": "z-ai/glm-5.2", "joined": "2026-12-20"})
        with self.assertRaises(ValueError):
            F.load(c)


@unittest.skipUnless(HAVE_CENSUS, "needs the private census")
class RetirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.census = F.Census(ROOT)

    def test_v41_flash_stops_counting_on_24_november(self):
        # 1017 led it from 5 November, so its twentieth census day was 24 November (rule 1.21), as the
        # announcement and rule 1.23 say; the code finds it from the census alone.
        gone = F.retirements(FAMILY, self.census)
        self.assertEqual(gone[V41][0], "2026-11-24")
        self.assertIn("20 census days", gone[V41][1])
        self.assertNotIn(N1017, gone)

    def test_who_counts_when(self):
        names = lambda d: [m["checkpoint"] for m in F.counting(FAMILY, self.census, d)]  # noqa: E731
        self.assertEqual(names(dt.date(2026, 10, 16)), [V41])
        self.assertEqual(names(dt.date(2026, 11, 23)), [V41, N1017])
        self.assertEqual(names(dt.date(2026, 11, 24)), [N1017])
        self.assertEqual(names(dt.date(2026, 12, 15)), [N1017, N1214])

    def test_the_labs_prices_never_parted(self):
        # DeepSeek's own listings gave both members the same schedule whenever it listed both.
        for d in self.census.days():
            a = self.census.lab_price(d, V41, "DeepSeek")
            b = self.census.lab_price(d, N1017, "DeepSeek")
            if a and b:
                self.assertEqual(a, b, d)

    def test_a_price_difference_retires_at_once(self):
        fam = copy.deepcopy(FAMILY)
        census = F.Census(ROOT)
        real = census.lab_price

        def fake(day, cp, lab):
            # DeepSeek never listed both members on one census day; pretend it did on 2 November,
            # with a dearer price for 1017.
            if day == "2026-11-02" and cp in (V41, N1017):
                return (0.3, 1.2 if cp == V41 else 2.4, ())
            return real(day, cp, lab)
        census.lab_price = fake
        gone = F.retirements(fam, census)
        self.assertEqual(gone[V41], ("2026-11-02", "DeepSeek's own prices for DeepSeek V4.1-Flash-1017 "
                                                   "and DeepSeek V4.1-Flash differ"))


@unittest.skipUnless(HAVE_PROBES and HAVE_CENSUS, "needs the private probe records")
class BacktestTests(unittest.TestCase):
    """The announcement's table, worked out by the code that will apply the rule."""

    def test_every_family_figure_in_the_announcement(self):
        groups = affiliations.load(os.path.join(ROOT, "affiliations.json"))
        census = F.Census(ROOT, groups)
        s = A.settings(PANEL)
        first = dt.date.fromisoformat(s["first_window"])
        rows = table()
        self.assertGreaterEqual(len(rows), 30)
        for r in rows:
            win = A.window_for(ROOT, r["day"])
            if win.problem:
                got = (None, 0, 0)
            else:
                ctx = A.context(ROOT, PANEL, r["day"], win, first)
                res = A.assess_family(FAMILY, census, win, r["day"], ctx, groups, INFO, PANEL)
                on = sum(1 for p in res["providers"]
                         if p["result"] == "contributor" and p.get("member_checkpoint") == N1017)
                got = (Decimal(res["price"]["output"]) if res["price"] else None, res["contributors"], on)
            self.assertEqual(got, (r["family"][0], r["family"][1], r["on_new"]), r["day"])

    def test_each_provider_is_bought_on_the_newest_member_only(self):
        day = dt.date(2026, 11, 23)                 # both members counting
        win = A.window_for(ROOT, day)
        s = A.settings(PANEL)
        ctx = A.context(ROOT, PANEL, day, win, dt.date.fromisoformat(s["first_window"]))
        census = F.Census(ROOT)
        res = A.assess_family(FAMILY, census, win, day, ctx, affiliations.load(os.path.join(ROOT, "affiliations.json")),
                              INFO, PANEL)
        names = [p["provider"] for p in res["providers"]]
        self.assertEqual(len(names), len(set(names)), "a provider counts once, whichever members it sells")
        tags_1017, _, _ = A.listing_of(N1017, INFO[N1017], win, ctx)
        for p in res["providers"]:
            if p["provider"] in tags_1017:
                self.assertEqual(p["member_checkpoint"], N1017, p["provider"])
        self.assertEqual(sum(m["bought"] for m in res["family"]["members"]), res["panel"])


class EffectiveTests(unittest.TestCase):
    def test_nothing_changes_before_11_january(self):
        changes = A.declared_changes(CANDIDATES, INFO)
        eff, _ = A.effective_info(INFO, changes, A.settings(PANEL), ROOT, dt.date(2026, 12, 15), [FAMILY])
        self.assertNotIn(FAMILY_ID, eff)
        self.assertTrue(eff[V41]["reference"])

    def test_the_family_is_the_reference_from_11_january(self):
        changes = A.declared_changes(CANDIDATES, INFO)
        eff, _ = A.effective_info(INFO, changes, A.settings(PANEL), ROOT, dt.date(2027, 1, 11), [FAMILY])
        self.assertTrue(eff[FAMILY_ID]["reference"] and eff[FAMILY_ID]["publishes"])
        for cp in (V41, N1017, N1214):
            self.assertFalse(eff[cp]["reference"] or eff[cp]["publishes"], cp)
        self.assertFalse(eff["deepseek/deepseek-v4-flash-0731"]["publishes"])


@unittest.skipUnless(HAVE_PROBES and HAVE_CENSUS, "needs the private probe records")
class InForceTests(unittest.TestCase):
    """The rule brought forward to 14 December on a copy, so that the whole path, from the assessor's
    files to the pages, can be seen on real windows."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(cls.tmp, "data"))
        for d in ("probes", "census"):
            os.symlink(os.path.join(ROOT, "data", d), os.path.join(cls.tmp, "data", d))
        shutil.copytree(os.path.join(ROOT, "data", "assessments"), os.path.join(cls.tmp, "data", "assessments"))
        for d in ("2026-12-14", "2026-12-15"):
            shutil.rmtree(os.path.join(cls.tmp, "data", "assessments", d), ignore_errors=True)
        for f in ("panel.json", "affiliations.json"):
            shutil.copy(os.path.join(ROOT, f), cls.tmp)
        c = copy.deepcopy(CANDIDATES)
        c["families"][0]["from"] = "2026-12-14"
        with open(os.path.join(cls.tmp, "candidates.json"), "w") as f:
            json.dump(c, f)
        A._WINDOW_CACHE.clear()
        cls.written = A.assess_all(root=cls.tmp, today=dt.date(2026, 12, 15),
                                   now=dt.datetime(2026, 12, 15, 14, 36, tzinfo=dt.timezone.utc), verbose=False)

    @classmethod
    def tearDownClass(cls):
        A._WINDOW_CACHE.clear()
        shutil.rmtree(cls.tmp)

    def rec(self, day, slug):
        with open(os.path.join(self.tmp, "data", "assessments", day, slug + ".json")) as f:
            return json.load(f)

    def test_the_family_file_is_the_reference(self):
        fam = self.rec("2026-12-15", "deepseek-v4.1-flash-family")
        self.assertTrue(fam["reference"])
        self.assertEqual(fam["status"], "published")
        self.assertEqual(fam["checkpoint"], FAMILY_ID)
        self.assertEqual(fam["name"], "DeepSeek V4.1-Flash, newest checkpoint each provider sells")
        self.assertEqual([m["checkpoint"] for m in fam["family"]["members"]], [N1017, N1214])
        self.assertEqual(fam["family"]["retired"][0]["checkpoint"], V41)
        self.assertTrue(all(p.get("member") for p in fam["providers"]))
        self.assertEqual(sum(m["contributors"] for m in fam["family"]["members"]), fam["contributors"])
        for slug in ("deepseek-v4.1-flash", "deepseek-v4.1-flash-1017", "deepseek-v4-flash-0731"):
            r = self.rec("2026-12-15", slug)
            self.assertFalse(r["reference"], slug)
            self.assertEqual(r["status"], "shadow", slug)

    def test_with_no_provider_on_1214_the_family_is_1017(self):
        # 1214 was not yet probed on 14 and 15 December, so every provider was bought on 1017.
        for day in ("2026-12-14", "2026-12-15"):
            fam, own = self.rec(day, "deepseek-v4.1-flash-family"), self.rec(day, "deepseek-v4.1-flash-1017")
            self.assertEqual(fam["price"], own["price"], day)
            self.assertEqual(fam["contributors"], own["contributors"], day)

    def test_the_pages_name_the_family_and_its_members(self):
        days = publish.load(os.path.join(self.tmp, "data", "assessments"))["standard"]
        day = next(d for d in days if d["date"] == "2026-12-15")
        self.assertEqual(day["checkpoint"], FAMILY_ID)
        self.assertEqual(day["challenger"]["checkpoint"], "deepseek/deepseek-v4-flash-0731",
                         "a family's members are never its challengers")
        intro, rows = publish.panel_html(day)
        self.assertIn("bought on the newest member of the family", intro)
        self.assertIn('<span class="why">on DeepSeek V4.1-Flash-1017</span>', rows)
        self.assertIn("contributors bought 15 on DeepSeek V4.1-Flash-1017, none on DeepSeek V4.1-Flash-1214",
                      publish.record_html(day))
        self.assertEqual(publish.card_name(day), "DeepSeek V4.1-Flash family")
        before = next(d for d in days if d["date"] == "2026-12-14")
        lfl = publish.like_for_like(day, before)
        self.assertEqual((lfl["providers"], lfl["output"]["prices"]), (14, "0.00"))

    def test_like_for_like_runs_from_a_member_to_its_family(self):
        days = publish.load(os.path.join(self.tmp, "data", "assessments"))["standard"]
        day = next(d for d in days if d["date"] == "2026-12-14")
        member = self.rec("2026-12-11", "deepseek-v4.1-flash-1017")
        self.assertIsNotNone(publish.like_for_like(day, dict(member, date="2026-12-11")))


class TripwireTests(unittest.TestCase):
    def test_the_stale_reference_note_compares_the_family_with_a_model_outside_it(self):
        ref = {"checkpoint": FAMILY_ID, "reference": True, "grade": "Standard", "name": "family",
               "family": {"members": [{"checkpoint": N1017}, {"checkpoint": N1214}], "retired": []}}
        today = {FAMILY_ID: ref,
                 N1017: {"checkpoint": N1017, "grade": "Standard", "name": "1017", "panel": 19, "contributors": 15},
                 "x/other": {"checkpoint": "x/other", "grade": "Standard", "name": "Other", "panel": 8, "contributors": 7}}
        names = {N1017: "n1017", N1214: "n1214", "x/other": "other"}
        tokens = {"2027-01-10": {"n1017": 100.0, "n1214": 50.0, "other": 400.0}}
        tripped, text = tripwires.check_11([("2027-01-11", ref)], [("2027-01-11", today)], names, tokens,
                                           dt.date(2027, 1, 11))
        self.assertIn("Other's OpenRouter tokens were 2.67 times the reference's", text)


class TrackerTests(unittest.TestCase):
    """Rule 1.26 (D61): before the family rule takes effect, a run completed by a declared member
    starts no change of reference, unless that change was already declared; the tracker says so."""

    def track(self, family_from):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(root, "scripts"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        grade = [{"openrouter_id": f"lab/{x}", "native_precision": "fp8", "name": x.upper()} for x in "abcx"]
        grade[0]["reference"] = True
        cand = {"grades": {"Standard (30B active or fewer)": grade},
                "families": [{"id": "lab/a-family", "name": "A, newest checkpoint each provider sells",
                              "short_name": "A family", "lab": "Lab", "from": family_from,
                              "members": [{"checkpoint": "lab/a", "joined": "2026-09-01"},
                                          {"checkpoint": "lab/b", "joined": "2026-10-01"},
                                          {"checkpoint": "lab/c", "joined": "2026-10-20"}]}],
                "changes": [{"from": "lab/a", "to": "lab/b", "first_day": "2026-11-22", "run_completed": "2026-11-21"}]}
        with open(os.path.join(root, "candidates.json"), "w") as f:
            json.dump(cand, f)
        with open(os.path.join(root, "affiliations.json"), "w") as f:
            json.dump({"groups": []}, f)
        sellers = {"a": 1, "b": 2, "c": 3, "x": 3}
        for i in range(21):
            day = (dt.date(2026, 11, 1) + dt.timedelta(days=i)).isoformat()
            os.makedirs(os.path.join(root, "data", "census", day, "endpoints"))
            for x, n in sellers.items():
                with open(os.path.join(root, "data", "census", day, "endpoints", f"lab__{x}.json"), "w") as f:
                    json.dump({"data": {"endpoints": [{"provider_name": f"P{k}", "quantization": "fp8"}
                                                      for k in range(n)]}}, f)
        r = __import__("subprocess").run([sys.executable, "scripts/track.py"], cwd=root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(root, "data", "site", "track.json")) as f:
            site = json.load(f)
        return {c["id"]: (c["stickiness"] or {}).get("state") for g in site["grades"] for c in g["candidates"]}

    def test_a_members_run_before_the_rule_starts_no_change(self):
        state = self.track("2027-01-11")
        self.assertEqual(state["lab/c"], "leading 21 consecutive days; no change of reference: "
                                         "a member of the A family from 11 January 2027 (rule 1.26)")
        self.assertEqual(state["lab/b"], "ROLLOVER TRIGGERED, 21 consecutive days",
                         "a change already declared under rule 1.21 is not affected")
        self.assertEqual(state["lab/x"], "ROLLOVER TRIGGERED, 21 consecutive days",
                         "a model outside the family is a challenger as before")

    def test_once_the_rule_is_in_force_members_are_not_challengers(self):
        state = self.track("2026-11-15")
        self.assertEqual(state["lab/c"], "family member")
        self.assertEqual(state["lab/b"], "family member")
        self.assertNotIn("rule 1.26", state["lab/x"] or "")


if __name__ == "__main__":
    unittest.main()
