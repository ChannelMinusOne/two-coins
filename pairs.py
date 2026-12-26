"""Which test folder breaks the ones that come after it?

    python pairs.py out/pairs.csv [patches/_django.patch]

In SWE-bench's own container: every test folder of Django once, followed by the two folders that decide this bug.
If the password pages or the inline forms fail now, that folder is the one.
"""
import csv
import json
import os
import re
import subprocess
import sys

IMAGE = "swebench/sweb.eval.x86_64.django_1776_django-10097:latest"
TWO = ["auth_tests.test_templates", "generic_inline_admin"]
SETUP = "source /opt/miniconda3/bin/activate && conda activate testbed && export LANG=en_US.UTF-8 LANGUAGE=en_US:en LC_ALL=en_US.UTF-8 && cd /testbed"


def main():
    out, patch = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "patches/_django.patch"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    box = subprocess.run(["docker", "run", "-d", "--rm", IMAGE, "sleep", "7200"], check=True, capture_output=True, text=True).stdout.strip()

    def shell(command, **more):
        done = subprocess.run(["docker", "exec", "-i", box, "bash", "-c", f"{SETUP} && {command}"], capture_output=True, text=True, errors="replace", **more)
        return done.stdout + done.stderr

    try:
        print(shell("sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen; locale-gen; git apply -v -; git status --short", input=open(patch, encoding="utf-8").read())[-300:])
        print(shell("python setup.py install 2>&1 | tail -2"))
        names = [n for n in shell("ls tests").split() if "." not in n and n not in ("data", "import_error_package", "templates")]
        rows = []
        for name in ["-"] + [n for n in names if n not in ("auth_tests", "generic_inline_admin")]:
            log = shell(f"./tests/runtests.py --verbosity 2 --settings=test_sqlite --parallel 1 {'' if name == '-' else name} {' '.join(TWO)}")
            bad = [m for m in re.findall(r"(?m)^(?:ERROR|FAIL): \w+ \(([\w.]+)\)", log)]
            row = [name, sum(b.startswith("auth_tests.test_templates") for b in bad), sum(b.startswith("generic_inline_admin") for b in bad),
                   (re.findall(r"Ran (\d+) tests?", log) or ["?"])[-1]]
            rows.append(row)
            print(*row, flush=True)
    finally:
        subprocess.run(["docker", "kill", box], capture_output=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["folder before them", "password page tests failed", "inline form tests failed", "tests run"])
        w.writerows(rows)


main()
