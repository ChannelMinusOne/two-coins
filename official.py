"""Does the rule explain how the 34 models were graded?

    python official.py out/official-orders.csv

OpenHands published the grading log of every model. We read the logs for this bug straight out of the archives
(14 GB in all) and note where flatpages_tests ran and where the two groups ran.
The rule: a group fails if its folder comes after flatpages_tests, and passes if it comes before it.
"""
import csv
import gzip
import hashlib
import json
import os
import re
import sys
import tarfile
import time
import urllib.request
from multiprocessing import Pool

BUG = "django__django-10097"
KEEP = {"password pages": ("auth_tests", "auth_tests.test_templates.AuthTemplateTests"), "inline forms": ("generic_inline_admin", "generic_inline_admin.")}


def folders(log):
    """The test folders, in the order in which their first test shows up."""
    seen = []
    for name in re.findall(r"(?m)^\w+ \((\w+)\.[\w.]+\)", log.split("Ran ")[0]):
        if name not in seen:
            seen.append(name)
    return seen


def read(address):
    """Every grading of this bug in the archive: some models were graded more than once."""
    found = {}
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "python-urllib"}), timeout=120) as page:
        with tarfile.open(fileobj=page, mode="r|gz") as archive:
            for member in archive:
                folder, _, name = member.name.rpartition("/")
                if name in ("test_output.txt", "report.json", "patch.diff") and folder.endswith("/" + BUG):
                    found.setdefault(folder, {"date": 0})[name] = archive.extractfile(member).read().decode("utf-8", "replace")
                    found[folder]["date"] = max(found[folder]["date"], member.mtime)
    return found


def one(row):
    for attempt in range(3):
        try:
            found = read(row["log"])
            break
        except Exception as problem:
            print(row["file"], "attempt", attempt + 1, type(problem).__name__, str(problem)[:100], flush=True)
            found = {}
            time.sleep(20)
    lines = []
    found = {k: v for k, v in found.items() if "test_output.txt" in v and "report.json" in v}
    for number, (folder, files) in enumerate(sorted(found.items(), key=lambda item: item[1]["date"]), 1):
        log, report = files["test_output.txt"], json.loads(files["report.json"])
        report = report.get(BUG, report)
        failed = [t for group in report["tests_status"].values() for t in group["failure"]]
        seen = folders(log)
        place = {n: seen.index(n) + 1 if n in seen else 0 for n in ("auth_tests", "generic_inline_admin", "flatpages_tests")}
        count = {k: sum(key in t for t in failed) for k, (_, key) in KEEP.items()}
        says = {k: place[folder_] > place["flatpages_tests"] for k, (folder_, _) in KEEP.items()}
        agrees = all((count[k] > 0) == says[k] for k in KEEP) and report["resolved"] == (not any(says.values()))
        with gzip.open(f"{os.path.dirname(OUT) or '.'}/{row['file']}-{number}.log.gz", "wt", encoding="utf-8") as f:
            f.write(log)
        lines.append([row["model"], f"{number} of {len(found)}", time.strftime("%Y-%m-%d", time.gmtime(files["date"])), folder.split("/")[-3], hashlib.sha256(files.get("patch.diff", "").encode()).hexdigest()[:12],
                      "yes" if report["resolved"] else "no", count["password pages"], count["inline forms"], place["auth_tests"], place["generic_inline_admin"],
                      place["flatpages_tests"], len(seen), len(re.findall(r"(?m)^ERROR: setUpClass \(flatpages_tests", log)), "yes" if agrees else "NO"])
        print(*lines[-1], "| other failures:", sum(not any(key in t for _, key in KEEP.values()) for t in failed), flush=True)
    return lines or [[row["model"], "not found"]]


OUT = sys.argv[1]
if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    rows = list(csv.DictReader(open("data/official.csv", encoding="utf-8")))
    with Pool(4) as pool:
        lines = [line for some in pool.imap(one, rows, chunksize=1) for line in some]
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "grading", "date", "run", "patch", "passed", "password page tests failed", "inline form tests failed", "auth_tests ran as no.", "generic_inline_admin ran as no.",
                    "flatpages_tests ran as no.", "folders", "flatpages_tests classes that crashed", "the rule explains it"])
        w.writerows(lines)
    print(sum(line[-1] == "yes" for line in lines), "of", len(lines), "explained")
