# Combined guarded runtime: 150-response end-to-end trace (2026-12-21)

## Run condition
Two RTX 2080 Ti (GPU2/3 only), pinned Muse Glimmer 1.5 30B official INT4 weights, 524288 aggregate context, no draft. All dual arms use the same combined-guards-V1 server library (SHA256 027079fb31613fa70b0eb9e06d0f077baab65ea455f664f2e7563515b0d8c9ac); unchanged production GPU0/1. Q41 means Q4_1 KV cache; F16 means F16 KV. Each arm ran the same ordered 15 concurrent task pairs (30 scored responses) on 87K shared ledger/history, including cold, warm tool/JSON, mid-prefix rewrite and original replay. All 5 arms completed, BENCH_EXIT 0 at 22:27:45. All isolated model units inactive; own cleanup timer stopped after completion. Source/harness in this directory.

## Overall results
| Arm | Exact/30 | Full time s | Trace time s | Cold pair s | 12 warm pairs sum s | Rewind pair s | Replay pair s | Cached / input tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| f16 | 20/30 | 849.55 | 832.65 | 202.80 | 223.33 | 202.10 | 202.36 | 2,086,987/2,620,381 |
| q41 | 20/30 | 939.06 | 922.37 | 209.54 | 289.31 | 212.86 | 208.22 | 2,086,987/2,620,381 |
| f16fork | 18/30 | 505.70 | 489.96 | 91.73 | 206.32 | 92.73 | 96.63 | 2,336,042/2,620,381 |
| fork | 16/30 | 603.88 | 586.90 | 98.89 | 281.71 | 99.76 | 103.98 | 2,336,042/2,620,381 |
| migrate | 19/30 | 694.95 | 678.01 | 101.46 | 198.57 | 179.21 | 171.44 | 2,180,372/2,620,381 |

Full time includes initial launch/shutdown; trace includes task execution, state handoff, migration restart. These are completion times, not TTFT. Migrate saves each Q41 branch (~450 MB each, 1.2 s save each), starts two independent single-card replicas, restores each in ~0.62 s. The shared-cache arms get 83,459 reused tokens in the cold pair and 84,120 total reused on each rewind/replay pair; baseline rewind/replay and post-migration independent replicas get only 1,322. F16 fork avoids 249,055 additional rows across the three pairs. Low warm latency of migration does not compensate for lost sharing after history rewrites. F16 fork full time is 40.5% lower; it is a performance candidate only, not accuracy-cleared.

## Correctness and confounding
All 57 nonexact responses have finish=tool_calls on a request intended to answer directly (JSON). The test kept the same auto tool schema on every question but did not globally restrict when record_result should be called. Even both unoptimized baselines only scored 20/30. This does not establish equivalence: different branches/arms fail different questions and response/chain hashes differ. We preserve the first condition instead of changing the ongoing workload, then compare a separately labeled condition with a stable system instruction to call that tool only when explicitly requested. A token-for-token claim is not supported.

| Arm | Answer hash matches F16/30 | Both exact vs F16/30 | Reason hash matches F16/30 | Off-task tool positions |
|---|---:|---:|---:|---|
| f16 | 30 | 20 | 30 | conditional/A, conditional/B, graph/A, python_trace/A, python_trace/B, regex_trace/A, sql_trace/A, sql_trace/B, string_parse/A, warm1/B |
| q41 | 17 | 17 | 0 | arithmetic/A, arithmetic/B, conditional/A, conditional/B, graph/A, graph/B, python_trace/A, python_trace/B, sql_trace/A, sql_trace/B |
| f16fork | 23 | 17 | 14 | arithmetic/A, conditional/A, conditional/B, graph/A, python_trace/A, python_trace/B, regex_trace/A, sql_trace/A, sql_trace/B, string_parse/A, warm1/A, warm2/A |
| fork | 15 | 14 | 2 | arithmetic/A, arithmetic/B, conditional/A, conditional/B, graph/A, python_trace/A, python_trace/B, sql_trace/A, sql_trace/B, string_parse/B, unicode/B, warm1/A, warm1/B, warm2/A |
| migrate | 15 | 15 | 1 | arithmetic/A, arithmetic/B, conditional/A, conditional/B, graph/A, graph/B, python_trace/B, sql_trace/A, sql_trace/B, unicode/B, warm1/A |

## Per-pair results
| Case | F16 s | Q41 s | F16 fork s | Q41 fork s | Migrate s |
|---|---:|---:|---:|---:|---:|
| cold | 202.80 | 209.54 | 91.73 | 98.89 | 101.46 |
| warm1 | 23.63 | 27.19 | 15.61 | 23.63 | 15.45 |
| warm2 | 20.19 | 28.04 | 18.10 | 24.51 | 16.35 |
| arithmetic | 17.58 | 28.99 | 19.63 | 27.69 | 18.96 |
| python_trace | 23.84 | 31.51 | 23.51 | 31.79 | 19.93 |
| sql_trace | 21.04 | 31.32 | 21.51 | 22.99 | 20.94 |
| graph | 18.52 | 32.13 | 18.12 | 24.26 | 22.55 |
| string_parse | 19.83 | 19.02 | 18.40 | 26.67 | 15.21 |
| regex_trace | 20.51 | 16.42 | 18.79 | 14.74 | 10.88 |
| lookup_cross | 11.05 | 13.98 | 10.67 | 13.63 | 9.63 |
| tool2 | 12.57 | 17.69 | 12.24 | 16.75 | 10.79 |
| unicode | 13.46 | 19.09 | 9.36 | 25.59 | 16.99 |
| conditional | 21.09 | 23.92 | 20.38 | 29.47 | 20.90 |
| rewind | 202.10 | 212.86 | 92.73 | 99.76 | 179.21 |
| replay | 202.36 | 208.22 | 96.63 | 103.98 | 171.44 |

## Next decision
Rerun F16 and F16+fork with the stable tool-use rule (all arms unchanged otherwise, manually requested tool tasks still scored); if needed add per-request no-tool control as a separate condition, not retroactively repaired results. Check exact answers, categorical errors, task completion times, and repeat cold/rewrite/replay; only then choose a best combined configuration. No rollout.

Raw run log, five per-arm JSONL files and filtered journal accompany this report.
