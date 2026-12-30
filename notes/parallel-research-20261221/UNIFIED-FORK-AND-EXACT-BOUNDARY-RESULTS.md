# Shared-window constraint and exact branch boundary (2026-12-21)

RTX 2080 Ti GPU2/3 exclusively; production untouched. Official Glimmer INT4 GGUF, pinned b13499, custom SM75 Q4_1 CUDA library, Q4_1 K/V, bounded SWA, no draft, no vision. Synthetic 93,920/93,935-token branches, temperature 0, fixed seed. Same snapshot as LIVE-FORK-EQUAL-BUDGET-RESULTS.md.

## Stronger dual-slot baseline

Unified KV allows restoring single-slot state into both slots; non-unified prior control refused with n_stream mismatch. Native journal shows n_ctx_slot=524288, kv_unified=true, and **prompt sharing between slots is disabled: not supported with a sliding window, it needs --swa-full**. Thus native sharing is unavailable in this bounded-SWA configuration, not evidence that all native cache sharing is impossible.

| two repeats | Short wall (s) | Long wall (s) | Pair makespan (s) | Min cached |
|---|---:|---:|---:|---:|
| dual unified, two restored | 8.154 / 8.088 | 21.030 / 21.047 | 21.039 / 21.052 | 93403 |
| dual unified, only slot0 restored | 136.799 / 136.868 | 147.095 / 147.149 | 147.099 / 147.153 | 0 |
| independent resident single GPUs (previous) | 5.166 / 5.132 | 15.898 / 15.942 | 15.903 / 15.946 | 93403 |

All 8 new outputs exact and stop. Long reasoning and predicted count differ across arms (288/291/292), so no token identity claim. Relative to both-restored unified dual, independent short ~36.6% faster, pair ~24.3% shorter; not a general model speedup. Both restored costs ~0.69-0.92 s each. Native one-hot is a mechanism control, not fair high-strength speed baseline. Different reserve sizes (512K unified total vs 2x512K independent) do not constrain 94K case but should be matched for 425K. Do not enable full SWA blindly: its theoretical memory is much larger. A bounded-SWA-aware explicit fork is an opportunity only if parent retains the complete window at the shared branch point; need reject older missing-window cases.

## Exact boundary instead of post-answer snapshot

Native rendering/tokenization of all four branches yielded LCP=93901. Prior v1 prefill-only API reported tokens_predicted=1 despite n_predict=0; v2 records content_bytes=3, predicted_ms=.001, release n_tokens=93901 and SAVE guard n_saved=93901, not zero sampled token semantics. Old snapshot 93984 tokens/471056224 bytes. Exact-prefix snapshot 93901 tokens/496281748 bytes, larger due to additional checkpoints. One-time prefill 1.355 s (498 new rows) + save .912 s, source restore .702 s if old state already persisted. Matched target restores 0.669/0.705 vs 0.722/0.687 s.

| branch | old wall | exact wall | old cached | exact cached | old new | exact new |
|---|---:|---:|---:|---:|---:|---:|
| SHORT1 | 5.181 | 3.907 | 93403 | 93901 | 517 | 19 |
| LONG2 | 16.933 | 15.423 | 93403 | 93901 | 532 | 34 |

All 4 exact answers, stop. Short answer and reason hash same; long answer same but reason hash and token count differ (291 vs 288). Prompt eval ~1.5 s -> ~0.24 s. Saves ~1.25 s prompt work per restore, so prep+save (~2.27 s) amortizes around two branches if source already loaded, three if initial restore needs counting; one branch not worth proactive re-materialization. Best is save at branch boundary while naturally evaluating shared history, not redoing it later.

## Next control
425K synthetic existing snapshot; same two resident single replicas each 512K vs dual unified 1M total, both fully restored before concurrent long/short pairs. No cold recomputation intended, cache count >=420K required. This matches aggregate capacity and device budget. Record exact output and differences; no production change.
