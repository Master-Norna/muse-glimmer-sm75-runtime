# Checkpoint-aware draft demand: coverage model (2026-12-21)
*This is a position-set model, not a GPU result or a proof of numerical equivalence.*

Problem: V3 only supports cold requests with checkpoint0 and no caching. Simply enabling checkpoints would save snapshots of incomplete draft states. To preserve the stock target checkpoint mechanism, compute draft KV for every potentially restored boundary c and final prompt boundary P. For all-SWA draft with pointwise KV projection, necessary positions for attention at c and rollback through R are [max(0,c-W-R),c). Add conservative margin G. Current W=2048, R=15 from draft block, G=64. Need actual runtime rollback allowance before using this bound. Union of these intervals is necessary for the abstract coverage model, not sufficient for model equivalence. Full target computation remains intact.

Pure deterministic simulation: 10,000 random prompt lengths, checkpoint boundaries and batch sizes; coverage at all boundaries passed. Cold-only predicted whole-batch skips exactly match V3 100352/397312 test activation counts. Illustrative regular checkpoint spacing (not actual llama.cpp checkpoint plan; some rows exceed max32 and are hypothetical sensitivity cases):

| prompt | spacing | whole 2048 batches skip | exact interval skip |
| --- | --- | ---: | ---: |
| 104258 | final only | 96.25% | 97.96% |
| 104258 | 8192 | 49.11% | 73.48% |
| 104258 | 4096 | 0% | 47.22% |
| 400258 | final only | 99.26% | 99.47% |
| 400258 | 8192 | 50.14% | 73.96% |
| 400258 | 4096 | 0% | 47.92% |
| either | <=2048 | 0% | 0% |

Why this matters: a whole-batch guard can become useless under frequent checkpoints even when exact row elision remains valuable. Do not force target batch boundaries around all required starts without measuring prefill effects. Prefer draft-side row slices or a dynamic demand-aware graph where feasible. Earliest implementation: instrument actual checkpoint positions, selected schedule, cache hit boundary, and draft position coverage in isolated stock run. Build an oracle using future-known checkpoint boundaries only as an upper bound, not algorithm claimed live. Then derive conservative preplanned checkpoints from message spans/end offsets; any unexpected checkpoint must fall back, never silently serialize invalid draft state. State validity must include physical SWA ring and rollback padding, layout, absolute positions, target state, and selector internals. Reset draft state when gap begins/ends only with explicit proof of correctness; preserved snapshots stay immutable. For unknown checkpoints, alternative is keep bounded recent target features and lazily project at checkpoint creation (transport still costs, thus compare to V4). Another alternative is explicitly mark target-only checkpoint and suppress speculative generation until a draft window is reconstructed; never treat target hit as draft hit.

Prior art (not novelty): NVIDIA TensorRT-LLM official speculative decoding docs report target/draft KV pool reuse plus recompute-tail tradeoffs; DFly2 explains target KV cache lacks target hidden features; DeepInfer bounded replay reconstructs short state with model-specific assumptions.
- https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/features/speculative-decoding.md
- https://arxiv.org/abs/2611.34776
- https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md
- pinned llama.cpp server-context checkpoint boundaries: https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-context.cpp#L4398

Gate: instrument actual trace → oracle row reduction and measured residual cost → actual safe candidate, with repeated changed suffix and rewind+warm correctness. Reject if oracle gain too small or required fallback frequency erases gain. Not production-ready.
