"""README numbers must equal the printed output of the tools they describe."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def run(*args):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, (args, p.stdout[-300:], p.stderr[-300:])
    lines = p.stdout.strip().splitlines()
    assert lines, args
    return lines


def all_counts(pattern):
    found = re.findall(pattern, README)
    assert found, "README no longer mentions " + pattern
    return set(found)


def test_grc_autofill_selftest_count():
    out = run("grc_autofill.py", "--selftest")
    n = re.fullmatch(r"grc-autofill selftest (\d+/\d+)", out[-1]).group(1)
    assert all_counts(r"grc-autofill selftest (\d+/\d+)") == {n}
    total = int(n.split("/")[1])
    planted = sum(1 for ln in out if ln.startswith("PASS PLANTED"))
    assert "%d of the %d" % (planted, total) in README
    assert "runs %d checks" % total in README


def test_claimdiode_selftest_and_mutant_counts():
    out = run("claimdiode.py", "--selftest")
    m = re.fullmatch(r"claimdiode mutants killed (\d+/\d+)", out[-2]).group(1)
    s = re.fullmatch(r"claimdiode selftest (\d+/\d+)", out[-1]).group(1)
    assert all_counts(r"claimdiode mutants killed (\d+/\d+)") == {m}
    assert all_counts(r"claimdiode selftest (\d+/\d+)") == {s}
    assert "kills %s mutants" % m.replace("/", " of ") in README


def test_trace_and_rbac_counts():
    chk = run("trace.py", "check")[-1]
    assert all_counts(r"(trace: \d+/\d+ rows verify)") == {chk}
    st = run("trace.py", "--selftest")[-1]
    assert all_counts(r"(trace selftest \d+/\d+)") == {st}
    rb = run("rbac.py", "--selftest")[-1]
    assert all_counts(r"(rbac selftest \d+/\d+)") == {rb}


def test_escalate_count():
    with tempfile.TemporaryDirectory() as t:
        last = run("trace.py", "escalate", "--findings", "examples/findings.json", "--out", t)[-1]
    assert all_counts(r"(escalate: \d+ issues from \d+ findings)") == {last}


def test_demo_output_lines():
    with tempfile.TemporaryDirectory() as t:
        out = run("grc_autofill.py", "--evidence", "examples/evidence", "--all", "--out", t, "--date", "2026-11-02")
    assert out[-1] in README
    ssp = [ln for ln in out if ln.startswith("grc-autofill: ssp AUTO")]
    assert ssp and ssp[-1] in README


def test_template_count():
    n = len([p for p in (ROOT / "templates").glob("*.md")])
    assert "%d templates" % n in README


def test_pytest_passed_count():
    p = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True)
    m = re.search(r"(\d+) tests? collected", p.stdout)
    assert m, p.stdout[-300:] + p.stderr[-300:]
    assert all_counts(r"`(\d+) passed`") == {m.group(1)}
