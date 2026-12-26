"""Why does flatpages_tests break the tests that come after it?

    python why.py out/why.csv

In SWE-bench's own container: which SQLite is in there, how does flatpages_tests end,
and which settings are on in the test that comes next?
"""
import csv
import os
import re
import subprocess
import sys

IMAGE = "swebench/sweb.eval.x86_64.django_1776_django-10097:latest"
SETUP = "source /opt/miniconda3/bin/activate && conda activate testbed && export LANG=en_US.UTF-8 LANGUAGE=en_US:en LC_ALL=en_US.UTF-8 && cd /testbed"
NEXT = '''from django.conf import settings
from django.test import SimpleTestCase


class Next(SimpleTestCase):
    def test_next(self):
        print("\\nURLS", settings.ROOT_URLCONF)
        print("TEMPLATES", settings.TEMPLATES[0].get("DIRS"), settings.TEMPLATES[0].get("APP_DIRS"))
        print("MIDDLEWARE", len(settings.MIDDLEWARE), settings.MIDDLEWARE[-1])
'''


def main():
    out = sys.argv[1]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    box = subprocess.run(["docker", "run", "-d", "--rm", IMAGE, "sleep", "3600"], check=True, capture_output=True, text=True).stdout.strip()

    def shell(command, **more):
        done = subprocess.run(["docker", "exec", "-i", box, "bash", "-c", f"{SETUP} && {command}"], capture_output=True, text=True, errors="replace", **more)
        return done.stdout + done.stderr

    rows = []
    try:
        shell("sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen; locale-gen")
        print(shell("git log -1 --format='Django %h %cd'"), shell("python -c 'import sqlite3, sys; print(sys.version.split()[0], sqlite3.sqlite_version)'"))
        python, sqlite = shell("python -c 'import sqlite3, sys; print(sys.version.split()[0], sqlite3.sqlite_version)'").split()[:2]
        shell("mkdir -p tests/zz_next && touch tests/zz_next/__init__.py && cat > tests/zz_next/tests.py", input=NEXT)
        for before in ("", "contenttypes_tests", "flatpages_tests"):
            log = shell(f"./tests/runtests.py --verbosity 2 --settings=test_sqlite --parallel 1 {before} zz_next")
            found = {k: (re.findall(rf"(?m)^{k} (.*)$", log) or ["?"])[0] for k in ("URLS", "TEMPLATES", "MIDDLEWARE")}
            crashed = len(re.findall(r"(?m)^ERROR: setUpClass ", log))
            missing = sorted(set(re.findall(r"no such table: (\S+)", log)))
            rows.append([before or "nothing", python, sqlite, crashed, " ".join(missing), *found.values()])
            print(*rows[-1], sep=" | ", flush=True)
            if before == "flatpages_tests":
                print(log[-3000:])
    finally:
        subprocess.run(["docker", "kill", box], capture_output=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["folder before", "Python", "SQLite", "classes that crashed in setUpClass", "missing table", "ROOT_URLCONF in the next test", "TEMPLATES in the next test", "MIDDLEWARE in the next test"])
        w.writerows(rows)


main()
