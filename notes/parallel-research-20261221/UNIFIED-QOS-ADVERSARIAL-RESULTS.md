# Unified QoS + SWA adversarial holdout measured results (2026-12-22)

Same compiled SM75 candidate and spare RTX 2080 Ti pair as FOURARM: 512K F16 unified four slots, both experimental flags, no draft/vision; fresh server per case. This is a matched correctness stress test, not a performance comparison. Each of the four socket resets required actual same task cancellation notification followed by actual release, idle state, then a different task ID in the same explicit slot without erasing it. All 5 case gates passed, 18/18 completed responses exact, all finish stop; four intentional cancellations excluded from answer denominator.

| Case | Cancelled task/slot | New task same slot | Split | Survivor cached | Replacement cached |
|---|---|---:|---:|---:|---:|
| donor before copy |8/0|37|54152|0|145|
| receiver before copy |16/1|36|54152|0|0|
| donor after copy |8/0|69|63152|63152|145|
| receiver after copy |17/1|69|63152|0|145|

Before-copy donor pos4242 (well before split) on both; after-copy donor pos65200 (copy already happened at63152). Survivor B correctly cold recomputes after donor before-copy cancellation, and correctly retains all 63152 cached tokens after cancellation and slot reuse after actual copy. Receiver cancellation preserves donor path. Same-slot replacement returns distinct expected answer; tiny template cache 145 is not donor-state contamination.

Rotation with two independent long tasks and 4 successive short requests in each of 2 lanes: 10/10 exact. Two long task IDs 7 and 11 have 539 committed prompt service events in overlap, max consecutive same long =1 (strict observed alternation). Short TTFT 1.54–3.83s, first visible content 18.35–20.33s, full request21.38–23.22s. Both long wall109.81/109.86s. This is observed bounded fairness for eligible tasks in one headroom workload; not a proof under admission or capacity pressure. No deliberate OOM, no hard SLO, no generalized post-cancel equivalence. Raw separate case logs and dedicated PID-specific native evidence included.

Run from 01:44:41 to 01:54:39, five case exits each 0, ADVERSARIAL_FINISHED BENCH_EXIT0. Original production model and gateway active; isolated unit inactive; timer stopped only after completion.