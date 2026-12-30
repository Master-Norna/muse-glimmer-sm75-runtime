# Exact 400K cold comparison and target-feature tap ablation (2026-12-21, spare 2x2080 Ti)

All runs used official INT4 GGUF, F16 KV, single 512K slot, no vision, no checkpoints, cache_prompt:false. Synthetic input only. Production service remained active and spare GPUs cleared. One measurement per shape/arm; concurrent production activity, clock/thermal variation and ordering are confounds.

## V3 400,258 actual tokens, cache 0

| Arm | TTFT s | wall s | decode span s | completion tokens |
|---|---:|---:|---:|---:|
| no draft | 654.068 | 662.575 | 8.415 | 164 |
| V3 tail only | 761.039 | 763.626 | 2.554 | 155 |
| stock DFlash | 818.896 | 821.467 | 2.537 | 155 |

All exact answer, finish stop, no truncation. V3 tail vs stock same answer/reason hashes, acceptance 137/255. V3 removed 397,312 injected rows (194 batches), cold TTFT -57.86s (7.1%) relative stock, not relative native. V3 still +106.97s cold TTFT and +101.05s wall relative no draft. Native reasoning hash differs; one synthetic retrieval is not broad quality evidence. Do not enable cold DFlash globally.

## V4 tap suppression versus V4 tail-only, same guard and matched binary

| Actual prompt | Tail TTFT s | Taps TTFT s | Tail wall s | Taps wall s |
|---:|---:|---:|---:|---:|
| 8258 | 10.612 | 10.778 | 11.981 | 12.325 |
| 32258 | 27.125 | 26.851 | 28.708 | 28.374 |
| 104258 | 100.429 | 98.795 | 102.481 | 100.811 |

6/6 exact answer and stop, paired reasoning/answer hashes and output counts match. Acceptance differs at 8K (taps 141/255, tail 143/225); 32K and 104K match exactly. Therefore the tap variant fails strict trajectory-equivalence at 8K; investigate numerical/scheduling divergence before further rollout. Tail-only and tap suppression have matching skip positions. 104K has 1.63s incremental TTFT reduction (1.6%); 8K regression. The previous V3 on run was 108.58s at104K but cannot attribute inter-run variation to V4: only compare matched arms. Tap suppression is not sufficient evidence to explain the remaining 400K native gap; profile and repeat before considering deployment.

Next: use actual stock multi-turn checkpoint traces to determine conservative draft window demand. Existing guard prohibits checkpoints for a reason. Do not deploy either cold patch.
