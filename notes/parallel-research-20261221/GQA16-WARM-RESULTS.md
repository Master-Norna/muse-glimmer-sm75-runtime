# SM75 GQA16 and warm DFlash2 — 2026-12-21
Spare 2x RTX2080 Ti (GPU2/3); production GPU0/1 untouched. Pinned b13499. Synthetic data only.

## GQA16 operator
Single GPU2 F16, q=1, 2KV heads and ratio16, head128, mask; same patched binary with opt-in absent/enabled. CPU reference off/on each 3/3, smoke 1/1, actual opt-in trace. Three timing repeats per arm, alternating order, trace off.

| KV | off median us | on median us | reduction |
|---:|---:|---:|---:|
|2048|16.33|15.55|4.8%|
|32768|80.77|80.54|0.3%|
|131072|272.84|255.95|6.2%|
|409600|819.82|749.98|8.5%|

2K variance overlaps, 32K practically flat. 400K all three paired runs improve. Operator only; 13 global layers times 70us suggests about 0.9ms/token if the exact path is selected throughout, neither a measured model speedup nor a bound. No DRAM traffic measurement. No production deployment.

## Warm DFlash2 control
Same dual F16/no vision/single 512K slot, 104413 prompt tokens; cold seed then three changed suffixes, each cached104294/new119 tokens in both arms. Stock no-draft vs matched DFlash2 max15, opt-in tail absent. All 8 expected synthetic answers exactly matched, stop, no truncation; 3/4 matched response pairs have different reasoning hashes (one identical), completion counts 204–206. Do not infer general quality or bitwise identity.

| | no draft | DFlash2 |
|---|---:|---:|
|cold TTFT s|97.043|131.016|
|cold wall s|104.908|134.017|
|warm median TTFT s|0.843|0.831|
|warm median wall s|8.711|3.580|
|warm maximum SSE span gap s|0.273|0.117|

Warm wall 2.43x, 59% lower; synthetic repetitive CSV may favor drafting, so test non-repetitive tasks. Cold penalty 29.11s; using observed warm median saving 5.13s gives about six warm turns to amortize cold penalty, not a policy threshold. Actual co-warm target/draft only, not target-warm draft-cold. Acceptance 176/420 cold, 176/405,178/375,177/390 warm. Next tests: cold-tail guard diagnostic, non-repetitive code/tool/prose and stale draft case. V1 tail trial was invalid because no guard activation; V2 guard diagnostics only, no relaxation. V2 artifact SHA verified remotely; 8K isolated diagnostic launched with independent cleanup timer.

No production configuration changes.
