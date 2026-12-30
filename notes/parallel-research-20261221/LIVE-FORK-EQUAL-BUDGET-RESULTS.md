# Live branch fork: equal physical GPU budget (2026-12-21)

## Configuration
Pinned stock b13499 + same Q41 CUDA library, official INT4 main, all-Q4_1 KV, 512K, one slot per instance, low reasoning, no vision/draft. GPU2 and GPU3 only, simultaneously resident as independent single-card processes or subsequently one dual-card layer-split process. Synthetic history 93,920 tokens (not estimated 106K). First cold seed answer exact, 154.239s; saved 93,984 token state, 471,056,224 B, 0.868s. Same snapshot restored before every matched comparison; two repetitions opposite order on single/replica arms. Long branch must parse as JSON array of exactly 24 identical requested strings, short branch exact key and suffix; short arrives ~0.8s after long. No restart within the replica test; dual control reloaded model before its timing; cold start excluded from pair wall. All 13 answers exact stop, corresponding answer/reason hashes and token counts (291 long, 65 short) match.

| repeat | arm | long wall s | short wall s (incl queue) | pair makespan s | source restore s | extra target restore s |
|---|---|---:|---:|---:|---:|---:|
| 1 | one single GPU/slot | 15.941 | 18.550 | 19.365 | .702 | 0 |
| 1 | two single GPU replicas | 15.898 | 5.166 | 15.903 | .665 | .688 |
| 1 | one dual GPU/slot | 16.146 | 18.772 | 19.587 | .674 | 0 |
| 2 | one single GPU/slot | 15.983 | 18.592 | 19.403 | .651 | 0 |
| 2 | two single GPU replicas | 15.942 | 5.132 | 15.946 | .658 | .695 |
| 2 | one dual GPU/slot | 16.119 | 18.734 | 19.544 | .691 | 0 |

Data shows replica fork reduces short completion 18.75→5.15s (72.5%) compared with dual one-slot control, long unchanged, makespan 19.57→15.92s (18.6%). Savings remain ~2.1s on first pair after conservatively adding 0.868 initial save + ~0.69 extra restore; common source restore time comparable and separate. If reused across future tasks, snapshot save amortizes. This is a small deterministic pair, no general QoS guarantee. Because one dual slot serializes by design, stronger comparison requires native dual-card two-slot concurrent batching and cache reuse. Also replica memory ~35.3GiB total vs smaller shared model, but both fit assigned cards. No new cold cost counted on target; snapshot avoids recomputation, not whole model throughput.

## Native dual two-slot compatibility counterexample
The two-slot control using 512K total, n_ctx_slot=262,144, kv_unified=false, restored the same 93,984-token snapshot into slot 0. It failed before requests with HTTP400 and journal exact `n_stream mismatch`; enough context and VRAM (GPU allocated 9851/10311 MiB); thus not evidence the two-slot scheduler is slower. Native state compatibility depends on KV stream layout as well as physical count. Retry with --kv-unified, then if necessary seed two-slot model directly and test native prefix sharing, compare actual cached tokens. The unified arm is queued behind boundary experiment. No production changes.

## Exact-prefix snapshot experiment
Pinned [server README](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/README.md#post-completion-given-a-prompt-it-returns-the-predicted-completion) supports `n_predict=0` evaluating prompt into cache, token-array prompt avoids implicit BOS. Native `/apply-template` and `/tokenize` provide actual LCP; test lengths against prior usage (93935 and 93920), then compute exact four-branch token prefix and evaluate without decoding; save separately to fork-prefix-exact.bin. Existing old snapshot after full seed answer restored 93,403 vs live 93,901, an extra ~500 token re-evaluation. Hypothesis: publish state at shared boundary rather than an arbitrary completed request, potentially avoid SWA rollback. Compare old vs exact prefix snapshot on second independent physical GPU, same branch tasks, actual cache count, restore/preparation/save times, exact answer, outcome hashes/length. Must not claim improvement until measured, and template token counts must match actual. Native API prior art, no world-first claim.

## Follow-up diagnostic 18:29
Pinned template/tokenizer returned full lengths 93935/93920, exact LCP 93901. Replaying the common prefix through native n_predict=0 reused 93403 tokens, evaluated 498 more in 1.269s (wall 1.375s), and reported tokens_predicted=1 despite predicted_ms=0.001 and journal release n_tokens=93901. The strict API accounting gate halted before saving. This is a discrepancy with documented zero outputs; not evidence of an extra token persisted. V2 logs content byte length and requires saved n_saved == LCP exactly; only then tests target restores. No file from failed attempt. V2 queued after unified-KV two-slot control.
