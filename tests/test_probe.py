"""
Tests for scripts/probe.py against the mock in tests/mock_openrouter.py.
Run from the repository root:  python3 tests/test_probe.py
Nothing here touches the real OpenRouter or spends money.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import mock_openrouter  # noqa: E402

_DAYS = sorted(glob.glob(os.path.join(ROOT, "data", "census", "*")))
if not _DAYS:
    print("These tests need the raw census, which is kept in the private repository. Skipped.")
    sys.exit(0)
# The latest census day on which the panel's test provider still lists the
# reference. Novita left the venue on 3 December 2026, and several tests here
# buy from it; pinning to a day it was listed keeps them testing the code, not
# the venue's latest listing.
_PANEL = json.load(open(os.path.join(ROOT, "panel.json")))
_LISTING = _PANEL["probe"][0].replace("/", "__") + ".json"


def _lists_test_provider(day):
    try:
        with open(os.path.join(day, "endpoints", _LISTING)) as f:
            body = json.load(f).get("data") or {}
    except (OSError, ValueError):
        return False
    return any(e.get("provider_name") == _PANEL.get("test_provider") for e in body.get("endpoints") or [])


CENSUS = next((d for d in reversed(_DAYS) if _lists_test_provider(d)), _DAYS[-1])


def load(path):
    with open(path) as f:
        return json.load(f)


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = mock_openrouter.start(CENSUS)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}/api/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        shutil.copy(os.path.join(ROOT, "candidates.json"), self.dir)
        # The control group's accounts are pointed at the mock too, so no test reaches a real provider.
        panel = load(os.path.join(ROOT, "panel.json"))
        for d in panel.get("direct", []):
            d["base_url"] = self.base
        with open(os.path.join(self.dir, "panel.json"), "w") as f:
            json.dump(panel, f)
        self.key_names = [d["key_env"] for d in panel.get("direct", [])]
        with open(os.path.join(self.dir, "prompt.txt"), "w") as f:
            f.write("INSTRUCTIONS\n\nACT I. SCENE II.\nThe island.\n")
        mock_openrouter.SEEN.clear()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_probe(self, *args, key="test-key", panel_changes=None):
        if panel_changes:
            p = os.path.join(self.dir, "panel.json")
            with open(p) as f:
                panel = json.load(f)
            panel.update(panel_changes)
            with open(p, "w") as f:
                json.dump(panel, f)
        env = dict(os.environ, OPENROUTER_BASE=self.base, OPENROUTER_API_KEY=key, PROBE_ANY_DAY="1")
        env.update({name: key for name in self.key_names})
        return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "probe.py"), *args],
                              cwd=self.dir, env=env, capture_output=True, text=True, timeout=120)

    def expected_targets(self):
        """Distinct providers at fp8 in the saved census, per probed checkpoint, plus
        each control-group account that sells that checkpoint."""
        n = 0
        panel = load(os.path.join(ROOT, "panel.json"))
        for cp in panel["probe"]:
            n += sum(1 for d in panel.get("direct", []) if cp in d.get("models", {}))
            path = os.path.join(CENSUS, "endpoints", cp.replace("/", "__") + ".json")
            if not os.path.exists(path):
                continue          # not in this census day; the probe records it and moves on
            with open(path) as f:
                eps = json.load(f)["data"]["endpoints"]
            n += len({e["provider_name"] for e in eps if e.get("quantization") == "fp8"})
        return n

    def test_rehearsal_writes_everything(self):
        r = self.run_probe("--rehearsal")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = glob.glob(os.path.join(self.dir, "data", "rehearsals", "*"))
        self.assertEqual(len(out), 1)
        manifest = load((os.path.join(out[0], "manifest.json")))
        n = self.expected_targets()
        self.assertEqual(len(manifest["targets"]), n)
        self.assertEqual(manifest["requests_made"], 3 * n)
        self.assertEqual(len(os.listdir(os.path.join(out[0], "listing"))), len(load(os.path.join(ROOT, "panel.json"))["probe"]))
        recs = [load((p)) for p in glob.glob(os.path.join(out[0], "requests", "*.json"))]
        self.assertEqual(len(recs), 3 * n)
        good = [x for x in recs if not x["error"]]
        for x in good:
            self.assertEqual(x["finish_reason"], "length")
            self.assertEqual(x["usage"]["cost"], 0.00123)
            self.assertTrue("".join(c.get("text", "") for c in x["chunks"]).startswith("ISLAND DUKE Prospero"))
            self.assertIsNotNone(x["first_token_s"])
        self.assertEqual(manifest["requests_with_error"], len(recs) - len(good))

    def test_requests_are_pinned_and_reasoning_off(self):
        self.run_probe("--rehearsal")
        self.assertTrue(mock_openrouter.SEEN)
        nonces = set()
        accounts = load(os.path.join(ROOT, "panel.json")).get("direct", [])
        for body in mock_openrouter.SEEN:
            self.assertEqual(body["max_tokens"], 500)
            if "provider" not in body:
                # Bought direct: the provider's own model name and its own switch for thinking.
                sellers = [d for d in accounts if body["model"] in d["models"].values()]
                self.assertTrue(sellers, body["model"])
                self.assertTrue(any(all(body.get(k) == v for k, v in d["extra"].items()) for d in sellers),
                                "a direct request must carry its account's switch for thinking")
                self.assertEqual(body["stream_options"], {"include_usage": True})
                nonces.add(body["messages"][0]["content"].splitlines()[0])
                continue
            self.assertEqual(len(body["provider"]["only"]), 1)
            self.assertFalse(body["provider"]["allow_fallbacks"])
            self.assertEqual(body["reasoning"], {"enabled": False})
            self.assertNotIn("thinking", body, "the daily request carries only the venue's switch")
            first_line = body["messages"][0]["content"].splitlines()[0]
            self.assertTrue(first_line.startswith("PROBE "))
            nonces.add(first_line)
        self.assertEqual(len(nonces), len(mock_openrouter.SEEN), "every request needs its own first line")

    def test_one_endpoint_per_provider_lowest_price(self):
        self.run_probe("--rehearsal")
        tags = {b["provider"]["only"][0] for b in mock_openrouter.SEEN if "provider" in b}
        first = load(os.path.join(ROOT, "panel.json"))["probe"][0]
        with open(os.path.join(CENSUS, "endpoints", first.replace("/", "__") + ".json")) as f:
            eps = json.load(f)["data"]["endpoints"]
        for ep in eps:
            if ep.get("quantization") != "fp8":
                self.assertNotIn(ep["tag"], tags, "a non-native endpoint was probed")

    def test_failures_are_recorded_not_fatal(self):
        self.run_probe("--rehearsal")
        out = glob.glob(os.path.join(self.dir, "data", "rehearsals", "*", "requests", "*.json"))
        recs = [load((p)) for p in out]
        refused = [x for x in recs if x["target"].get("tag") == mock_openrouter.REFUSE_TAG]
        broken = [x for x in recs if x["target"].get("tag") == mock_openrouter.BREAK_TAG]
        if refused:
            self.assertTrue(all(x["http_status"] == 404 and x["error_body"] for x in refused))
        if broken:
            self.assertTrue(all(x["error"] == "error in stream" for x in broken))
        self.assertTrue(refused or broken, "census day has neither test tag at fp8")

    def test_unlisted_checkpoint_is_recorded_not_fatal(self):
        cands = os.path.join(self.dir, "candidates.json")
        c = load(cands)
        std = next(k for k in c["grades"] if k.startswith("Standard"))
        c["grades"][std].append({"openrouter_id": "test/not-listed", "native_precision": "fp8"})
        with open(cands, "w") as f:
            json.dump(c, f)
        probe = load(os.path.join(ROOT, "panel.json"))["probe"] + ["test/not-listed"]
        r = self.run_probe("--rehearsal", panel_changes={"probe": probe})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = glob.glob(os.path.join(self.dir, "data", "rehearsals", "*"))[0]
        listing = load(os.path.join(out, "listing", "test_not-listed.json"))
        self.assertIsNone(listing["response"])
        self.assertEqual(listing["error"], "HTTP 404")
        manifest = load(os.path.join(out, "manifest.json"))
        self.assertFalse([t for t in manifest["targets"] if t.startswith("test_not-listed")])
        self.assertTrue(manifest["targets"])      # the other checkpoints were still probed

    def test_daily_run_never_overwrites(self):
        changes = {"round_spacing_minutes": 0}
        first = self.run_probe(panel_changes=changes)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_probe()
        self.assertIn("not overwriting", second.stdout)

    def test_missing_key_is_recorded(self):
        r = self.run_probe("--rehearsal", key="")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = glob.glob(os.path.join(self.dir, "data", "rehearsals", "*", "requests", "*.json"))
        errors = {load(p)["target"]["route"]: load(p)["error"] for p in out}
        self.assertEqual(errors["openrouter"], "missing key OPENROUTER_API_KEY")
        self.assertTrue(all(load(p)["error"].startswith("missing key ") for p in out))

    def test_test_mode_prints_and_writes_nothing(self):
        r = self.run_probe("--test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("input tokens:", r.stdout)
        self.assertIn("receipt / listed:", r.stdout)
        listed = [cp for cp in load(os.path.join(ROOT, "panel.json"))["probe"]
                  if os.path.exists(os.path.join(CENSUS, "endpoints", cp.replace("/", "__") + ".json"))]
        self.assertEqual(r.stdout.count("via "), len(listed))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def test_test_direct_gives_one_line_per_account(self):
        panel = load(os.path.join(ROOT, "panel.json"))
        novita = next(d for d in panel["direct"] if d["provider"] == "Novita")
        mock_openrouter.THINK_MODEL = novita["models"][panel["probe"][0]]     # a name only Novita uses
        try:
            r = self.run_probe("--test-direct")
        finally:
            mock_openrouter.THINK_MODEL = None
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [ln for ln in r.stdout.splitlines() if " OK " in ln or " ERROR " in ln]
        expected = sum(len([cp for cp in d["models"] if cp in panel["probe"]]) for d in panel["direct"])
        self.assertEqual(len(lines), expected)
        self.assertTrue(all(" OK in " in ln for ln in lines), r.stdout)
        thinking = [ln for ln in lines if "thinking YES" in ln]
        self.assertEqual(len(thinking), 1, "thinking sent as reasoning_content must be caught")
        self.assertTrue(thinking[0].startswith("Novita"))
        self.assertFalse([b for b in mock_openrouter.SEEN if "provider" in b], "only the control group is tested")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def test_try_switches_finds_the_one_that_works(self):
        panel = load(os.path.join(ROOT, "panel.json"))
        novita = next(d for d in panel["direct"] if d["provider"] == "Novita")
        mock_openrouter.THINK_MODEL = novita["models"][panel["probe"][0]]
        mock_openrouter.THINK_UNLESS = {"thinking": {"type": "disabled"}}
        try:
            r = self.run_probe("--try-switches", "Novita")
        finally:
            mock_openrouter.THINK_MODEL = mock_openrouter.THINK_UNLESS = None
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [ln for ln in r.stdout.splitlines() if ln.startswith("Novita")]
        sold = [cp for cp in panel["probe"] if cp in novita["models"]]
        self.assertEqual(len(lines), 8 * len(sold))
        first = [ln for ln in lines if novita["models"][panel["probe"][0]] in ln]
        off = [ln for ln in first if "thinking no" in ln]
        self.assertEqual(len(off), 1, r.stdout)
        self.assertIn('{"thinking":{"type":"disabled"}}', off[0])
        self.assertTrue(all(b["max_tokens"] == 60 for b in mock_openrouter.SEEN))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def accepted_endpoints(self):
        """Every endpoint at fp8 in the saved census, across the probed checkpoints."""
        tags = []
        for cp in load(os.path.join(ROOT, "panel.json"))["probe"]:
            path = os.path.join(CENSUS, "endpoints", cp.replace("/", "__") + ".json")
            if os.path.exists(path):
                tags += [e["tag"] for e in load(path)["data"]["endpoints"]
                         if e.get("quantization") == "fp8" and e.get("tag")]
        return tags

    def test_try_venue_switch_tries_both_forms_on_every_endpoint(self):
        tags = self.accepted_endpoints()
        think = "novita/fp8" if "novita/fp8" in tags else tags[0]
        reject = next(t for t in tags if t not in (think, mock_openrouter.REFUSE_TAG, mock_openrouter.BREAK_TAG))
        mock_openrouter.THINK_TAG, mock_openrouter.REJECT_FIELD_TAG = think, reject
        mock_openrouter.THINK_UNLESS = {"thinking": {"type": "disabled"}}
        try:
            r = self.run_probe("--try-venue-switch")
        finally:
            mock_openrouter.THINK_TAG = mock_openrouter.REJECT_FIELD_TAG = mock_openrouter.THINK_UNLESS = None
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [ln for ln in r.stdout.splitlines() if " A " in ln and " B " in ln]
        self.assertEqual(len(rows), len(tags), r.stdout)
        self.assertEqual(len(mock_openrouter.SEEN), 2 * len(tags))
        self.assertTrue(all(b["max_tokens"] == 60 and b["reasoning"] == {"enabled": False}
                            and len(b["provider"]["only"]) == 1 for b in mock_openrouter.SEEN))
        with_switch = [b for b in mock_openrouter.SEEN if b.get("thinking") == {"type": "disabled"}]
        self.assertEqual(len(with_switch), len(tags), "exactly one request per endpoint carries DeepSeek's switch")
        self.assertEqual(sorted(b["provider"]["only"][0] for b in with_switch), sorted(tags))
        self.assertTrue(any(think in ln and "SWITCH WORKS" in ln for ln in rows), r.stdout)
        self.assertTrue(any(reject in ln and "BREAKS" in ln for ln in rows), r.stdout)
        self.assertTrue(any(mock_openrouter.REFUSE_TAG in ln and ln.endswith("same") for ln in rows)
                        or mock_openrouter.REFUSE_TAG not in tags)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def test_try_venue_switch_can_be_limited_to_named_providers(self):
        r = self.run_probe("--try-venue-switch", "Novita")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(mock_openrouter.SEEN)
        self.assertTrue(all(b["provider"]["only"][0].startswith("novita/") for b in mock_openrouter.SEEN))
        r = self.run_probe("--try-venue-switch", "Nobody")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Not listed at an accepted precision today: Nobody", r.stdout)

    def kimi_endpoints(self):
        """Every endpoint of Kimi K3 at its accepted precisions in the saved census."""
        path = os.path.join(CENSUS, "endpoints", "moonshotai__kimi-k3.json")
        if not os.path.exists(path):
            self.skipTest("Kimi K3 is not in the saved census")
        return [e["tag"] for e in load(path)["data"]["endpoints"]
                if e.get("quantization") in ("mxfp4", "fp4") and e.get("tag")]

    def test_try_venue_switch_on_a_named_checkpoint_says_whether_thinking_switches_off(self):
        tags = self.kimi_endpoints()
        mock_openrouter.THINK_TAG = tags[0]
        mock_openrouter.THINK_UNLESS = {"reasoning": {"effort": "none"}}
        try:
            r = self.run_probe("--try-venue-switch", "--checkpoint", "moonshotai/kimi-k3")
        finally:
            mock_openrouter.THINK_TAG = mock_openrouter.THINK_UNLESS = None
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [ln for ln in r.stdout.splitlines() if ln.startswith("kimi-k3 ")]
        self.assertEqual(len(rows), len(tags), r.stdout)
        self.assertEqual(len(mock_openrouter.SEEN), 3 * len(tags), "three forms on every endpoint")
        self.assertTrue(all(b["model"] == "moonshotai/kimi-k3" and b["max_tokens"] == 60 for b in mock_openrouter.SEEN))
        forms = [json.dumps({k: b.get(k) for k in ("reasoning", "thinking")}, sort_keys=True)
                 for b in mock_openrouter.SEEN]
        for form in ({"reasoning": {"enabled": False}, "thinking": None},
                     {"reasoning": {"effort": "none"}, "thinking": None},
                     {"reasoning": {"enabled": False}, "thinking": {"type": "disabled"}}):
            self.assertEqual(forms.count(json.dumps(form, sort_keys=True)), len(tags), form)
        self.assertTrue(any(tags[0] in ln and ln.endswith("OFF ONLY WITH B") for ln in rows), r.stdout)
        self.assertTrue(all(ln.endswith("OFF AS SENT") for ln in rows if tags[0] not in ln
                            and mock_openrouter.REFUSE_TAG not in ln and mock_openrouter.BREAK_TAG not in ln))
        self.assertIn("kimi-k3: ", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def test_try_venue_switch_reports_a_model_that_always_thinks(self):
        tags = self.kimi_endpoints()
        mock_openrouter.THINK_TAG = tags[0]
        mock_openrouter.THINK_UNLESS = {"no such switch": True}
        listing = load(os.path.join(CENSUS, "endpoints", "moonshotai__kimi-k3.json"))["data"]["endpoints"]
        provider = next(e["provider_name"] for e in listing if e.get("tag") == tags[0])
        try:
            r = self.run_probe("--try-venue-switch", "--checkpoint", "moonshotai/kimi-k3", provider)
        finally:
            mock_openrouter.THINK_TAG = mock_openrouter.THINK_UNLESS = None
        self.assertEqual(r.returncode, 0, r.stderr)
        row = [ln for ln in r.stdout.splitlines() if tags[0] in ln and ln.startswith("kimi-k3 ")]
        self.assertTrue(row and row[0].endswith("ALWAYS THINKS"), r.stdout)

    def test_try_venue_switch_needs_a_checkpoint_in_the_candidates(self):
        r = self.run_probe("--try-venue-switch", "--checkpoint")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--checkpoint needs a checkpoint", r.stdout)
        r = self.run_probe("--try-venue-switch", "--checkpoint", "nobody/no-model")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is not in candidates.json", r.stderr)
        self.assertFalse(mock_openrouter.SEEN)

    def test_try_switches_needs_a_known_account(self):
        r = self.run_probe("--try-switches", "Nobody")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Name one or more control-group accounts", r.stdout)
        self.assertFalse(mock_openrouter.SEEN)

    def test_offwindow_reading_has_its_own_folder(self):
        r = self.run_probe("--offwindow", "weekend", panel_changes={"round_spacing_minutes": 0})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = glob.glob(os.path.join(self.dir, "data", "offwindow", "*"))
        self.assertEqual(len(out), 1)
        self.assertRegex(os.path.basename(out[0]), r"^\d{4}-\d{2}-\d{2}-\d{4}$")
        manifest = load(os.path.join(out[0], "manifest.json"))
        self.assertEqual((manifest["mode"], manifest["offwindow_kind"]), ("offwindow", "weekend"))
        self.assertEqual(manifest["requests_made"], 3 * self.expected_targets())
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data", "probes")),
                         "an off-window reading must never land among the windows")

    def test_thinking_reading_buys_the_reference_at_each_effort(self):
        cands = load(os.path.join(ROOT, "candidates.json"))
        ref = next(e["openrouter_id"] for g in cands["grades"].values() for e in g if e.get("reference"))
        r = self.run_probe("--offwindow", "thinking")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = glob.glob(os.path.join(self.dir, "data", "offwindow", "*"))
        self.assertEqual(len(out), 1)
        self.assertRegex(os.path.basename(out[0]), r"^\d{4}-\d{2}-\d{2}-\d{4}-thinking$")
        manifest = load(os.path.join(out[0], "manifest.json"))
        self.assertEqual((manifest["mode"], manifest["offwindow_kind"], manifest["checkpoint"]),
                         ("offwindow", "thinking", ref))
        self.assertEqual(manifest["efforts"], ["low", "high"])
        self.assertGreaterEqual(len(manifest["targets"]), 5)
        self.assertTrue(all("__openrouter__" in t for t in manifest["targets"]), "the venue only, no direct accounts")
        self.assertEqual(manifest["requests_made"], 2 * len(manifest["targets"]))
        self.assertEqual(len(mock_openrouter.SEEN), 2 * len(manifest["targets"]))
        self.assertTrue(all(b["model"] == ref and b["max_tokens"] == 6000 and len(b["provider"]["only"]) == 1
                            for b in mock_openrouter.SEEN))
        efforts = sorted(b["reasoning"]["effort"] for b in mock_openrouter.SEEN)
        self.assertEqual(efforts, ["high"] * len(manifest["targets"]) + ["low"] * len(manifest["targets"]))
        recs = [load(p) for p in glob.glob(os.path.join(out[0], "requests", "*.json"))]
        self.assertEqual(sorted(rec["effort"] for rec in recs), efforts)
        self.assertEqual(len(glob.glob(os.path.join(out[0], "listing", "*.json"))), 1, "the reference's listing only")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data", "probes")),
                         "a thinking reading must never land among the windows")

    def test_offwindow_needs_a_kind(self):
        r = self.run_probe("--offwindow")
        self.assertEqual(r.returncode, 2)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "data")))

    def deepinfra_tags(self):
        """DeepInfra's endpoint tags at fp8 on the probed checkpoints in the saved census."""
        tags = set()
        for cp in load(os.path.join(ROOT, "panel.json"))["probe"]:
            path = os.path.join(CENSUS, "endpoints", cp.replace("/", "__") + ".json")
            if os.path.exists(path):
                tags |= {e["tag"] for e in load(path)["data"]["endpoints"]
                         if e.get("provider_name") == "DeepInfra" and e.get("quantization") == "fp8"}
        return tags

    TIERS = [("/flex", "lower-priority"), ("/priority", "higher-priority")]

    def bought(self):
        return [b["provider"]["only"][0] for b in mock_openrouter.SEEN if "provider" in b]

    def test_tiers_not_observed_are_not_bought(self):
        if not any(t.endswith("/flex") for t in self.deepinfra_tags()):
            self.skipTest("no flex tier in the saved census")
        tiers = {"not_observed": [{"provider": "DeepInfra", "tag_ends_with": end, "class": c, "from": "2026-01-01"}
                                  for end, c in self.TIERS]}
        r = self.run_probe("--rehearsal", panel_changes={"service_tiers": tiers})
        self.assertEqual(r.returncode, 0, r.stderr)
        deepinfra = [t for t in self.bought() if t.startswith("deepinfra/")]
        self.assertTrue(deepinfra)
        self.assertFalse([t for t in deepinfra if t.endswith(("/flex", "/priority"))], deepinfra)
        manifest = load(glob.glob(os.path.join(self.dir, "data", "rehearsals", "*", "manifest.json"))[0])
        self.assertEqual(manifest["requests_made"], 3 * self.expected_targets(),
                         "a provider with a standard endpoint is still probed, through it")

    def test_a_tier_is_bought_until_its_date(self):
        if not any(t.endswith("/flex") for t in self.deepinfra_tags()):
            self.skipTest("no flex tier in the saved census")
        tiers = {"not_observed": [{"provider": "DeepInfra", "tag_ends_with": end, "class": c, "from": "2099-01-01"}
                                  for end, c in self.TIERS]}
        r = self.run_probe("--rehearsal", panel_changes={"service_tiers": tiers})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue([t for t in self.bought() if t.endswith("/flex")], "the cheapest tier, as before its date")

    def test_each_request_has_a_total_time_limit(self):
        mock_openrouter.SLOW_TAG = "novita/fp8"
        try:
            r = self.run_probe("--test", panel_changes={"timeout_seconds": 2, "read_timeout_seconds": 1,
                                                        "probe": load(os.path.join(ROOT, "panel.json"))["probe"][:1]})
        finally:
            mock_openrouter.SLOW_TAG = None
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ERROR: time limit: no complete reply within 2 seconds", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
