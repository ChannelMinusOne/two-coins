"""SWE-bench repaired its grading in August 2026. What does the repaired version say about our 20 runs?

    pip install swebench==5.0.2
    python again.py out/again.csv

The container and the commands in it are the same as in 4.1.0. What changed for this bug is the list of tests: the five
tests about inline forms are gone. So we give the 20 logs in results/logs to the grading code of 5.0.2 with today's list.
"""
import csv
import glob
import gzip
import json
import os
import re
import sys

from swebench.harness.grading import get_eval_report
from swebench.harness.utils import make_test_spec


def main():
    out = sys.argv[1]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    task = json.load(open("data/instance-v5.json", encoding="utf-8"))
    spec = make_test_spec(task)
    before = {(r["patch"], r["order"]): r for r in csv.DictReader(open("results/orders.csv", encoding="utf-8"))}
    names, rows = {"django": "Django's fix", "nothing": "fixes nothing"}, []
    for path in glob.glob("results/logs/*.log.gz"):
        patch, order = re.fullmatch(r"(\w+)-(\w+)\.log\.gz", os.path.basename(path)).groups()
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f, open("one.log", "w", encoding="utf-8") as g:
            g.write(f.read())
        report = get_eval_report(spec, {"instance_id": task["instance_id"], "model_name_or_path": "x", "model_patch": "x"}, "one.log", True)[task["instance_id"]]
        failed = [t for group in report["tests_status"].values() for t in group["failure"]]
        old = before[names[patch], order]
        rows.append([names[patch], order, old["passed"], "yes" if report["resolved"] else "no", len(failed), sum("auth_tests.test_templates" in t for t in failed),
                     old["auth_tests ran as no."], old["flatpages_tests ran as no."]])
    rows.sort(key=lambda r: (r[0], r[1] not in ("disk", "abc"), r[1] == "abc", r[1]))
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["patch", "order", "passed with 4.1.0", "passed with 5.0.2", "tests failed with 5.0.2", "of these about password pages", "auth_tests ran as no.", "flatpages_tests ran as no."])
        w.writerows(rows)
    print(open(out, encoding="utf-8").read())


main()
