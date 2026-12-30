# Four-card F16 bounded SWA fork matched trace, 2026-12-21/22

Four RTX 2080 Ti, same official INT4 Muse Glimmer 1.5 30B, same binary, 512K aggregate F16 KV, 2 slots, equal layer split across 4 GPUs, no draft; stable tool rule and identical 15 pairs (30 responses per arm). A=disabled; B=enabled. No production config changes.

| Metric | A | B |
|---|---:|---:|
| Exact responses | 30/30 | 30/30 |
| Sum of 15 pair makespans (s) | 562.776 | 329.361 |
| Cache hit tokens | 2088191 | 2337289 |

| Pair | A seconds | B seconds | A cached | B cached |
|---|---:|---:|---:|---:|
| cold | 127.681 | 55.269 | 0 | 83502 |
| warm1 | 19.956 | 18.941 | 173710 | 173710 |
| warm2 | 19.308 | 17.847 | 173732 | 173732 |
| arithmetic | 14.122 | 13.878 | 173730 | 173730 |
| python_trace | 14.602 | 14.366 | 173731 | 173731 |
| sql_trace | 13.337 | 12.874 | 173794 | 173794 |
| graph | 15.266 | 14.633 | 173812 | 173812 |
| string_parse | 11.959 | 11.169 | 173816 | 173816 |
| regex_trace | 14.063 | 13.698 | 173814 | 173814 |
| lookup_cross | 10.781 | 10.971 | 173812 | 173812 |
| tool2 | 12.338 | 12.177 | 173810 | 173810 |
| unicode | 10.190 | 9.973 | 173808 | 173808 |
| conditional | 13.840 | 13.715 | 173806 | 173806 |
| rewind | 129.219 | 52.367 | 1408 | 84206 |
| replay | 136.116 | 57.483 | 1408 | 84206 |

Exact answer SHA matches 26/30; reasoning SHA matches 20/30. Both arms contain 27 stop and 3 tool_calls. Do not claim token equivalence.

562.776 -> 329.361s (41.48% saved, 1.71x); cold, rewind and replay account for most of the difference. Prior 2-GPU ABBA same trace fork arms 490.067 and 496.544s; four-card fork observed 32.8–33.7% faster, separate sessions and only one A/B pair on four GPUs, not a randomized topology estimate. No universal speedup or quality claims.

Full experiment ARM_BEGIN->ARM_DONE 583s and 351s respectively. Original glimmer-model and gateway restored, synthetic READY exact and finish stop, RESTORE_OK 00:08:09 +08. Experiment service and timer inactive; spare cards idle.
