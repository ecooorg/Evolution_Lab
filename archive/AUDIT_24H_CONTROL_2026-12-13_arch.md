# 24-hour control of the 48-hour trial: audit of the first day

Cut-off: 2026-12-13 16:02 UTC (17:02 Zurich). Window: last 24 h (from 2026-12-12 16:00 UTC). Sources: branches `lab-ledger`, `lab-status`, `workflow-logs` of Evolution_Lab; `aether/state/test_evolution_trial.json` of Aether_Reverse; branch `ace-ledger` of Cognitive_Lab. Experiment times are reconstructed from ledger recording times (backfilled entries make boundaries approximate).

## Summary

Infrastructure ran without stops (conductor, watchdog, ledger, health check, ACE chain; failure streak 0). Scientific yield was low: of 472 lab experiments in 24 h only 18 were distinct accepted candidates, and 217 attempts (46 %) went to two targets that could not be solved because of a policy defect. Production test lane: 81 `test_validated`, all with E4 rejected. ACE solve rate fell from 54 % to 22 %.

## Evolution_Lab

- 24 h: 472 experiments (532 total); accepted 211, rejected 145, failed 116; distinct accepted candidates by SHA: 18 (21 of 245 accepted over the whole trial); best speedup_min 59.5x (unique_sorted); last new accepted candidate about 4 h before the cut-off; about 322k estimated tokens, 621 API requests in total.
- Finding A (critical): `uniques_in_order` (172 attempts) and `elements_in_order` (45), targets drafted by the lab, had 0 accepted. Their policy allowed only `len`, `list`, `result.append`, while hints and the reference need a set; candidates were refused (`candidate_rejected_by_policy`) or equal in speed (`dense_duplicates` below ratio 1.10). The proposal verifier checks that the baseline passes the policy, not that a faster solution is expressible. Fixed in 4.96.
- Finding B: the eight first targets converged to 1-3 solutions each. 211 accepted in 24 h were only 18 distinct candidates, so the accepted counter overstates progress about tenfold (example: `first_repeat`, 39 attempts, 1 distinct candidate).
- Finding C: HTTP 429 in 95 ledger entries (first at 01:14 UTC on 12-13; 46 of 78 experiments in 06-09 UTC; none in 09-12; 23 of 28 in 15-16). 43 of them were recorded as `candidate_rejected_by_policy`. Cause unconfirmed (shared key limits across three repositories or a daily model quota).
- Finding D (preliminary): on solvable targets `crossover` 42/49 accepted, `legacy` (control) 9/14, `minimal` 6/7, `refine_parent` 5/6. Samples are small (LAB-META-02 needs at least 20 per strategy).
- Finding E: `workflow-logs` cursor was 2026-12-11T11:28Z on 12-13; the archiver goes oldest first, 200 logs per pass, slower than generation. Logs of 12-12/13 are not yet archived (GitHub keeps them 90 days).
- Finding F: ledger gaps of 4.1 h (12-12 09:38-13:43), 2.1 h (17:27-19:31), 3.4 h (12-13 01:31-04:52), 1.2 h; part is backfill delay, part looks like real chain stops.

## Aether_Reverse (production test lane)

- 192 attempts of a 300 ceiling in the state file (NEXT.md still says 250). `test_validated` 88, `rolled_back` 81, `test_candidate_unverified` 8.
- All 81 records with features have E4 = rejected (effect 0.0002-0.05); 75 are on `src/analysis-source.ts`. No real product improvement.
- Last attempt recorded 2026-12-13 10:11 UTC; cause of the stop not established. Cycle about 4.4 min. `evolution_enabled=false`, D-6 untouched.

## Cognitive_Lab (ACE)

- 529 experiments since 2026-12-12 09:06 UTC, hash chain intact.
- Solve rate per 100 experiments: 54, 41, 38, 32, 26, 22 %.
- 43 % of budget failures (440 of 1023 in the last 130 experiments) used at most 3 oracle queries: search is limited by enumeration, not by information. Median oracle queries: 15 (budget) versus 264 (converged).
- Brier 0.22 to 0.16; the 0.6-0.8 bin is overconfident (0.74 predicted, 0.58 observed).
- Whether the drop is a regression or rising task difficulty is not established; difficulty is not recorded in the log.

## Corrections for day two

1. Make the two unsolvable targets solvable (done, 4.96).
2. Proposal verifier: require that a set-based reference solution passes the target policy and beats the baseline by at least 1.10x.
3. Count success by distinct candidate SHA in the ledger summary and planner.
4. Stop repeated runs on saturated targets after 3 accepted; move attempts to new solvable targets.
5. Record HTTP 429 separately from candidate failures; add backoff and key/model rotation.
6. Archive workflow logs newest first, with a higher per-pass limit, in all three repositories.
7. Production: diagnose the stop at 10:11 UTC; change target from `analysis-source.ts`; align the attempt ceiling. Gates unchanged.
8. ACE: record task difficulty; add search guidance when oracle queries are at most 3.
9. Check watchdog logs for the 12-13 01:31-04:52 gap once the archive has caught up.

## Limits of this audit

Times are reconstructed; causes of the 429 burst and of the production stop are not confirmed by logs; ACE difficulty is not recorded.
