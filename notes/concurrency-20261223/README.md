# Production concurrency diagnosis and canary plan — 2026-12-23

User reported extremely slow actual multi-agent tasks. Read-only production
telemetry only; no prompt/response bodies collected, no synthetic requests,
no GPU interruption. Private host model/gateway remained active.

## Measured production evidence (08:15-08:18 CST)

Gateway: 3 active / 3 waiting, 4 max active, 501,773 of 524,288 context
tokens reserved; 668 accepted, 0 rejected at first observation. Reservation
includes max output and safety margin, not necessarily physical resident KV.
Current memory used (MiB/card): 9785, 7517, 8021, 8073 of 22528 each.
Available host memory: 106,885 MiB, swap disabled. Disk free ~1.4 TiB.
Service is not GPU-memory-full; the configured pool is the limiting resource.

Past 12 hours, 366 complete timing pairs:
- new prompt tokens median 52,615; prompt time median 70.47s
- generation time median 63.16s; decode rate median 8.88 tok/s, min 0.49
- 77 <=1024 new prompt tokens: median decode rate 15.34 tok/s, median prompt 2.78s
- 207 >=32000 new prompt tokens: median new prompt 105,594, median prefill
  142.92s, median decode 3.09 tok/s, median generation 122.68s
- 113 below 2 tok/s, median 1.28; median decode duration 266.92s
- sum prompt 33,593.1 s; sum generation 75,073.4 s. These are request sums
  not elapsed machine time; individual categories overlap.
- six allocator warnings and six explicit purges totaling 782,680 logical
  cached tokens (max 150,459); no automatic GPU preemptions on metrics.
  The purge sum is not proven recomputation; a later request may not reuse it.
  71 bounded_fork log matches, not necessarily unique successful forks.
- cumulative counters (not same 12h interval) 24,010,231 evaluated prompt
  tokens, 37,960,257 cached; disk cache saves/loads zero (disabled).
- Current generation on two unrelated long histories, both active throughout
  four read-only slot samples 15s apart: progressed 17 output tokens each in
  45.0445s (0.377 tok/s), while third prefilled 34,782 rows (772 tok/s).
  The prefill progresses ~2046 rows per generation step. This validates
  that the concurrent slowdown is interleaving big prefill chunks, not just
  a low standalone model throughput. Actual example earlier 95,900 new
  tokens / 225 generated with 239.8s generation = 0.93 tok/s.
- The screenshot's 9+ hour agent wall includes tools and orchestrator waits;
  we cannot attribute the whole duration to inference.

## Cause and avoid a vendor- or length-specific patch

The exact pinned production overlays applied to the b13499 source
(79513e8fbb9d1d668b5d5f085789576aa077b061) guard mixed QOS on a long prefill
and a <=2048-total-token prompt or generation. A 100K-history task with
only 100 uncached new tokens is not short to that guard. Moreover a
generating long history never sets short_generation. Multiple long Agent
sessions therefore use the unbounded existing prompt batching path. The
observed chunk/step evidence is consistent with that guard. It does not
establish all slow requests are due to the guard.

The structural remedy is the decode-first, bounded aggregate prefill
iteration budget ([Sarathi-Serve](https://arxiv.org/abs/2403.02310),
[vLLM adaptive chunked prefill](https://docs.vllm.ai/en/latest/configuration/optimization/)).
Classify actual decode work, not total session length. Initially use fixed
64/128/256-row ablation and only then choose time-adaptive policy from
measured batch durations. The new opt-in overlay is narrow: actual decode
rows, one pending prompt selected using existing commit-based age/identity,
single aggregate budget, all existing exact-text, vision and allocator
guards preserved, native pure prefill and decode unchanged. It also handles
medium total lengths on mixed iterations. The overlay git apply --check
passes against exact 3 production overlays; not a correctness result.
Current budget flag must coexist with unified mixed QoS flag. Existing
fallback for unsupported/multimedia remains; preserve actual vision.

CPU simulation of ideal linear cost fitted to the 45s live sample:
with 2 ongoing 1000-token decoders and 100K new prompt, fixed 128 lowers
max modeled gap 2.65s -> 0.234s; overall modeled makespan unchanged 200.84s
but cold first token moves 129.59 -> 185.47s. 64 gives 0.153s gap and
153.02s old-decode completion vs 200.84s, but raises whole makespan 216.32s.
Not a GPU speedup or actual workload replay. 10,000 independent synthetic
grant-bound checks pass, not execution of native C++.

## Capacity and cache work (separate ablations, not bundled blind)

The 512K budget was sized for a conservative proof, not actual concurrent
load. Glimmer has 13 global layers, GQA2x128 F16 K/V, ~13 KiB per global
row. Going 512K -> 1M aggregate adds ~6.5 GiB across four GPUs; worst
4 global layers on a card adds ~2 GiB, vs >12 GiB free/card currently.
Actual graph workspace, cache layout and startup must still be verified.
Make an isolated 1M aggregate test first, retain existing 512K advertised
per-request limit, 4 slots, vision exclusive. Do NOT advertise 1M per
request without acceptance. Gateway should distinguish per-request CTX from
aggregate POOL, capacity=POOL, vision weight=POOL, counters expose both.
No context truncation/quantization. Larger capacity reduces admission
blocking but can add long concurrent work; evaluate with budget controller.

Current host prompt cache is disabled --cache-ram 0. Reuse native
[llama.cpp RAM and idle-slot cache](https://github.com/ggml-org/llama.cpp/blob/b13499/tools/server/README.md)
with bounded 16 GiB (then 32 GiB only after memory/copy cost measurements),
no disk persistence. As source try_clear_idle_slots purges idle state
on allocation pressure, this can avoid cold reprocessing when a session
returns. RAM data is still sensitive and must remain resident on the host;
no private trace export, no persistent files. Measure actual save/load
latency, cache hit counts, host available memory, and other concurrent
workload effects. Prior isolated 425K save/restore demonstrated useful
state reuse, but is not a measurement for this RAM cache configuration.

## Next steps and stop gates

1. Independent CPU SM75 build submitted as fc-01MAG4AAGMWS9V75EGM6GM3XD3
   (no GPU allocation, bounded 1500s). Wait and verify exact hash, pin and
   library output, never auto deploy or stop currently active tasks.
2. Isolated canary only during an approved idle window: matched old
   512K text+vision vs budget64/128/256 with same cache, starting with
   synthetic ~32K history; use bench_concurrency_canary.py, two warm long
   decoders then inject unrelated cold prompt. Compare full elapsed time,
   per-stream gaps, timing and exact output; repeat on 100K. Then isolate
   larger aggregate and host RAM cache. Cache test uses six distinct
   sessions with no forced IDs so four slots must cycle. Verify actual
   cache_n / prompt_n, and repeat with altered prefix, cancel, image
   exclusive, cold/warm, rollback. Reuse earlier exact retrieval/tool/
   image acceptance in addition to grammar-controlled timing.
3. Accept only if max/p95 decode interruption drops substantially without
   disproportionate cold-makespan/throughput loss, correctness holds, no
   long-prefill starvation, capacity never violates constraints. If fixed
   budget creates harmful loss, try bounded adaptive budget measured from
   processing time. If host restoration spikes, keep RAM cache off or tune
   admission. If larger pool creates concurrency slowdown, limit active
   compute jobs separately from queued requests and preserve real multi-lane
   use. No DFlash until these primary issues are addressed.

Current production unchanged. This is targeted practical recovery of
the actual mixed long-history workload, not a new originality claim.

## CPU build result (2026-12-23 08:35 CST)

Modal job completed successfully. Verified the pinned source commit,
SM75 architecture, both actual binary SHA256 values and new patch SHA256
against the returned manifest and the independent volume directory.
The following are build evidence, not performance or correctness evidence:

- pin: 79513e8fbb9d1d668b5d5f085789576aa077b061
- libllama.so.1.2.0: e573c59b49d8d09b67fe7e9c1a7a51c5cfe299cc7e8128796c9c5fca2bb780fc
- libllama-server-impl.so: 1875c2c771da44d7e67f2e89fa71b207d83dedc939fb5629e9a1d41bd2e5519e
- decode-prefill-budget-overlay.patch: d9e15679b102b1486f804aaf3cf0a3ae4526ba5cb0e2a67cf98a16e37e1e4adb

Live status at the check: 2 active, 7 waiting, 380724 reserved tokens.
No GPU job was started and no production deployment or configuration
change was made. Keep the canary pending a confirmed maintenance window.

