# 425K physical card-count and disjoint-device migration (2026-12-21)

Same official INT4 Q4_K GGUF, custom verified SM75 Q4_1 CUDA variant, Q4_1 K and V, 512K context, no draft/vision, checkpoint32, cache RAM0. Sequential source GPU2+3 layer split, stop source, target GPU3 single, then save target state, stop target, restore on physical GPU2 single (disjoint from target). Loopback isolated ports, production GPU0/1 unchanged. Finished 16:54:03 BENCH_EXIT0, all three arms inactive, cleanup timer stopped.

| Case | Prompt tokens | Cached | Response wall s | Save/restore wall s |
|---|---:|---:|---:|---:|
| dual cold ALPHA |425173|0|765.905|—|
| dual live BETA |425173|425163|10.708|save ALPHA 3.364|
| dual erase/restore BETA|425173|424656|12.652|restore 2.614|
| GPU3 single restored BETA|425173|424656|12.943|restore 2.798|
| GPU2 disjoint single restored GAMMA|425173|424656|12.142|save GPU3 BETA 3.942 + restore 2.794|

All five request answers exact and stop, no truncation; target BETA hash same as live/restored source, 75 generated; disjoint GAMMA exact changed suffix, 75 generated. Both snapshots 1,854,410,512 bytes (1.727 GiB), versus F16 5,918,969,296 bytes; 68.67% smaller snapshot. Actual cached 424656 (99.8784%) and 517 new tokens; same 507 extra reprocessed versus in-process live, as at 4K/106K. Dual→single save+restore+answer 19.105s vs cold 765.905s (40.1× avoided recomputation, 97.5% reduced, EXCLUDES process start/model load/reconfiguration and any waiting). GPU3→GPU2 save+restore+answer 18.878s. Single measured decode 8.88/9.27 token/s at this long shape, dual restored 9.05 token/s; F16 dual prior ~19 token/s, not matched speed measurement across precision, so Q4_1 is a capacity/transfer tradeoff and not necessarily performance gain. Actual physical pair size and distinct single-device layout verified, **not simultaneous live migration or 4→2**, no claim full service improves 40×. Broad task quality and alternate model/precision not tested.

Next: real placement strategy must include model startup and wait, not just serialization and inference. V5 early rewind holdout started 16:57:29; isolated tests use two seeds and changed branch, compare actual restored cache boundary and trajectory. Split-KV upstream build compiled sources but link failed due CPU-only libcuda driver stub absent; exact undefined refs cuMemRelease/cuDeviceGetAttribute/etc. Resubmitted with known link-only stub and -rpath-link, not shipped in artifact; includes rebuilt libmtmd.
