# 104K live bounded-SWA four-way fanout holdout (2026-12-21)
Same two spare 2080 Ti, unified aggregate 524288 context, 4 slots, official main INT4 model, Q4_1 K/V, no draft or vision. Identical patched b13499 server off/on. Both allocated GPU2 10955 MiB and GPU3 11411 MiB at readiness; capacity equal, not a dynamic peak memory measurement. Four different synthetic branches arrive 0.3 s apart, three hidden codes each; after all finish, erase A (original donor), B, C and replay D with changed suffix.

| Branch | Prompt tokens | Off wall (s) | On wall (s) | On cached tokens |
|---|---:|---:|---:|---:|
| A |104792|547.834|156.531|0|
| B |108692|568.981|156.487|104163|
| C |113192|659.634|158.622|104163|
| D |116192|662.675|156.791|104163|
| D replay |116201|9.104|9.129|116185|

Group makespan 663.617→159.256 s: 76.0% lower, 4.17x. Total cold prompts 442868, shared 312489 (70.56% fresh rows avoided), remaining130379. Original donor A removed, D owns retained shared state; D replay hit exactly116185 in both arms, no meaningful speed delta. All 10 answers exact, stop, no truncation; all 5 paired answer hashes identical, 2/5 reason/count identical (D and D replay). Three guard/copy logs exact 104163 at live boundary, min=95459 max=104162; later reclaim logs for B/C/D. One ordered long holdout, not repeated or general accuracy proof. Earlier shorter reverse-order results support mechanism. No production changes. Completed 21:12:36, exit0, both test services inactive, own timer stopped on collection.

The combined guarded CPU-only build separately succeeded: patches check/apply, SHA256 027079fb31613fa70b0eb9e06d0f077baab65ea455f664f2e7563515b0d8c9ac, 8594592 B. Full 150-response five-arm comparison launched after this experiment, not yet results.
