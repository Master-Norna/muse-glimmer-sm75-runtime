# 最终双卡 / 四卡 × 原生 / 组合 2×2 对照

2026-12-22 13:08（北京时间）；四卡试验12:09–12:32、生产12:33恢复，双卡12:34:51–13:07:42完成，BENCH_EXIT 0。生产两张卡保持服务，实验 GPU2/3 已释放；生产服务配置未更换。

## 方法与原方案

四组均为同一官方 Muse Glimmer 1.5 30B Q4_K GGUF、llama.cpp b13499 / 79513e8、RTX 2080 Ti、F16 KV、524288 总物理上下文、4 槽、等份按层切分、low 推理、相同 CUDA 后端。无 DFlash、视觉投影、context shift 或自动抢占。原生使用未改 server/core；组合使用 bounded SWA live-slot 精确前缀共享 + unified mixed QoS + physical admission shadow（仅观测）。固定原生→组合顺序，15 对合成 Agent 轨迹、3 组4任务混合负载，原始请求和精确判据相同。不是当前单槽带视觉的生产配置，也不是随机化的大规模质量评测。

| 指标 | 双卡原生 | 双卡组合 | 四卡原生 | 四卡组合 |
|---|---:|---:|---:|---:|
| 15 对 Agent 轨迹合计 (s) | 743.091 | 407.616 | 523.953 | 295.832 |
| 3 组混合任务合计 (s) | 432.578 | 335.844 | 290.917 | 241.181 |
| 总 makespan (s) | 1175.669 | 743.460 | 814.870 | 537.013 |
| 冷前缀 (s) | 202.706 | 91.640 | 126.549 | 51.494 |
| 回退 (s) | 201.994 | 91.410 | 127.703 | 50.464 |
| 回放 (s) | 201.673 | 90.946 | 130.023 | 52.607 |
| 12 对热请求合计 (s) | 136.718 | 133.621 | 139.678 | 141.268 |
| 热请求解码中位 tok/s | 19.324 | 19.627 | 19.070 | 18.859 |
| 轨迹缓存命中 token 合计 | 2,098,135 | 2,348,197 | 2,098,135 | 2,348,197 |
| 共享组1 (s) | 151.952 | 98.719 | 102.650 | 71.561 |
| 无关组 (s) | 129.310 | 139.138 | 87.346 | 99.671 |
| 共享组2 (s) | 151.317 | 97.988 | 100.921 | 69.949 |
| 分配 GPU·秒 | 2351.339 | 1486.921 | 3259.479 | 2148.053 |
| 答案精确正确 | 42/42 | 42/42 | 42/42 | 42/42 |

## 短任务与正确性

| 配置 | 场景 | 首思考(s) | 首可见(s) | 自到达到完成(s) |
|---|---|---:|---:|---:|
| 双卡原生 | shared1 | 133.222 | 139.418 | 139.940 |
| 双卡原生 | unrelated | 110.991 | 116.821 | 117.297 |
| 双卡原生 | shared2 | 132.461 | 138.758 | 139.306 |
| 双卡组合 | shared1 | 2.332 | 17.285 | 19.707 |
| 双卡组合 | unrelated | 2.339 | 16.718 | 18.850 |
| 双卡组合 | shared2 | 2.367 | 17.428 | 19.710 |
| 四卡原生 | shared1 | 83.260 | 90.110 | 90.645 |
| 四卡原生 | unrelated | 68.422 | 74.803 | 75.333 |
| 四卡原生 | shared2 | 81.627 | 88.338 | 88.910 |
| 四卡组合 | shared1 | 2.019 | 18.998 | 21.584 |
| 四卡组合 | unrelated | 2.004 | 17.789 | 20.108 |
| 四卡组合 | shared2 | 1.819 | 18.337 | 20.973 |

同卡数原生/组合的对应答案 SHA 均 42/42 一致；思考 SHA 双卡26/42、四卡29/42 一致，不能声称逐 token 等价。两组组合日志均出现5次实际复制。双卡39条 fit、四卡42条 fit、无 deny；并非每个请求都有 admission 记录，也不是强制准入或安全性证明。没有日志中的截断标记。

双卡采样 982 次/卡：生产 GPU0/1 每次利用率均为0%，常驻显存14453/13291 MiB；实验 GPU2/3 的平均利用率约66.65%/74.63%，峰值12797/13573 MiB。采样不能证明全部时刻无 CPU/内存/IO 干扰。四卡测试暂停生产，双卡测试生产常驻；设备数对比有此限制。

## 结论及上线边界

- 同卡数软件收益：双卡省 36.76%，四卡省 34.10%。双卡组合比四卡原生省 8.76%，四卡组合相对双卡原生省 54.32%（2.19×）。四卡组合比双卡组合省 27.77% 总等待。
- 双卡组合热请求合计更短、解码中位略高；四卡组合冷前缀/回退/回放明显更快。两个拓扑的无关混合组比本拓扑原生分别慢约7.6%/14.1%，不能宣称所有请求提速。短请求首思考由约68–133秒降至约1.8–2.4秒，但首可见还需16.7–19秒。
- 分配 GPU·秒是卡数乘测试 makespan（不含加载、无需将其解释为实际电量/计费）。双卡组合1486.9、四卡组合2148.1；四卡组合多44.5%卡时，双卡组合少30.8%。若工作重心是热缓存单 Agent，双卡组合是资源效率优先候选；若共享多分支、长冷上下文的总等待优先，四卡组合胜出。两组独立双卡实例并发的整体结果不在本矩阵内。
- 现有线上为双卡512K单槽F16、mmproj、medium；此次四槽 F16 文本实验容量是合计512K。升级前必须做生产特性等价验收，不能默默丢掉视觉、把每槽当512K或把 shadow 当准入。DFlash、量化 KV、状态迁移、GQA16 都是独立研究成果，未纳入最终开关，不可把提速相乘。

## 已有工作与区别

- [llama.cpp b13499 原生 gate](https://github.com/ggml-org/llama.cpp/blob/b13499/tools/server/server-context.cpp#L1518-L1556) 有精确前缀复制，但禁止有界 SWA 的路径。
- [SGLang Unified Radix Cache](https://www.sglang.io/blog/unified-radix-cache#the-safe-reuse-boundary) 和 [vLLM hybrid KV cache manager](https://docs.vllm.ai/en/latest/design/hybrid_kv_cache_manager/#prefix-caching) 已实现混合缓存安全边界与滑窗回收等重叠原则；[Sarathi-Serve](https://www.usenix.org/system/files/osdi24-agrawal.pdf) 已做分块预填充与解码优先，[Muser](https://github.com/High-Performance-AI-Lab/muser) 已做 Muse KV 跨设备移交。
- 本项目的区别是固定 llama.cpp 版本、有界 SWA live-slot 复制、共享归属与混合调度组合，在四张无 GPU P2P 的 SM75 老卡上实测。未查到这一完整组合的同等硬件实测，不等于首创通用方法。

## 复现数据

[四卡原始结果说明](FINAL-FOURCARD-V1-RESULTS.md)。以下记录为精确实验日志，SHA-256 供复核。

- [glimmer-final-dual-v1-combined-evidence.log](glimmer-final-dual-v1-combined-evidence.log) SHA256 9c70abd35028bdc2d4c20e480ad49cd01966faf9919fbfaf1bb657354cece7fd
- [glimmer-final-dual-v1-combined-mixed.jsonl](glimmer-final-dual-v1-combined-mixed.jsonl) SHA256 122fde36035ecfa38268b4119b377011c63a411ff4b203a76b6cc3d01a177eca
- [glimmer-final-dual-v1-combined-trace.jsonl](glimmer-final-dual-v1-combined-trace.jsonl) SHA256 28b06becd663ed7153530bb4057b8b751594948c84ff46151a37ef92fbf749ce
- [glimmer-final-dual-v1-gpu-util.csv](glimmer-final-dual-v1-gpu-util.csv) SHA256 adaa32807c6a13f38a47ed868a5eb4b20828c2344e8614ab6353c05636a31004
- [glimmer-final-dual-v1-native-evidence.log](glimmer-final-dual-v1-native-evidence.log) SHA256 0732f49d7b077082818ae15cf6e3768df4e92692ceb2dc4e84455b984093f390
- [glimmer-final-dual-v1-native-mixed.jsonl](glimmer-final-dual-v1-native-mixed.jsonl) SHA256 366250edc4df1c3e5fdc9a7dc974b2d97179f208cc1867e83c34a661e105cd7c
- [glimmer-final-dual-v1-native-trace.jsonl](glimmer-final-dual-v1-native-trace.jsonl) SHA256 ce6f550fbbfcd5a8a640b4bfaafe4f01d14a3b87e62c30a9b06c25042167598d
- [glimmer-final-dual-v1-run.log](glimmer-final-dual-v1-run.log) SHA256 bc58110ebbb9ef3d2d7e837e04c9039156a5f5368a644a4fc217e321fb0c9b39
- [glimmer-final-fourcard-v1-combined-evidence.log](glimmer-final-fourcard-v1-combined-evidence.log) SHA256 ac1bfde4587168ec2deebd221aadc2a8626f8f7228c7ad76753fb79c5b1c761a
- [glimmer-final-fourcard-v1-combined-mixed.jsonl](glimmer-final-fourcard-v1-combined-mixed.jsonl) SHA256 306e1d394b87f317832971b449c18a631a282537c6bc764df6817d920bcc0787
- [glimmer-final-fourcard-v1-combined-trace.jsonl](glimmer-final-fourcard-v1-combined-trace.jsonl) SHA256 f2944b95d8fd7e1161ef622ad48d2393b7b087203369998cb74b8124c30a3cb3
- [glimmer-final-fourcard-v1-native-evidence.log](glimmer-final-fourcard-v1-native-evidence.log) SHA256 8cc56692cf2bf1a03875e9a6a2e997cb2d28fd32337226159853d471434b2dcc
- [glimmer-final-fourcard-v1-native-mixed.jsonl](glimmer-final-fourcard-v1-native-mixed.jsonl) SHA256 6386451cec594c79067c92ebdc2f9443b00d8327eac34a76c635a992b505bb4b
- [glimmer-final-fourcard-v1-native-trace.jsonl](glimmer-final-fourcard-v1-native-trace.jsonl) SHA256 cb32e58e16257c03bd484f2af4c346c4030a90e1a37a5e3f400b7cf70d4c7470
- [glimmer-final-fourcard-v1-restore.log](glimmer-final-fourcard-v1-restore.log) SHA256 ae1931baa1ae2de5d974548c4831bd9b8a293ee166b469d2d990c69528e3e766
- [glimmer-final-fourcard-v1-run.log](glimmer-final-fourcard-v1-run.log) SHA256 e1012d6250f3cac4cb9b0b46565100c4c1a6e820540a21090d05dff23e4f8cda
