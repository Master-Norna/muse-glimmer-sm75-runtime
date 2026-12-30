# Unified four-arm QoS + bounded SWA fork (2026-12-22)
Two spare RTX 2080 Ti, official INT4 Glimmer 30B, identical isolated CUDA binary ec08a3748547495141a5513f29b2ca36099eff4e041cfbde68d0afd7013cf2bf, 512K F16 unified KV and four text slots, no draft/vision. Same prompts, temperature 0, seed42, 12s delayed short D. A/B share a live prefix in shared1 and reversed shared2. Unrelated has no shared prefix; C and D distinct in all cases. Fixed order plain/shared/qos/both. 12 requests per arm.

| Group | plain makespan s | shared | qos | both | plain D TTFT s | shared | qos | both |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| shared1 |152.48|89.27|162.84|99.86|133.27|70.05|2.47|2.46|
| unrelated |130.44|129.78|138.79|138.34|111.77|111.23|2.35|2.33|
| shared2 |152.60|88.74|160.99|98.88|133.62|69.24|2.39|2.32|
| sum makespan |435.52|307.79|462.62|337.08| | | | |

**48/48 exact, all finish stop.** Shared recipient cached 51152 tokens each in both shared and both arms; no hits in unrelated or plain/qos. Two safe=1 copies in each sharing arm. QoS and both each 360 successful prompt commit epoch log entries, none in other arms. Example both: epoch10 short slot3 at pos0 and donor slot0 at 16530; epoch11 short slot3 at146 and independent long slot2 at0; epoch12 short at402 and donor0 at16594; epochs13/14 and beyond rotate long2/0 by successful commit. Second-long donor remains waiting without a prompt allocation until native exact fork at 51152, then resumes. This is positive evidence on this controlled case, not a formal fairness proof.

For shared groups combined makespan 305.08 -> 198.74 s (-34.9%) while short TTFT 133.27/133.62 -> 2.46/2.32s (54.2x/57.6x); pure sharing is faster on total (178.01s) but short waits 69–70s. Unrelated both TTFT 111.77 -> 2.33s (48.0x) with group makespan 130.44 -> 138.34 (+6.1%). Across all groups both 435.52 -> 337.08 (-22.6%). D first visible content plain 139.95/117.95/140.03 -> both 17.77/16.43/17.73s; distinguish first reasoning from first rendered answer. Absolute short-response completion 140.47/118.43/140.59 -> 20.05/18.62/20.10s. No claim universal speedup or token equivalence; one fixed-order trial per group, no genuine cancel, capacity pressure, arbitrary prompt or different model proof yet. Core tradeoff is selective latency vs throughput.

Experiment clean exit 01:30:53. Original model and gateway remain active; isolated services inactive, own timer stopped after the run. Next: adversarial cancel and donor-slot reuse, pressure, continuous short arrivals with fairness and long work progress, then evaluate adaptive quantum/gating rather than blind default.