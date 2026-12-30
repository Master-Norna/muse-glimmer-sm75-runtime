# Stable tool-rule ABBA control: F16 live prefix sharing (2026-12-21)

## Design
Same two spare RTX 2080 Ti, same official INT4 Muse Glimmer 1.5 weights, F16 KV cache, 524288 unified aggregate context and identical 2-slot combined-guards V1 library as 150-response sweep. No draft. ABBA order F16 / F16 + live bounded SWA fork / F16 + fork / F16 controls for time drift. Same fixed-seed 15 pairs per run, no changed scoring. Added only a stable system instruction to invoke record_result when expressly requested; retained identical auto tool schema for every question. This is a new condition, not a correction retrospectively applied to the first experiment. All 120 responses completed; BENCH_EXIT 0 at 23:17:53; production intact and own cleanup timer stopped at collection.

## Results
| Arm | Exact/30 | Full s | Trace s | Cold pair s | 12 warm pairs sum s | Rewind s | Replay s | Cached token sum | Answer hashes equal F16A | Reason hashes equal F16A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| f16a | 30/30 | 838.80 | 821.25 | 204.29 | 163.59 | 219.68 | 231.19 | 2,088,191 | 30/30 | 30/30 |
| f16forka | 30/30 | 506.78 | 490.07 | 105.47 | 158.57 | 108.87 | 114.58 | 2,337,289 | 30/30 | 24/30 |
| f16forkb | 30/30 | 513.44 | 496.54 | 109.24 | 156.45 | 111.66 | 116.61 | 2,337,289 | 30/30 | 18/30 |
| f16b | 30/30 | 898.27 | 881.40 | 236.25 | 165.32 | 236.19 | 240.73 | 2,088,191 | 30/30 | 19/30 |

Combined full seconds: 1737.065 -> 1020.215, 41.27% reduction (1.70x). Pairing in ABBA order: A vs B1 39.58%, A2 vs B2 42.84%. These include model launch/shutdown; not TTFT. Both share arms reduce fresh rows by 249,098 (one recipient reuses 83,502 in cold plus 82,798 additional in each rewind/replay). Controls 0/1,408/1,408 aggregate cache for the three cases vs sharing 83,502/84,206/84,206.

All expected direct and tool answers exact under the existing type-sensitive scorer. None of the 57 off-task tool errors seen in the original five-arm condition were observed. Because the same test workload is repeated and has short verifiable outputs, this is a strong controlled safety/performance result for this specific trace, not general model quality or token-equivalence. Time variability between control A/B is notable, and the optimization wins in both directions. Longer independent-holdout and disjoint-prefix trials remain appropriate before any production rollout.

## Pair-level completion times, seconds
| Case | F16 A | Fork A | Fork B | F16 B |
|---|---:|---:|---:|---:|
| cold | 204.29 | 105.47 | 109.24 | 236.25 |
| warm1 | 19.07 | 18.84 | 18.09 | 19.63 |
| warm2 | 18.65 | 18.52 | 16.99 | 18.72 |
| arithmetic | 13.63 | 13.14 | 12.45 | 13.93 |
| python_trace | 14.16 | 13.75 | 14.38 | 14.13 |
| sql_trace | 12.89 | 12.80 | 12.83 | 13.23 |
| graph | 14.55 | 14.07 | 14.05 | 14.86 |
| string_parse | 11.17 | 10.51 | 10.49 | 10.99 |
| regex_trace | 12.65 | 13.19 | 13.01 | 13.50 |
| lookup_cross | 10.70 | 10.05 | 10.24 | 10.35 |
| tool2 | 12.02 | 11.40 | 11.47 | 12.56 |
| unicode | 10.10 | 9.35 | 9.45 | 9.94 |
| conditional | 13.99 | 12.94 | 12.99 | 13.47 |
| rewind | 219.68 | 108.87 | 111.66 | 236.19 |
| replay | 231.19 | 114.58 | 116.61 | 240.73 |

Raw four JSONL, run log and filtered synthetic journal accompany this note. No production rollout.
