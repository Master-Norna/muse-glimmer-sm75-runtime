# Independent mixed-load SWA holdout (2026-12-22)
Two spare RTX 2080 Ti, same official weights, four slots, aggregate 512K F16 KV, same combined-guards binary. Streamed, deterministic synthetic request order with 0.8s spacing. Shared1 and shared2 reverse the arrival of A/B; unrelated uses distinct ledgers as a negative control. C and D have independent prefixes. No production changes.

| Group | Off makespan s | On makespan s | D TTFT off/on s | Recipient cached tokens |
|---|---:|---:|---:|---:|
| shared1 |262.65|143.25|252.21 / 132.59|85152|
| unrelated |218.88|218.86|209.14 / 209.57|0|
| shared2 |265.16|144.48|254.55 / 133.94|85152|

24/24 exact answers, all finish stop. A/B prompt lengths 86181 and 90181 in shared groups; independent C 37681 and D 406. Sum shared group makespans 527.81 -> 287.73s, 45.5% less (1.83x); group with no common prefix effectively unchanged, and no observed cache hits. Shared recipient avoided 85152 fresh tokens each time, 170304 total. Logs confirm safe=1, donor positions 76740..85151, actual/end=85152, two copies. Short task's first output improved in the shared groups as collateral benefit of eliminating duplicate compute; absolute TTFT still 133–134s, so SWA sharing alone does not solve QoS. Need not conflate first reasoning token (TTFT) with first visible answer content; both recorded.

Interpretation: sharing is selective and preserves correctness on this holdout, but the bottleneck for unrelated short tasks is head-of-line prefill scheduling. The existing mixed-QoS prototype deliberately excludes unified KV and only supports two slots; do not just remove those guards. Next examine state transition ordering, waiting-donor dependency, per-slot capacity and checkpoint behavior. Scheduling needs a bounded quantum for a short prompt across unified 4-slot batches without starving donors/invalidating a ready recipient. Compare plain; shared; QoS-only; both, with unrelated negative control and exact results. Also measure actual wait for a short request arriving mid-prefill, not just near start.

Ended 00:34:27 BENCH_EXIT 0; original model + gateway active and experiment timer stopped after own units inactive. No claim universal equivalence, one deterministic trial per condition.