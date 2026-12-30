# Real card-count change: two → one RTX 2080 Ti

Stock same b13499 target INT4 with existing SM75 Q4_1 cache kernel, Q4_1 K and V throughout, 512K single slot. Source GPU2+3 layer split, stopped before target GPU3 alone; no production interruption. 4K and 106K synthetic ALPHA seed then changed BETA suffix, all eight request results exact/stop. Run finished 16:37:32, both arms inactive; timer stopped.

| Actual prompt | source cold wall s | source live cached/wall s | saved bytes/save s | source restore/read s + response s | single GPU restore s + response s | both restored cached |
|---:|---:|---:|---:|---:|---:|---:|
|4172|6.579|4162 / 2.595|96268576 / .184|.120+3.342|.118+3.490|3655|
|106423|115.706|106413 / 4.443|523310512 / 1.036|.610+5.633|.682+5.826|105906|

106K both correct answer & completion count75, 517 new tokens. Save+restore+response 7.544s vs cold115.706s, excludes target model startup; actual change in GPU count achieved. Saved data 68.67% smaller than matched F16 106K serialization 1670642640 bytes; different precision, cold timing Q4_1 slower on this trial, not numerical equivalence or broad quality guarantee. Same 507 extra new tokens vs live suggests serialization rollback, not physical layout mismatch.

425K Q4_1 test started 16:39:12, source2+3 -> target3 -> save from target -> disjoint GPU2 restore and changed GAMMA suffix. Three sequential models, scoped cleanup; no actual low-latency simultaneous migration yet. This is a proof of portable state between physical assignments, not novel native API or full elastic serving system. Public technical report draft after holdout, no external posting authorized yet.
