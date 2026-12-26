"""Grades one patch the way SWE-bench does, but we choose the order of the test folders.

    python grade.py patches/_django.patch disk out/django-disk
    python grade.py patches/_django.patch 7 out/django-7

Order: "disk" changes nothing, "abc" sorts the folders, a number shuffles them with that seed.

Everything else is SWE-bench 4.1.0 (pip install swebench==4.1.0), the version the OpenHands Index is graded with:
its container, its eval script, its way of reading the log, its lists of tests. Django collects its test folders with
os.listdir, so the order is whatever the disk returns. We put a small sitecustomize.py next to the tests that sorts
or shuffles that one listing, and nothing else.

With SWE-bench 5.0.2 installed instead (pip install swebench==5.0.2) it takes the task from data/instance-v5.json. That is
SWE-bench Verified after the repairs of August 2026, revision 78f471bf655a3137b2e8a75af1501690ec009ec3 on Hugging Face.
"""
import json
import os
import re
import subprocess
import sys

from swebench.harness.grading import get_eval_report

try:
    from swebench.harness.test_spec.test_spec import make_test_spec
    TASK, MORE = "data/instance.json", dict(namespace="swebench")
except ImportError:                                                             # version 5
    from swebench.harness.utils import make_test_spec
    TASK, MORE = "data/instance-v5.json", {}

ORDER = '''import os, random
_list, _seed = os.listdir, os.environ.get("ORDER", "disk")
def listdir(path="."):
    names = _list(path)
    if _seed != "disk" and os.path.realpath(str(path)) == "/testbed/tests":
        names.sort()
        if _seed != "abc":
            random.Random(_seed).shuffle(names)
    return names
os.listdir = listdir
'''
GROUPS = {"password pages": "auth_tests.test_templates.AuthTemplateTests", "inline forms": "generic_inline_admin."}


def run(*command, **more):
    return subprocess.run(command, check=True, capture_output=True, text=True, errors="replace", **more).stdout


def folders(log):
    """The test folders, in the order in which their first test shows up."""
    seen = []
    for name in re.findall(r"(?m)^\w+ \((\w+)\.[\w.]+\)", log.split("Ran ")[0]):
        if name not in seen:
            seen.append(name)
    return seen


def main():
    patch, order, out = sys.argv[1:4]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    task = json.load(open(TASK, encoding="utf-8"))
    spec = make_test_spec(task, **MORE)
    image = spec.instance_image_key if hasattr(spec, "instance_image_key") else spec.image
    box = run("docker", "run", "-d", "--rm", "-e", f"ORDER={order}", "-e", "PYTHONPATH=/order", image, "sleep", "7200").strip()
    try:
        for name, text in (("/patch.diff", open(patch, encoding="utf-8").read()), ("/eval.sh", spec.eval_script), ("/order/sitecustomize.py", ORDER)):
            run("docker", "exec", "-i", box, "bash", "-c", f"mkdir -p $(dirname {name}) && cat > {name}", input=text)
        print(run("docker", "exec", "-w", "/testbed", box, "bash", "-c", "git apply -v /patch.diff 2>&1; git status --short"))
        log = run("docker", "exec", box, "bash", "-c", "/bin/bash /eval.sh 2>&1; true")
    finally:
        subprocess.run(["docker", "kill", box], capture_output=True)
    with open(out + ".log", "w", encoding="utf-8") as f:
        f.write(log)
    report = get_eval_report(spec, {"instance_id": task["instance_id"], "model_name_or_path": "x", "model_patch": "x"}, out + ".log", True)[task["instance_id"]]
    failed = [t for group in report["tests_status"].values() for t in group["failure"]] if "tests_status" in report else ["no report"]
    seen = folders(log)
    row = dict(patch=os.path.basename(patch)[:-6].strip("_"), order=order, passed=report["resolved"],
               **{name: sum(key in t for t in failed) for name, key in GROUPS.items()},
               other=[t for t in failed if not any(key in t for key in GROUPS.values())][:10],
               place={name: seen.index(name) + 1 for name in ("auth_tests", "generic_inline_admin", "flatpages_tests") if name in seen}, folders=seen)
    with open(out + ".json", "w", encoding="utf-8") as f:
        json.dump(row, f, indent=1)
    print({k: v for k, v in row.items() if k != "folders"}, "first:", seen[:8], flush=True)


main()
