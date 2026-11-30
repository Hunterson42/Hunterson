"""
The GPU specification table (step 48): what it holds, and what it says about
serving a reference.

    python3 scripts/gpuspecs.py --report     the table, and for each model in it
                                             how many of each GPU one copy needs

Why it exists. The derived series sets what a test job earns beside what a GPU
costs to rent. To go from a GPU's price to what it can produce, the series
needs each GPU's memory and throughput, from its maker; and the throughput
test (step 49) needs to know which machine can hold the reference at all.

What it is not. Never an input to the assessment. A specification is a
ceiling: what a GPU achieves serving the test job at the methodology's speed
floor comes from the throughput test, not from this table.

The rules the table follows are in gpu_specs.json itself: dense figures only,
per GPU for the board rented in eight-GPU machines, null with a reason for a
format a GPU cannot run, and every figure with the maker's page it came from.

Uses only the Python standard library.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.path.join(ROOT, "gpu_specs.json")
MACHINE = 8  # GPUs in the machines that are rented to serve a model of this size


def load(path=SPECS):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def gpus_to_hold(weights_gb, gpu):
    """The fewest of this GPU whose memory together holds the weights alone."""
    return math.ceil(weights_gb / gpu["memory_gb"])


def machine_memory(gpu, count=MACHINE):
    return round(gpu["memory_gb"] * count, 3)


def fits(model, gpu, count=MACHINE):
    """Whether a machine of this many GPUs has the model's minimum memory."""
    return machine_memory(gpu, count) >= model["minimum_memory_gb"]


def number(x, places=0):
    if x is None:
        return "n/a"
    return f"{x:,.{places}f}"


def report(specs):
    lines = ["GPU specification table, dense figures, per GPU", ""]
    lines.append(f"{'GPU':32} {'Board':10} {'Memory GB':>10} {'TB/s':>6} {'FP8 TFLOPS':>11} {'FP4 TFLOPS':>11} {'Watts':>6}")
    for g in specs["gpus"]:
        lines.append(f"{g['name']:32} {g['board']:10} {number(g['memory_gb']):>10} {number(g['bandwidth_tb_s'], 2):>6} "
                     f"{number(g['fp8_dense_tflops']):>11} {number(g['fp4_dense_tflops']):>11} {number(g['power_w']):>6}")
    for g in specs["gpus"]:
        for field, note in (("fp4_dense_tflops", "fp4_note"), ("power_w", "power_note")):
            if g[field] is None:
                lines.append(f"n/a, {g['name']}: {g[note]}")
    for m in specs["models"]:
        lines += ["", f"{m['checkpoint']}: weights about {m['weights_gb']} GB; least memory that serves it {m['minimum_memory_gb']} GB"]
        for g in specs["gpus"]:
            n = gpus_to_hold(m["weights_gb"], g)
            total = machine_memory(g)
            if total < m["weights_gb"]:
                verdict = f"{MACHINE} hold {number(total)} GB, less than the weights"
            else:
                verdict = (f"{MACHINE} hold {number(total)} GB, {number(total - m['weights_gb'])} GB beside the weights"
                           + ("" if fits(m, g) else f", below the {m['minimum_memory_gb']} GB minimum"))
            lines.append(f"  {g['name']:32} {n:>3} to hold the weights; {verdict}")
    return "\n".join(lines)


def main(argv):
    if argv[1:] == ["--report"]:
        print(report(load()))
        return 0
    print(__doc__.strip().splitlines()[2])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
