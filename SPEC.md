# Spec

Goal: fill GRC report fields from recorded evidence only, keep each claim tied to evidence that verifies, and invalidate a claim when its evidence changes (claim-diode).

Inputs: synthetic evidence under `examples/evidence`, `evidence/`, rules under `rules/`, mapping tables (`CROSSWALK.tsv`, `STANDARDS.tsv`, `ESCALATION.tsv`) and the planted fixtures under `fixtures/` and `mutants/`. Offline, standard library only.

Outputs: filled reports and OSCAL documents; verify lines such as `chain: 7/7 links verify`; `grc-autofill selftest 28/28`; `claimdiode mutants killed 12/12`; the test runner line `evaluate: N/N tests pass`.

Invariants: a field with no evidence stays a placeholder and is counted; one flipped byte in an evidence file invalidates the dependent claims and the verify exit code is 1; regenerating from the sources restores 0 invalidated claims; each planted rule mutant is caught.

Limits: synthetic inputs only, no real evidence was run, and judgment fields stay for a human. See the README Limitations sections.

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | every test function in `tests/` passes without pytest |
| test suite | `make test` | the evaluator and the pytest suite pass on the working tree and in a fresh clone |
| mutation pass | `make mutants` | each planted rule mutant is caught by claimdiode, exit 0 only when all are killed |
| results block | `make check` | the README results line equals what `report.py` prints from the code |
