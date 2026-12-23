"""
Checks on the census page, which the publisher does not build: it carries the
site's header, with the same menu as every other page, and the same footer
links, and it no longer says the price is not yet assessed.
Run with: python3 -m unittest discover tests
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "site"))
import publish  # noqa: E402


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class CensusPageTests(unittest.TestCase):
    def test_the_census_page_has_the_sites_menu_and_footer(self):
        html = read("docs/census/index.html")
        self.assertIn(publish.nav_html("../", "Census"), html)
        self.assertIn(publish.foot_links_html("../"), html)
        self.assertIn('class="home" href="../"', html)
        self.assertIn(publish.head_links("../").splitlines()[0], html)

    def test_the_census_page_says_what_it_is(self):
        html = read("docs/census/index.html")
        self.assertNotIn("No price is being assessed", html)
        self.assertNotIn("Census phase", html)
        self.assertIn("<h1>Census of models and providers</h1>", html)

    def test_the_fonts_the_census_page_loads_exist(self):
        for font in re.findall(r'url\("\.\./assets/fonts/([^"]+)"\)', read("docs/census/index.html")):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts", "site", "assets", "fonts", font)), font)


class SiteNotesTests(unittest.TestCase):
    """site_notes.json is read by the Publish workflow each day, so a note added by
    pull request must be complete, dated, and in the site's house style."""

    def test_every_note_is_complete_and_shows_on_its_day(self):
        import datetime as dt
        import json
        notes = json.loads(read("site_notes.json"))["notes"]
        for n in notes:
            self.assertEqual(set(n), {"date", "grade", "title", "text"}, n)
            day = dt.date.fromisoformat(n["date"])
            self.assertIn(n["grade"], ("standard",))
            self.assertFalse(n["title"].endswith("."), "the page adds the full stop after the title")
            self.assertTrue(n["text"].endswith("."))
            self.assertNotRegex(n["title"] + n["text"], "[\u2013\u2014]")
            grade = {"key": n["grade"]}
            self.assertIn(n["title"], publish.notes_html(notes, grade, n["date"], "day"))
            later = (day + dt.timedelta(days=30)).isoformat()
            self.assertIn(n["title"], publish.notes_html(notes, grade, later, "latest"))
            for other in ((day - dt.timedelta(days=1)).isoformat(), (day + dt.timedelta(days=31)).isoformat()):
                self.assertNotIn(n["title"], publish.notes_html(notes, grade, other, "latest"))

    def test_every_note_is_dated_on_an_assessment_day(self):
        """A note shows on a permanent page only if its date has one: never a weekend,
        25 December or 1 January. A note about a past day is dated the next assessment
        day, since a day's page, once written, is never changed (the 16 November gap)."""
        import datetime as dt
        import json
        for n in json.loads(read("site_notes.json"))["notes"]:
            day = dt.date.fromisoformat(n["date"])
            self.assertLess(day.weekday(), 5, n["date"])
            self.assertNotIn((day.month, day.day), ((12, 25), (1, 1)), n["date"])


class NotesLayoutTests(unittest.TestCase):
    """Notes sit below the price, each collapsed to its title and date, with one line above the price
    saying they are there; a note dated the page's own day is open. Notices that change how the day's
    figure is read stay above the price. Every note is on the notes page, in full."""

    @classmethod
    def setUpClass(cls):
        import json
        import shutil
        import tempfile
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "site")
        shutil.copytree(os.path.join(ROOT, "docs"), cls.out)
        assess = os.path.join(ROOT, "data", "assessments")
        days = sorted(d for d in os.listdir(assess) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d))
        cls.last = days[-1]
        cls.notes = [{"date": days[-3], "grade": "standard", "title": "An older note", "text": "Older."},
                     {"date": cls.last, "grade": "standard", "title": "A note of the day", "text": "Today."},
                     {"date": "2099-01-05", "grade": "standard", "title": "A note not yet due", "text": "Later."}]
        publish.build(assess, cls.out, notes=cls.notes)
        cls.home = open(os.path.join(cls.out, "index.html"), encoding="utf-8").read()
        cls.notes_page = open(os.path.join(cls.out, "notes", "index.html"), encoding="utf-8").read()

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.tmp)

    def test_the_price_comes_before_the_notes(self):
        above, below = self.home.split('class="fix-date"', 1)
        self.assertNotIn("<details", above)
        self.assertIn('<p class="notes-line">New note today: <a href="#notes">A note of the day</a>, below the price, '
                      'with one earlier note.</p>', above)
        self.assertLess(below.index('<details class="note"'), below.index('class="about"'))
        self.assertLess(below.index("A note of the day"), below.index("An older note"))   # newest first

    def test_only_the_note_of_the_day_is_open(self):
        opened = re.findall(r'<details class="note" id="([^"]+)" open>', self.home)
        self.assertEqual(opened, [publish.note_anchor(self.notes[1])])
        self.assertIn('<details class="note" id="%s">' % publish.note_anchor(self.notes[0]), self.home)
        self.assertNotIn("A note not yet due", self.home)

    def test_status_notices_stay_above_the_price(self):
        above = self.home.split('class="fix-date"', 1)[0]
        if publish.parallel(publish.load(os.path.join(ROOT, "data", "assessments"))["standard"][-1]):
            self.assertIn('<p class="notice" role="note">The reference is changing.', above)
        self.assertEqual(publish.notes_line([], {"key": "standard"}, "2026-12-01", "grade"), "")
        self.assertEqual(publish.notes_html([], {"key": "standard"}, "2026-12-01", "grade"), "")

    def test_the_line_above_the_price_when_no_note_is_new(self):
        g = {"key": "standard"}
        one = [{"date": "2026-12-16", "grade": "standard", "title": "T", "text": "X."}]
        self.assertEqual(publish.notes_line(one, g, "2026-12-22", "grade"),
                         '<p class="notes-line">Note: <a href="#notes">T</a>, 16 December, below the price.</p>')
        two = one + [{"date": "2026-12-11", "grade": "standard", "title": "U", "text": "Y."}]
        self.assertEqual(publish.notes_line(two, g, "2026-12-22", "grade"),
                         '<p class="notes-line">Notes: <a href="#notes">T</a>, 16 December, and 1 more, below the price.</p>')

    def test_the_notes_page_has_every_note_due_in_full(self):
        for n in self.notes[:2]:
            a = publish.note_anchor(n)
            self.assertIn('<section class="note-entry" id="%s"' % a, self.notes_page)
            self.assertIn(n["text"], self.notes_page)
            self.assertIn('href="../notes/#%s"' % a, self.home.replace('href="notes/#', 'href="../notes/#'))
        self.assertIn('href="../standard/%s/">The figures that day</a>' % self.last, self.notes_page)
        self.assertNotIn("A note not yet due", self.notes_page)
        self.assertIn("https://hunterson.org/notes/", open(os.path.join(self.out, "sitemap.xml")).read())
        self.assertIn('<a href="../notes/">Notes</a>', publish.foot_links_html("../"))
        self.assertNotRegex(self.notes_page, "[\u2013\u2014]")

    def test_pages_already_written_keep_their_notes_where_they_were(self):
        for day in sorted(os.listdir(os.path.join(ROOT, "docs", "standard"))):
            old = os.path.join(ROOT, "docs", "standard", day, "index.html")
            if os.path.isfile(old) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
                with open(old, encoding="utf-8") as a, open(os.path.join(self.out, "standard", day, "index.html"),
                                                            encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), day)


class CitePageTests(unittest.TestCase):
    """The citation kit (twelve-month strategy, phase 1): one page with everything a writer needs to cite a
    figure, built each day from the latest assessment, and linked from the menu and from each day's line."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "site")
        shutil.copytree(os.path.join(ROOT, "docs"), cls.out)
        publish.build(os.path.join(ROOT, "data", "assessments"), cls.out,
                      notes=__import__("json").loads(read("site_notes.json"))["notes"])
        cls.html = open(os.path.join(cls.out, "cite", "index.html"), encoding="utf-8").read()
        rows = list(__import__("csv").DictReader(open(os.path.join(cls.out, "data", "assessments.csv"), encoding="utf-8")))
        cls.last = [r for r in rows if r["grade"] == "standard" and r["status"] == "published"][-1]

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.tmp)

    def test_the_line_to_paste_is_the_latest_days_line(self):
        day = open(os.path.join(self.out, "standard", self.last["date"], "index.html"), encoding="utf-8").read()
        line = re.search(r'<p id="cite-text">(.*?)</p>', self.html).group(1)
        self.assertIn(self.last["output"], line)
        self.assertIn("https://hunterson.org/standard/%s/" % self.last["date"], line)
        if 'id="cite-text"' in day and "How to cite" in day:      # a page built since the kit
            self.assertEqual(line, re.search(r'<p id="cite-text">(.*?)</p>', day).group(1))

    def test_it_gives_the_addresses_the_licence_a_reference_and_a_contact(self):
        for text in ("https://hunterson.org/standard/YYYY-MM-DD/", "/og/standard/YYYY-MM-DD.png",
                     "../data/assessments.csv", "../data/latest.json", "../feed.xml", "@misc{hunterson-standard-",
                     "Source: Hunterson Standard Inference, Europe, hunterson.org", "../licence/",
                     "mailto:malcolm@hunterson.org?subject=Subscribe", "first Tuesday of each month"):
            self.assertIn(text.replace("&", "&amp;") if "&" in text else text, self.html, text)
        self.assertNotRegex(self.html, "[\u2013\u2014]")

    def test_it_is_in_the_menu_the_sitemap_and_beside_each_new_days_line(self):
        self.assertIn(publish.nav_html("../", "Cite"), self.html)
        self.assertIn("https://hunterson.org/cite/", open(os.path.join(self.out, "sitemap.xml")).read())
        fresh = os.path.join(self.tmp, "fresh")              # pages already written keep their old design
        publish.build(os.path.join(ROOT, "data", "assessments"), fresh, preview=True)
        day = open(os.path.join(fresh, "standard", self.last["date"], "index.html"), encoding="utf-8").read()
        self.assertIn('href="../../cite/">How to cite</a>', day)

    @unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "register")), "the send log is kept in the private repository")
    def test_the_send_log_has_the_documented_columns_and_is_never_mirrored(self):
        header = read("register/sends.csv").splitlines()[0].split(",")
        guide = read("register/README.md")
        for col in header:
            self.assertIn("| `%s` |" % col, guide)
        mirror = read("scripts/mirror.sh")
        self.assertNotIn("register", re.search(r"DIRS=\(([^)]*)\)", mirror).group(1))
        self.assertIn('"${DST:?}/register"', mirror)


if __name__ == "__main__":
    unittest.main()
