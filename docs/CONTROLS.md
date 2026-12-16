# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=8ba50252 -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Runs the evaluator and pytest suite for report filling and claim binding. | `make test` |
| NIST SP 800-53 Rev 5 | SA-11(7) | Verify Scope of Testing and Evaluation | Plants rule mutants and requires claimdiode to catch every one. | `make mutants` |
| NIST SP 800-53 Rev 5 | SI-7 | Software, Firmware, and Information Integrity | Compares the README results line with what report.py prints from the code. | `make check` |
| NIST SP 800-53 Rev 5 | CA-2 | Control Assessments | Runs every test function in tests without pytest, covering the policy-rule checks. | `python3 evaluate.py` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 4 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
