"""Are the 34 fixes right? Django's own tests for this bug decide, not SWE-bench's list.

    python right.py out/right.csv

In SWE-bench's own container: apply a model's patch, put Django's final lists of good and bad addresses in place
(the ones that came with the real fix), and run Django's validators tests.
"""
import csv
import json
import os
import re
import subprocess
import sys

IMAGE = "swebench/sweb.eval.x86_64.django_1776_django-10097:latest"
SETUP = "source /opt/miniconda3/bin/activate && conda activate testbed && export LANG=en_US.UTF-8 LANGUAGE=en_US:en LC_ALL=en_US.UTF-8 && cd /testbed"


def main():
    out = sys.argv[1]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    task = json.load(open("data/instance.json", encoding="utf-8"))
    base, tests = task["base_commit"], task["test_patch"]
    box = subprocess.run(["docker", "run", "-d", "--rm", IMAGE, "sleep", "7200"], check=True, capture_output=True, text=True).stdout.strip()

    def shell(command, **more):
        done = subprocess.run(["docker", "exec", "-i", box, "bash", "-c", f"{SETUP} && {command}"], capture_output=True, text=True, errors="replace", **more)
        return done.returncode, done.stdout + done.stderr

    rows = []
    try:
        shell("sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen; locale-gen")
        shell("pip uninstall -y Django django; true")   # so that /testbed is the only Django there is
        for file in sorted(os.listdir("patches")):
            shell("git reset -q --hard && git clean -fdq")
            code, said = shell("git apply -", input=open(f"patches/{file}", encoding="utf-8").read())
            shell(f"git checkout -q {base} -- tests/validators")
            code2, said2 = shell("git apply -", input=tests)
            _, log = shell("PYTHONPATH=/testbed ./tests/runtests.py --verbosity 2 --settings=test_sqlite --parallel 1 validators")
            where = (re.findall(r"Testing against Django installed in '([^']+)'", log) or ["?"])[0]
            bad = re.findall(r"(?m)^(?:ERROR|FAIL): (\w+) \(([\w.]+)\)", log)
            wrong = [w for w in re.findall(r"ValidationError not raised when validating '([^']+)'|ValidationError not raised[^\n]*?(http\S+)", log)]
            ran = (re.findall(r"Ran (\d+) tests?", log) or ["?"])[-1]
            rows.append([file[:-6].strip("_"), "yes" if ran != "?" and not bad and not code and not code2 else "no", len(bad), ran, where, " ".join(n for n, _ in bad)[:300]])
            print(*rows[-1], "| apply:", code, said[:120].strip(), code2, said2[:120].strip(), wrong[:3], flush=True)
            if bad and len(rows) < 6:
                print(log[log.find("======"):][:1500], flush=True)
    finally:
        subprocess.run(["docker", "kill", box], capture_output=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["patch", "right", "tests failed", "tests run", "Django from", "which"])
        w.writerows(rows)


main()
