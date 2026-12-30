# Unified KV capacity witness v3: PASS (2026-12-22)

## Setup and preregistered gate

Two RTX 2080 Ti SM75, same candidate ec08a3748547495141a5513f29b2ca36099eff4e041cfbde68d0afd7013cf2bf, one 524,288-cell F16 global KV pool and four logical slots; bounded SWA live fork enabled, QoS/draft/vision off, preemption explicitly disabled. No production changes. Native /completion receives explicit token IDs from apply-template and tokenize; grammar fixes JSON format and long padding but does not contain either expected audit code. Short smoke 198 tokens verified independent exact fields, padding, normal stop, and native token accounting. This is an artificial instrumented capacity witness, not general workload quality/equivalence or a speed benchmark.

## Actual proof

- A and B each consumed 409,567 input tokens; shared exact token prefix 327,658. Logical aggregate input 819,134 (1.562x the physical global capacity), ideal unique input cells 491,476.
- After B joined during native A prefill (task42 donor position8192), server logged safe=1 and exact live copy 327,658 to task56; native timings confirmed A prefilled 409,567 and B 81,909.
- At epoch 1797883045.1404817 both tasks active in native /slots: A position409608, processed409567, cached0; B position409568, processed81909, cached327658. 381 qualifying snapshots. A/B/A content events occurred at 3045.1936612, 3045.3358355, 3045.436752, then repeated. Global physical occupancy 491,518 at 3045.337627 in same bracket; maximum witnessed within bracket494,356, full run peak494,395, below524,288. Global KV debug excludes 8704 SWA cells. No allocator/preemption/replay marker, no input/output truncation. Both original task IDs released n_tokens411027, truncated0. 1461 native prediction count per branch; synthetic long padding deliberately inflated that count.
- Both independently retrieved shared WAVE-X417Z and distinct private ORBIT-A902K/DELTA-B731Q, exact grammar JSON and hold field, finished stop. No answer encoded in grammar. Both physical and semantic gates true, no problems, all transport errors null, ARM_EXIT0 and BENCH_EXIT0 at03:59:52.
- V1 and V2 failures remain in Paper. V1 unproven exact repetition (serial A SHA identical to concurrent A); V2 chat PEG grammar smoke rejection before long input. V3 uses a different instrumented workload and does not retroactively convert those failures to successes.

## Boundary and next step

This establishes coexistence of two long shared-prefix tasks using one physical global pool without preemption, not an increase in physical VRAM or the architectural single-request context limit. For this pair, sharing avoids 327,658 duplicate input cells (~40% logical input). Unrelated prefixes or larger private suffixes need capacity admission and cannot be assumed to fit. Four card/2+2 demand routing, arbitrary concurrent workloads, divergent adapters/media/draft, exact unconstrained token equivalence and production safety remain separate questions. A feasible serial baseline is not an impossible unshared concurrent speed comparison. Native per-branch TTFT here 661.98/904.18 s; both complete correctly; this deliberate long-output shape is not a service latency improvement measurement. Next structural work is prefix-aware admission accounting and rejection/fallback under actual headroom, not speculative enabling of overcommit.

Raw: glimmer-unified-qos-capacity-v3-concurrent.jsonl, glimmer-unified-qos-capacity-v3-run.log, glimmer-unified-qos-capacity-v3-989626-evidence.log. Dedicated units stopped, original production model/gateway active, spare cards idle.
