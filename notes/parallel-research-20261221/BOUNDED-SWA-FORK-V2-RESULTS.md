# Bounded SWA exact live prefix donation (2026-12-21)

Spare GPU2/3 only. Same model, b13499 server impl with opt-in guard, Q4_1 K/V, unified 131072 aggregate, 2 slots, no draft/vision, same allocated device MiB 8241+8581 both arms. V1 501 before request due missing slot-save-path; V2 added private slot-save-path and corrected native next_token array query. No source changes between V1 and V2. Matched synthetic cold workload, temperatures, seeds, explicit slots, 0.8s second arrival. 24192 tokens per branch, exact three early/middle/tail codes, divergent suffix 4529 tokens (>2048 SWA). Two pairs opposite slots.

| pair | off makespan s | on makespan s | on receiver cache | off receiver wall s | on receiver wall s |
|---|---:|---:|---:|---:|---:|
| P1 | 49.665 | 30.519 | 19663 | 48.851 | 29.706 |
| P2 | 49.523 | 30.340 | 19663 | 48.287 | 29.529 |

Mean makespan reduction 38.64%. Receiver avoids 19663/24192 = 81.28% of its prompt work; aggregate pair skips 40.64% of prompt tokens. Not a universal 1.63x inference speedup. Native journal: exact split safe=1, min15055 max19662 end19663, same result with reverse slots, copy from live current donor. Allocator purged positions [17616,20173] of sequence0 after sharing (both pairs), evidence reclaim occurred, not proof all multi-owner cells reclaimed correctly for arbitrary load. Both OFF and ON late-start arms observed n_decoded=3 before second dispatch; no cache hit/no donation, makespan75.440→76.081 s (no benefit); no explicit safe=0, scheduler did not propose old donor. Cannot claim guard itself exercised rejection. All12 answers exact stop, all6 corresponding answer hashes match; only 2/6 reasoning hashes equal (P1 A, P2 B); output counts and reasoning vary. No deployment.

Next test four simultaneous branches of uneven lengths, both arms 131072 aggregate, with opposite arrival direction, erase three owners then replay survivor D with changed suffix. Compare actual donation, purge evidence, exact retrieval, no truncation, cache reuse. If success, larger context and more adversarial early/late arrivals. Do not relax guards to force sharing.
