"""
The GPU specification table (step 48): gpu_specs.json and scripts/gpuspecs.py.
Every figure is a maker's, dense, per GPU, with the page it came from.
Run with: python3 -m unittest discover tests
"""
import json
import os
import re
import sys
import unittest
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import gpuspecs  # noqa: E402

FIELDS = ("id", "name", "board", "memory_gb", "bandwidth_tb_s", "fp8_dense_tflops", "fp8_sparse_tflops",
          "fp8_dense_from", "fp4_dense_tflops", "fp4_note", "power_w", "power_note", "sources")
MAKERS = ("nvidia.com", "amd.com")


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = gpuspecs.load()
        cls.gpu = {g["id"]: g for g in cls.specs["gpus"]}

    def test_the_six_gpus_step_48_names(self):
        self.assertEqual(sorted(self.gpu), sorted(["h100", "h200", "b200", "b300", "mi355x", "rtx5090"]))
        for g in self.specs["gpus"]:
            for f in FIELDS:
                self.assertIn(f, g, (g["id"], f))

    def test_every_figure_comes_from_its_maker_with_a_date(self):
        for g in self.specs["gpus"]:
            self.assertTrue(g["sources"], g["id"])
            for s in g["sources"]:
                host = urlparse(s["url"]).hostname
                self.assertTrue(any(host == m or host.endswith("." + m) for m in MAKERS), (g["id"], host))
                self.assertRegex(s["read"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertTrue(s["says"].strip())

    def test_dense_never_sparse(self):
        for g in self.specs["gpus"]:
            self.assertLessEqual(g["fp8_dense_tflops"] * 2, g["fp8_sparse_tflops"] * 1.02, g["id"])
            if "half" in g["fp8_dense_from"]:
                self.assertEqual(g["fp8_dense_tflops"] * 2, g["fp8_sparse_tflops"], g["id"])
        # the figures the makers print are the sparse ones: the dense are half
        self.assertEqual(self.gpu["h100"]["fp8_dense_tflops"], 1979)
        self.assertEqual(self.gpu["b200"]["fp4_dense_tflops"], 72000 / 8)
        self.assertEqual(self.gpu["b300"]["fp4_dense_tflops"], 108000 / 8)

    def test_hopper_has_no_fp4_and_says_why(self):
        for gid in ("h100", "h200"):
            self.assertIsNone(self.gpu[gid]["fp4_dense_tflops"])
            self.assertIn("not supported", self.gpu[gid]["fp4_note"])
        for g in self.specs["gpus"]:
            for field in ("fp4_dense_tflops", "power_w"):
                if g[field] is not None:
                    self.assertGreater(g[field], 0, (g["id"], field))

    def test_boards_rented_in_eight_gpu_machines(self):
        for gid in ("h100", "h200", "b200", "b300"):
            self.assertEqual(self.gpu[gid]["board"], "SXM")
        self.assertEqual(self.gpu["mi355x"]["board"], "OAM")

    def test_figures_derived_from_a_system_say_so(self):
        for gid in ("b200", "b300"):
            g = self.gpu[gid]
            self.assertIn("divided by", g["memory_from"] + g["bandwidth_from"] + g["fp8_dense_from"])

    def test_the_file_is_written_plainly(self):
        with open(gpuspecs.SPECS, encoding="utf-8") as f:
            text = f.read()
        self.assertNotRegex(text, "[–—!]")


class ReferenceTests(unittest.TestCase):
    """What the table says about serving the reference, which decides the throughput test's machine."""

    @classmethod
    def setUpClass(cls):
        cls.specs = gpuspecs.load()
        cls.gpu = {g["id"]: g for g in cls.specs["gpus"]}
        cls.ref = [m for m in cls.specs["models"] if m["checkpoint"] == "deepseek/deepseek-v4.1-flash"][0]

    def test_how_many_of_each_gpu_hold_one_copy(self):
        held = {gid: gpuspecs.gpus_to_hold(self.ref["weights_gb"], g) for gid, g in self.gpu.items()}
        self.assertEqual(held, {"h100": 7, "h200": 4, "b200": 3, "b300": 2, "mi355x": 2, "rtx5090": 16})

    def test_eight_h100s_only_just_clear_the_minimum(self):
        h100, h200 = self.gpu["h100"], self.gpu["h200"]
        self.assertTrue(gpuspecs.fits(self.ref, h100))
        self.assertLess(gpuspecs.machine_memory(h100) - self.ref["minimum_memory_gb"], 30)
        self.assertGreater(gpuspecs.machine_memory(h200) - self.ref["weights_gb"], 600)
        self.assertFalse(gpuspecs.fits(self.ref, self.gpu["rtx5090"]))

    def test_the_report_runs(self):
        text = gpuspecs.report(self.specs)
        self.assertIn("NVIDIA H200", text)
        self.assertIn("less than the weights", text)
        self.assertNotRegex(text, r"-\d")   # no negative memory


class PublishedTests(unittest.TestCase):
    def test_the_mirror_publishes_it(self):
        with open(os.path.join(ROOT, "scripts", "mirror.sh"), encoding="utf-8") as f:
            files = re.search(r"FILES=\(([^)]*)\)", f.read()).group(1).split()
        self.assertIn("gpu_specs.json", files)

    def test_the_readme_lists_it(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.assertIn("`gpu_specs.json`", f.read())


if __name__ == "__main__":
    unittest.main()
