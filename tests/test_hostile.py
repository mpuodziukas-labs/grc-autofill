"""Hostile inputs: each must end in a clean refusal or a malformed flag, never a traceback."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "examples" / "evidence"
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import claimdiode  # noqa: E402

# built from code points so this file stays plain ASCII
ARABIC_YEAR = "".join(chr(c) for c in (0x662, 0x660, 0x662, 0x666))
SUPERSCRIPT_TWO = chr(0xB2)


def run(*args):
    p = subprocess.run([sys.executable, str(ROOT / "grc_autofill.py"), *args], cwd=ROOT,
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def fresh_evidence(tmp):
    dst = os.path.join(tmp, "ev")
    shutil.copytree(str(EV), dst)
    return dst


def test_date_with_path_parts_is_refused_and_writes_nothing():
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "a", "out")
        rc, _, err = run("--evidence", str(EV), "poam", "--out", out, "--date", "x/../../escaped")
        assert rc == 2 and "--date" in err
        assert sorted(os.listdir(t)) == []


def test_bad_dates_are_refused():
    for d in ("2026-13-45", "2026-11-25\n", ARABIC_YEAR + "-11-25", "", "2026-1-5"):
        with tempfile.TemporaryDirectory() as t:
            rc, _, _ = run("--evidence", str(EV), "poam", "--out", os.path.join(t, "o"), "--date", d)
            assert rc == 2, repr(d)
            assert not os.path.exists(os.path.join(t, "o")), repr(d)


def test_valid_date_still_fills():
    with tempfile.TemporaryDirectory() as t:
        rc, _, _ = run("--evidence", str(EV), "poam", "--out", os.path.join(t, "o"), "--date", "2026-11-02")
        assert rc == 0 and os.path.exists(os.path.join(t, "o", "poam-2026-11-02.md"))


def test_missing_evidence_directory_is_exit_two():
    with tempfile.TemporaryDirectory() as t:
        rc, out, err = run("--evidence", os.path.join(t, "nope"), "poam", "--out", os.path.join(t, "o"))
        assert rc == 2 and "AUTO" not in out and "--evidence" in err


def test_nul_in_out_path_is_exit_two():
    # a NUL cannot travel through argv, so call main() directly
    import contextlib
    import io
    import grc_autofill as G
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        rc = G.main(["--evidence", str(EV), "poam", "--out", "o\x00x"])
    assert rc == 2 and "--out" in err.getvalue()


def test_out_path_that_is_a_file_is_exit_two():
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "afile")
        open(f, "w").close()
        rc, _, err = run("--evidence", str(EV), "poam", "--out", f)
        assert rc == 2 and "Traceback" not in err


def _fill_with(controls_bytes):
    with tempfile.TemporaryDirectory() as t:
        ev = fresh_evidence(t)
        with open(os.path.join(ev, "CONTROLS.tsv"), "wb") as f:
            f.write(controls_bytes)
        rc, out, _ = run("--evidence", ev, "soc2-style-controls-report", "--out", os.path.join(t, "o"))
        return rc, out


def test_nul_byte_in_a_tsv_is_malformed():
    good = (EV / "CONTROLS.tsv").read_bytes()
    rc, out = _fill_with(good.replace(b"\n", b"\x00\n", 1))
    assert rc == 1 and "MALFORMED evidence CONTROLS.tsv" in out


def test_bad_utf8_in_a_tsv_is_malformed():
    good = (EV / "CONTROLS.tsv").read_bytes()
    rc, out = _fill_with(good + b"\xff\xfe\n")
    assert rc == 1 and "MALFORMED evidence CONTROLS.tsv" in out


def test_absent_tsv_is_missing_not_malformed():
    with tempfile.TemporaryDirectory() as t:
        ev = fresh_evidence(t)
        os.remove(os.path.join(ev, "CONTROLS.tsv"))
        rc, out, _ = run("--evidence", ev, "soc2-style-controls-report", "--out", os.path.join(t, "o"))
        assert rc == 0 and "MALFORMED" not in out


def test_duplicate_control_ids_are_malformed():
    rows = (EV / "CONTROLS.tsv").read_text().split("\n")
    rc, out = _fill_with(("\n".join(rows + [rows[1]]) + "\n").encode())
    assert rc == 1 and "MALFORMED evidence CONTROLS.tsv" in out


def test_exception_age_digits_are_ascii_only():
    import grc_autofill as G
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "EXCEPTIONS.tsv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("id\tsource\tclass\tcause\tage_days\towner\n"
                    "ex-1\ts\tOPEN\tx\t" + SUPERSCRIPT_TWO + "\tops\nex-2\ts\tOPEN\ty\t5\tops\n")
        ctx = G._Ctx({"exceptions": p}, "2026-11-02", False)
        out = G._r_exc_table(ctx)
        assert out is not None and out.index("ex-2") < out.index("ex-1")


# claimdiode
def test_claimdiode_uuid_and_timestamp_reject_trailing_newline_and_unicode_digits():
    u = "00000000-0000-4000-8000-000000000000"
    assert claimdiode.UUID_RE.match(u)
    assert not claimdiode.UUID_RE.match(u + "\n")
    t = "2026-11-02T00:00:00Z"
    assert claimdiode.TS_RE.match(t)
    assert not claimdiode.TS_RE.match(t + "\n")
    assert not claimdiode.TS_RE.match(chr(0x662) + "026-11-02T00:00:00Z")


def test_claimdiode_non_numeric_threshold_is_not_tested_not_a_crash():
    rule = {"field": "m.x", "op": ">=", "threshold": "high"}
    assert claimdiode.eval_value(rule, {"m": {"x": 1}}) == "NOT_TESTED"


def test_claimdiode_nan_metric_never_passes():
    nan = float("nan")
    for op in claimdiode.OPS:
        rule = {"field": "x", "op": op, "threshold": 1}
        assert claimdiode.eval_value(rule, {"x": nan}) != "PASS", op


def test_claimdiode_deeply_nested_json_is_unreadable_not_a_crash():
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "deep.json")
        with open(p, "w") as f:
            f.write("[" * 100000 + "]" * 100000)
        assert claimdiode.json_load(p) is None
