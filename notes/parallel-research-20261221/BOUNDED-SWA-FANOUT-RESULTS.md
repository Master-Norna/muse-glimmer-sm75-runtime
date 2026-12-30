# Bounded SWA four-way live fanout (2026-12-21)
Same b13499 patched binary, opt-in off/on, Q4_1 K/V, two spare 2080 Ti, 131072 unified aggregate context, 4 slots. No draft or vision. Synthetic three-code retrieval; reverse arrival order. All branches independently produce answer before deleting three owners, including original donor in F1; surviving D replays with changed suffix.

| Group | Cold prompt lengths A/B/C/D | Off makespan (s) | On makespan (s) | Off/On aggregate cached | Off/On D replay cached |
|---|---|---:|---:|---:|---:|
| F1 (A first) | 20292/24192/28692/31692 | 121.508 | 53.989 | 0/58989 | 31685/31685 |
| F2 (D first) | same | 117.320 | 52.862 | 0/58989 | 31175/31175 |

55.3% lower mean group completion time; 56.25% fewer fresh prompt tokens (58989 of 104868). All 20 requests exact answer, stop, no truncation; all 10 paired answer hashes match, only 4/10 paired reasoning/count hashes match (not numerical equivalence). For F1 D after deleting original donor and other owners the replay cache was unchanged relative to control. F2 retained D as original donor; unchanged replay cache too. Replay wall 5.940→6.403 and 6.993→7.213 sec, no demonstrated replay speed benefit. Six explicit safe fork events at 19663 and reclaim logs after sharing; this tests fanout and owner deletion, not all interleavings. Equal allocated context budget, no proof of actual peak allocation reduction; baseline uses same patched binary with opt-in off. Production untouched. Completed 20:34:35, exit 0, all isolated services inactive, own timer stopped by collection.

Next: longer 100K common prefix and four divergent branches with an aggregate 512K budget large enough for the no-sharing arm.
