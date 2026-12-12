# Changelog entry 4.33 (verbatim, moved in 4.60)

## 4.33 — Test lane offers pairs with an exact operation count first

- Attempt 81 (`48820902066`, base `cc6cf32`, 4.32.0) chose M-03 (CLI wall time), which has no exact count, so `ops` was `unavailable`: `e4_shadow` rejected (effect -0.002, floor 0.029). The 88 forecast-admitted pairs included M-03.
- `experiment.exact_ops_pairs`: when any E4-relevant pair uses M-04, M-05 or M-06, only those are offered (`exact_ops_only` in the prefilter report); with only M-03 left, nothing changes. New test in `test_experiment.py`; no test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

