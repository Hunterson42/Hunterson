"""
Tests for scripts/stamp.py.
Run from the repository root:  python3 tests/test_stamp.py

Neither service is contacted. OpenTimestamps is replaced by a small stand-in
for the `ots` command, and FreeTSA by a real RFC 3161 authority run locally
with openssl, with its own test certificates, so that the openssl checks are
the real ones. Uses temporary folders only.
"""
import datetime as dt
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import stamp  # noqa: E402

FAKE_OTS = textwrap.dedent('''\
    #!/usr/bin/env python3
    # Stand-in for the OpenTimestamps client: stamp, info and upgrade only.
    import hashlib, os, shutil, sys
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cmd, files = args[0], args[1:]
    def digest(path):
        return hashlib.sha256(open(path, "rb").read()).hexdigest()
    if cmd == "stamp":
        if os.environ.get("FAKE_OTS_DOWN"):
            sys.exit(1)
        for f in files:
            open(f + ".ots", "w").write("PENDING " + digest(f))
    elif cmd == "info":
        kind, h = open(files[0]).read().split()[:2]
        print("File sha256 hash: " + h)
        print("Timestamp:")
        if kind == "COMPLETE":
            print("verify BitcoinBlockHeaderAttestation(900000)")
        else:
            print("verify PendingAttestation('https://a.pool.opentimestamps.org')")
    elif cmd == "upgrade":
        for p in files:
            h = open(p).read().split()[1]
            shutil.move(p, p + ".bak")
            if os.environ.get("FAKE_OTS_CONFIRMED"):
                open(p, "w").write("COMPLETE " + h)
            else:
                open(p, "w").write("PENDING " + h + " rewritten")
''')

TSA_CONF = textwrap.dedent('''\
    [ tsa ]
    default_tsa = tsa_config1
    [ tsa_config1 ]
    serial = {dir}/serial
    crypto_device = builtin
    signer_cert = {dir}/tsa.crt
    certs = {dir}/cacert.pem
    signer_key = {dir}/tsa.key
    signer_digest = sha256
    default_policy = 1.2.3.4.1
    digests = sha256, sha512
    accuracy = secs:1
    ordering = yes
    tsa_name = yes
    ess_cert_id_chain = no
    ess_cert_id_alg = sha256
''')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def read(path, mode="r"):
    with open(path, mode) as f:
        return f.read()


def openssl(*args, cwd):
    subprocess.run(["openssl", *args], cwd=cwd, check=True, capture_output=True)


def make_authority(folder, name):
    """A test CA and a time-stamping certificate signed by it."""
    os.makedirs(folder)
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "cacert.pem",
            "-subj", f"/CN={name} test CA", "-days", "2",
            "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign",
            cwd=folder)
    openssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", "tsa.key", "-out", "tsa.csr",
            "-subj", f"/CN={name} test TSA", cwd=folder)
    write(os.path.join(folder, "ext.cnf"),
          "extendedKeyUsage=critical,timeStamping\nkeyUsage=critical,digitalSignature,nonRepudiation\n")
    openssl("x509", "-req", "-in", "tsa.csr", "-CA", "cacert.pem", "-CAkey", "ca.key", "-CAcreateserial",
            "-out", "tsa.crt", "-days", "2", "-extfile", "ext.cnf", cwd=folder)
    write(os.path.join(folder, "serial"), "01\n")
    write(os.path.join(folder, "tsa.cnf"), TSA_CONF.format(dir=folder))


def local_tsa(folder):
    """A function that answers an RFC 3161 query as the authority in folder would."""
    def answer(body):
        with tempfile.TemporaryDirectory() as tmp:
            q, r = os.path.join(tmp, "q.tsq"), os.path.join(tmp, "r.tsr")
            with open(q, "wb") as f:
                f.write(body)
            openssl("ts", "-reply", "-config", os.path.join(folder, "tsa.cnf"), "-queryfile", q,
                    "-out", r, cwd=folder)
            return read(r, "rb")
    return answer


class StampTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        make_authority(os.path.join(cls.keys, "good"), "Good")
        make_authority(os.path.join(cls.keys, "other"), "Other")
        cls.ots = os.path.join(cls.keys, "ots")
        write(cls.ots, FAKE_OTS)
        os.chmod(cls.ots, os.stat(cls.ots).st_mode | stat.S_IEXEC)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys)

    def setUp(self):
        self.pub = tempfile.mkdtemp()
        self.priv = tempfile.mkdtemp()
        self.fp_census = os.path.join(self.pub, "data/hashes/census/2026-10-01.sha256")
        self.fp_assess = os.path.join(self.pub, "data/hashes/assessments/2026-10-27/deepseek-v4.1-flash.sha256")
        write(self.fp_census, "aa  data/census/2026-10-01/models.json\n")
        write(self.fp_assess, "bb  data/assessments/2026-10-27/deepseek-v4.1-flash.json\n")
        good = os.path.join(self.keys, "good")
        for name in ("tsa.crt", "cacert.pem"):
            write(os.path.join(self.priv, "data/stamps/certs", name), read(os.path.join(good, name)))
        self.saved = (stamp.OTS, stamp.post_query, stamp.download, stamp.pause)
        stamp.OTS = self.ots
        stamp.post_query = local_tsa(good)
        stamp.download = self.no_network
        self.pauses = []
        stamp.pause = self.pauses.append
        for var in ("FAKE_OTS_DOWN", "FAKE_OTS_CONFIRMED"):
            os.environ.pop(var, None)

    def tearDown(self):
        stamp.OTS, stamp.post_query, stamp.download, stamp.pause = self.saved
        shutil.rmtree(self.pub)
        shutil.rmtree(self.priv)

    @staticmethod
    def no_network(url):
        raise OSError("no network in tests")

    def run_quietly(self, **kw):
        devnull = open(os.devnull, "w")
        old, sys.stdout = sys.stdout, devnull
        try:
            return stamp.stamp_all(self.pub, self.priv, now=dt.datetime(2026, 10, 21, 15, 0), **kw)
        finally:
            sys.stdout = old
            devnull.close()

    def test_every_fingerprint_gets_both_proofs(self):
        c = self.run_quietly()
        self.assertEqual((c["stamped"], c["signed"], c["failed"]), (2, 2, 0))
        for fp in (self.fp_census, self.fp_assess):
            self.assertTrue(os.path.exists(fp + ".ots"))
            self.assertTrue(os.path.exists(fp + ".tsr"))

    def test_token_verifies_with_openssl_as_the_readme_says(self):
        self.run_quietly()
        certs = os.path.join(self.pub, "data/stamps/certs")
        r = subprocess.run(["openssl", "ts", "-verify", "-data", self.fp_census, "-in", self.fp_census + ".tsr",
                            "-CAfile", os.path.join(certs, "cacert.pem"),
                            "-untrusted", os.path.join(certs, "tsa.crt")], capture_output=True, text=True)
        self.assertIn("Verification: OK", r.stdout, r.stderr)

    def test_certificates_copied_from_private_with_their_sums(self):
        self.run_quietly()
        certs = os.path.join(self.pub, "data/stamps/certs")
        sums = read(os.path.join(certs, "SHA256SUMS"))
        for name in ("tsa.crt", "cacert.pem"):
            h = hashlib.sha256(read(os.path.join(certs, name), "rb")).hexdigest()
            self.assertIn(f"{h}  data/stamps/certs/{name}", sums)

    def test_a_reply_that_does_not_verify_is_not_written(self):
        stamp.post_query = local_tsa(os.path.join(self.keys, "other"))
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["failed"], c["skipped"]), (0, 2, 1))
        self.assertFalse(os.path.exists(self.fp_census + ".tsr"))
        self.assertFalse(os.path.exists(self.fp_assess + ".tsr"))
        self.assertEqual(self.pauses, [stamp.TSA_RETRY_PAUSE])          # the first tried twice, the other not asked
        failure = [n for n in c["notes"] if n.startswith("RFC 3161, ")][0]
        self.assertIn("did not verify, so it was not written (openssl: ", failure)
        self.assertIn("; then, after a pause, the reply did not verify", failure)

    def test_a_reply_that_does_not_verify_gives_openssls_reason_and_version(self):
        stamp.post_query = local_tsa(os.path.join(self.keys, "other"))
        c = self.run_quietly()
        failure = [n for n in c["notes"] if n.startswith("RFC 3161, ")][0]
        self.assertIn("Verification: FAILED", failure)
        version = subprocess.run(["openssl", "version"], capture_output=True, text=True).stdout.strip()
        self.assertIn(version, failure)

    def test_freetsa_down_is_asked_once_a_run_not_once_a_proof(self):
        """FreeTSA as seen from 8 December 2026: a server error for every request."""
        asked = []

        def down(body):
            asked.append(1)
            raise OSError("HTTP Error 500: Internal Server Error")
        stamp.post_query = down
        third = os.path.join(self.pub, "data/hashes/probes/2026-10-27.sha256")
        write(third, "cc  data/probes/2026-10-27/manifest.json\n")
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["failed"], c["skipped"]), (0, 3, 2))
        self.assertEqual((len(asked), self.pauses), (2, [stamp.TSA_RETRY_PAUSE]))   # one proof, two tries, one pause
        rfc = [n for n in c["notes"] if n.startswith("RFC 3161")]
        self.assertEqual(len(rfc), 2)                                   # the failure, and one line for the rest
        self.assertIn("HTTP Error 500", rfc[0])
        self.assertIn("the other 2 missing proofs were not asked for in this run", rfc[1])
        self.assertEqual(c["stamped"], 3)                               # OpenTimestamps unaffected
        stamp.post_query = local_tsa(os.path.join(self.keys, "good"))   # FreeTSA back: every proof made
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["failed"], c["skipped"]), (3, 0, 0))
        for fp in (self.fp_census, self.fp_assess, third):
            self.assertTrue(os.path.exists(fp + ".tsr"))

    def test_a_proof_signed_on_the_second_try_does_not_stop_the_rest(self):
        n = self.refuse({1})                     # the first fingerprint's first try, as on 16 November
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["retried"], c["failed"], c["skipped"]), (2, 1, 0, 0))
        self.assertEqual(n[0], 3)

    def refuse(self, which):
        """FreeTSA as seen on 16 and 18 November: answers, except on the requests numbered in `which`."""
        good, n = stamp.post_query, [0]

        def answer(body):
            n[0] += 1
            if n[0] in which:
                raise OSError("HTTP Error 429: Too Many Requests")
            return good(body)
        stamp.post_query = answer
        return n

    def test_a_refused_request_is_tried_once_more_after_a_pause(self):
        n = self.refuse({2})                     # the second fingerprint's first try
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["retried"], c["failed"]), (2, 1, 0))
        self.assertEqual((n[0], self.pauses), (3, [stamp.TSA_RETRY_PAUSE]))
        for fp in (self.fp_census, self.fp_assess):
            self.assertTrue(os.path.exists(fp + ".tsr"))
        self.assertIn("signed on the second try; the first failed: HTTP Error 429", " ".join(c["notes"]))

    def test_refused_twice_is_reported_and_tried_next_run(self):
        self.refuse({2, 3})
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["failed"]), (1, 1))
        self.assertEqual(len(self.pauses), 1)                          # one retry, no more
        stamp.post_query = local_tsa(os.path.join(self.keys, "good"))
        c = self.run_quietly()
        self.assertEqual((c["signed"], c["failed"]), (1, 0))

    def test_in_github_actions_each_note_is_left_as_a_warning(self):
        self.refuse({1, 2})
        os.environ["GITHUB_ACTIONS"] = "true"
        out = tempfile.TemporaryFile("w+")
        old, sys.stdout = sys.stdout, out
        try:
            stamp.stamp_all(self.pub, self.priv, now=dt.datetime(2026, 10, 21, 15, 0))
        finally:
            sys.stdout = old
            os.environ.pop("GITHUB_ACTIONS")
        out.seek(0)
        lines = out.read().splitlines()
        warnings = [l for l in lines if l.startswith("::warning title=Timestamps::")]
        self.assertEqual(len(warnings), 2)                              # the failure, and the proof not asked for
        self.assertIn("HTTP Error 429", warnings[0])
        self.assertIn("the other 1 missing proof was not asked for", warnings[1])
        self.assertFalse(any("\n" in w[1:] for w in warnings))

    def test_without_certificates_nothing_is_signed_and_nothing_breaks(self):
        shutil.rmtree(os.path.join(self.priv, "data/stamps"))
        c = self.run_quietly()
        self.assertEqual(c["signed"], 0)
        self.assertEqual(c["stamped"], 2)
        self.assertFalse(os.path.exists(self.fp_census + ".tsr"))

    def test_proofs_are_written_once(self):
        self.run_quietly()
        before = {p: read(p, "rb") for p in (self.fp_census + ".ots", self.fp_census + ".tsr")}
        c = self.run_quietly()
        self.assertEqual((c["stamped"], c["signed"]), (0, 0))
        for p, data in before.items():
            self.assertEqual(read(p, "rb"), data)

    def test_pending_proof_is_left_exactly_as_it_was(self):
        self.run_quietly()
        proof = self.fp_census + ".ots"
        before = read(proof, "rb")
        c = self.run_quietly()
        self.assertEqual(c["pending"], 2)
        self.assertEqual(read(proof, "rb"), before)
        self.assertFalse(os.path.exists(proof + ".bak"))

    def test_pending_proof_is_completed_once_then_never_touched(self):
        self.run_quietly()
        os.environ["FAKE_OTS_CONFIRMED"] = "1"
        c = self.run_quietly()
        self.assertEqual(c["completed"], 2)
        proof = self.fp_census + ".ots"
        self.assertTrue(read(proof).startswith("COMPLETE"))
        self.assertFalse(os.path.exists(proof + ".bak"))
        done = read(proof, "rb")
        c = self.run_quietly()
        self.assertEqual((c["completed"], c["pending"]), (0, 0))
        self.assertEqual(read(proof, "rb"), done)

    def test_calendar_down_is_retried_next_run(self):
        os.environ["FAKE_OTS_DOWN"] = "1"
        c = self.run_quietly()
        self.assertEqual((c["stamped"], c["signed"]), (0, 2))
        self.assertFalse(os.path.exists(self.fp_census + ".ots"))
        os.environ.pop("FAKE_OTS_DOWN")
        c = self.run_quietly()
        self.assertEqual(c["stamped"], 2)

    def test_without_the_client_only_rfc3161_proofs_are_made(self):
        stamp.OTS = os.path.join(self.keys, "no-such-ots")
        c = self.run_quietly()
        self.assertEqual((c["stamped"], c["signed"]), (0, 2))

    def test_start_is_recorded_once(self):
        self.run_quietly()
        path = os.path.join(self.pub, "data/hashes/stamping-began.txt")
        first = read(path)
        self.assertIn("2026-10-21 15:00 UTC", first)
        write(os.path.join(self.pub, "data/hashes/census/2026-10-02.sha256"), "cc  x\n")
        devnull = open(os.devnull, "w")
        old, sys.stdout = sys.stdout, devnull
        try:
            stamp.stamp_all(self.pub, self.priv, now=dt.datetime(2026, 10, 22, 6, 30))
        finally:
            sys.stdout = old
            devnull.close()
        self.assertEqual(read(path), first)

    def test_main_never_fails_because_of_a_service(self):
        stamp.post_query = self.no_network
        os.environ["FAKE_OTS_DOWN"] = "1"
        devnull = open(os.devnull, "w")
        old, sys.stdout = sys.stdout, devnull
        try:
            self.assertEqual(stamp.main(["stamp.py", self.pub, "--certs-from", self.priv]), 0)
        finally:
            sys.stdout = old
            devnull.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
