# Issue #15 — Usability Improvements Retest

## 1. Objective

Retest the Workflow-Aware Eye-Rest Assistant to verify that its key user workflows function correctly and remain usable after the latest improvements.

## 2. Test Environment

| Item | Details |
|---|---|
| Project | INF2002 Team 36 — Workflow-Aware Eye-Rest Assistant |
| Platform | Windows |
| Application mode | Demo |
| Test date | 11 November 2026 |
| Tester | 2502905-Timothy |
| Branch | `test/issue-15-usability-retest` |
| Python version | 3.14.7 |
| Test framework | pytest 9.1.1 |

## 3. Automated Testing Results

| Test | Result |
|---|---|
| Unit tests (`python -m pytest -v`) | PASS — 50/50 |
| Ruff lint (`python -m ruff check .`) | PASS |
| Ruff format (`python -m ruff format --check .`) | PASS — 24 files formatted |
| Application launch in demo mode | PASS |

All existing automated tests passed without failures.

## 4. Manual Usability Retesting

| Test ID | Test Scenario | Result |
|---|---|---|
| UT-01 | Help and onboarding | PASS |
| UT-02 | Start study session | PASS |
| UT-03 | System tray minimise and restore | PASS |
| UT-04 | Natural-pause reminder | PASS |
| UT-05 | Timed reminder postponement | PASS |
| UT-06 | Guided break and skip functionality | PASS |
| UT-07 | End-of-session summary | PASS |

## 5. Observations

All seven manual usability test scenarios passed.

No unexpected behaviour or usability issues were reported during testing.

The tested workflows operated as expected in demo mode.

## 6. Test Summary

| Metric | Result |
|---|---|
| Manual test cases | 7 |
| Passed | 7 |
| Failed | 0 |
| Blocked | 0 |
| Automated unit tests | 50 passed |
| Reported usability issues | 0 |

## 7. Conclusion

The Workflow-Aware Eye-Rest Assistant successfully passed all seven manual usability retest scenarios and all 50 existing automated unit tests.

The results support the functional readiness of the tested workflows for further usability evaluation. No additional defects were identified during this testing session.

These results are based on one tester's evaluation and do not replace a broader user study involving representative participants.

**Related GitHub issue:** #15 — Retest usability improvements.