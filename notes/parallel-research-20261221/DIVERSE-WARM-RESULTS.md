# Diverse warm workload, 2026-12-21
Two spare 2080 Ti, one 512K F16 slot, same 104K synthetic prefix, stock implementation with opt-in absent, no vision, cache-ram0 and ctx-checkpoints0. Reversed arm order: draft then native. Finished 13:44:11, arms stopped and spare released. Production unchanged.

| task | cached both | native wall s | draft wall s | outcome |
|---|---:|---:|---:|---|
|seed|0|102.378|131.864|exact both|
|Python trace|104284|14.079|6.178|exact both|
|dependencies|104284|20.560|12.025|both length cap 512; no answer|
|invoice|0|122.618|135.801|exact both|
|SQL|104284|11.621|4.340|exact both|
|review|104284|20.596|11.726|both length cap 512; no answer|
|tool plan|0|120.121|132.874|same paths & audit value; wrong audit_key field both|

All seven paired final answer hashes match, including two empty answers; reasoning differs on four paired tasks. Not universal fidelity. Four exact per arm, two incomplete, one schema mismatch. Warm successful Python/SQL speedup 2.28x and 2.68x. Two unfinished warm tasks are not completed-task speedups. Four warm requests wall total 66.86→34.27s, three cold total 345.12→400.54s. Whole seven-request sequence native 411.97 vs draft434.81s (+5.5%); real practical downside from cold misses outweighs warm gains.
Both 512-token capped requests followed by zero cache at next suffix replacement, on both arms; actual prompt >104K, same intended prefix; release logs truncated=0 refers to context, not output limit. No causation inferred yet. Source explains full recomputation if SWA cache data cannot support rollback, with context checkpoints as fallback. Source default n_ctx_checkpoints=32, checkpoint_min_step8192; production cmdline does not explicitly set --ctx-checkpoints, --checkpoint-min-step, --cache-ram or --swa-full, so cannot equate checkpoint-disabled experiment to production. Checkpoint32 vs zero follow-up queued behind DFlash V3. Same seed and history, replay after 128/512/1024 output limits, require actual cached counts, output outcomes, checkpoint creation/restoration and full reprocess trace; no production changes. Checkpoint test uses stock no-draft and verbose isolated synthetic logs only.
Sources: https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-context.cpp#L4186
https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/common.h#L617
V3 diagnostic artifact SHA checked both ends, version and ldd, full six-request comparison launched 13:57 with independent timer.
