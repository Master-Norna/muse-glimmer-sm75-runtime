# Unified QoS v0 combined SM75 build

- Pin: llama.cpp b13499, 79513e8fbb9d1d668b5d5f085789576aa077b061. Combined v1 baseline retains bounded exact SWA, DFlash checkpoint-window experiment, and two-slot legacy QoS unchanged when used by itself.
- CPU-only Modal function fc-01MACR8B4W3A9VR1RMAVB3011A (no GPU allocation), CUDA 12.8.1, CMake Release and SM75. Ninja linked llama-server-impl at 371/371. Optional prebuilt web UI checksum download produced a warning; it did not prevent linking this library target.
- Volume muse-glimmer-sm75-build, new directory /combined-guards-unified-qos-v0-b13499. Binary libllama-server-impl-combined-guards-unified-qos-v0-b13499.so SHA-256 ec08a3748547495141a5513f29b2ca36099eff4e041cfbde68d0afd7013cf2bf.
- Full patch SHA-256 39d8d95d757a2cc459c343727bda1e954d07647fed4cb286e752debf6cd72ca6, overlay SHA-256 2ebc7b9b9f6f2cfa752a481f90c123a56a250465e2af02c7e75986ccab771766; local apply/reverse and both local/remote hashes match. Local merged source SHA-256 2046385d36f02b5fec1a23289760a81b585186ec146fbe15538e8a1d484ab613.
- Opt-in LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS=1. Old LLAMA_EXPERIMENT_MIXED_QOS must be absent, not assigned 0; getenv regards any present value as set and combined load rejects both.
- Candidate advances fairness only from successful native prompt slices and falls back with less than two rows of room. The standalone CPU oracle checks scheduler decisions, not engine correctness; combined SM75 build does not establish model output, throughput, pressure/cancel behavior, or runtime compatibility.
- No binary was deployed; no production or prior staging changes. Retrieve the new file into a separate staging path and verify the SHA before any isolated test.
