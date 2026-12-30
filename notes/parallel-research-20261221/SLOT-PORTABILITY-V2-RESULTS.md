# Native slot portability V2 (2×2080 Ti, 2026-12-21)
Stock b13499 F16 main only, 512K one slot, checkpoint32, no cache RAM; synthetic ALPHA then BETA suffix. Source 2,3; stop, restart with reversed CUDA_VISIBLE_DEVICES=3,2, restore same saved data. Both arms completed 16:14:25, 12/12 exact stop retrievals. Not true cross-pair nor concurrent/live transfer.

| Prompt tokens | Cold wall s | Live cached | Live wall s | Saved bytes | Save s | Same proc restore s + answer wall s | Reversed restore s + answer wall s | Restored cached both |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|4172|6.533|4162|2.592|307734688|0.521|0.340+3.363|0.361+3.485|3655|
|106423|103.228|106413|3.669|1670642640|2.960|2.019+4.852|1.961+4.870|105906|
|425173|789.109|425163|6.008|5918969296|10.452|7.131+8.471|7.106+8.240|424656|

At 425173 prompt: 99.878% cached, 517 new tokens and 507 more recalculated than live (same observed 507 across three shapes). Save + reversed restore + response =25.798s, vs 789.109s cold (30.6× for this workload; excludes model startup, unchanged base model already resident would be required for transfer policy). Source and target answer hashes and completion counts match at each size. 425K checkpoint-inclusive cache file 5.51GiB, save/restore effective throughput ~566/833 MB/s. Same-process also loses 507 tokens, so this is not evidence of cross-device loss; fixed near-tail rollback likely, inspect source to locate cause. Original V1 gate was too strict. Not evidence of identical logits or general portability across different models/configurations. No production cache, services or prompts accessed.

Physical topology test next when suitable maintenance authorized: 2 independent replicas or four-card prefill then two-card decode, compare slot file compatibility across actual layer mapping, save/restore time with NUMA placement and memory, and concurrent model occupancy. Compare actual end-to-end with cold and live reuse, include waiting/serialization, model-load time, cache eviction/admission. Never duplicate on same spare cards during V5. This mechanism is stock slot save/restore; novelty would be placement/scheduling strategy, not serialization itself.
