# Muse Glimmer 1.5 / SM75 推理优化：已有实测总账

**冻结时间：2026-12-22 12:27（北京时间）。** 本表只汇总本地已完成结果，不把仍运行的最终 2×2 对照预填成结论。可机读数值、单位、方向、适用条件、正确性和原始来源在 [39 条测量记录 CSV](OPTIMIZATION-MEASUREMENTS-20261222.csv)。不同负载、精度、槽数和统计量不要横向直接相乘。当前研究模型为官方 Muse Glimmer 1.5 30B INT4 Q4_K，固定 llama.cpp b13499 / 79513e8，RTX 2080 Ti；旧 Qwen4/vLLM/Modal T4 是单独的历史研究线。

## 1. 最终方案优先保留的结构改动

| 实测方案（相对自身基线） | 原生/关闭 | 优化/开启 | 结论、准确性和证据 |
|---|---:|---:|---|
| 四卡 F16 512K，双槽，15 对 Agent 式任务，有界 SWA 前缀共享 | 562.776 s | 329.361 s | 请求对 makespan 求和 -41.48%（1.71×），60/60 正确；26/30 答案 SHA、20/30 思考 SHA 一致。[原记录](parallel-research-20261221/FOURCARD-F16-COMBINED-RESULTS.md) |
| 双卡 F16 512K，双槽，同 15 对任务，ABBA | 1737.065 s | 1020.215 s | 两轮含启停总耗时 -41.27%，120/120 正确；两次独立对照均赢，不能说逐 token 等价。[ABBA](parallel-research-20261221/COMBINED-TOOLRULE-ABBA-RESULTS.md) |
| 双卡 F16、统一 512K、四槽，三组混合请求 | 435.52 s | 337.08 s | 共享 + QoS 总 makespan -22.6%；48/48（四臂全部）。D 短任务完整耗时 118.43–140.59→18.62–20.10 s，不能称整个模型快 7–8 倍。[四臂](parallel-research-20261221/UNIFIED-QOS-FOURARM-RESULTS.md) |
| 双卡 Q4_1、统一512K，四个分支、104K 公共前缀留出 | 663.617 s | 159.256 s | -76.0%，4.17×。少算312489 token，10/10正确；删除原共享者之后留存分支重放正确。**Q4_1 实验**，不与 F16 直接比较。[四路长留出](parallel-research-20261221/BOUNDED-SWA-LONG-FANOUT-RESULTS.md) |
| 双卡 Q4_1、统一128K，四分支 20K–32K（反序两轮） | 119.414 s | 53.426 s | 平均组 makespan -55.3%，20/20，删除共享者后可用。[四路](parallel-research-20261221/BOUNDED-SWA-FANOUT-RESULTS.md) |
| 双卡、两个410K共享请求，F16、512K物理全局池 | 819134 逻辑输入 | 峰值494395物理行 | 独立合成检索均正确，实际共享327658；逻辑输入是物理池1.562×。**不是单请求819K，不是显存变大，不是速度对照**。[容量见证](parallel-research-20261221/UNIFIED-KV-CAPACITY-V3-RESULTS.md) |
| 双卡 24K × 2 归属观测 | 共享19805 | 预算33865/实测峰值31865 | 6/6正确，开关观测输出SHA一致。SWA观测亦验证8704=0+4610+4094（空/可回收/受保护）。**只有遥测，尚无强制准入**。[全局](parallel-research-20261221/ADMISSION-GLOBAL-SHADOW-LIVE-SMOKE-RESULTS.md) · [滑窗](parallel-research-20261221/SWA-SHADOW-LIVE-SMOKE-RESULTS.md) |

关键边界：有界滑窗共享必须等真实同一任务在精确位置提交复制后才能折扣，不能因为逻辑 LCP 就提前承诺；归属回退时其他 owner 仍保留的行须重新预约。CPU穷举75状态/279合法转移，反例 B=5→6。[归属设计](parallel-research-20261221/ADMISSION-GLOBAL-SHADOW-DESIGN.md)。取消/重占实验18/18证据通过，但不是一般公平性证明，[日志](parallel-research-20261221/UNIFIED-QOS-ADVERSARIAL-RESULTS.md)。

### 组合的四臂消融（相同四槽、双卡、F16）

| 方案 | 3组总 makespan | 共享组1/无关组/共享组2，短D首次思考（秒） | 解释 |
|---|---:|---|---|
| 原生 |435.52|133.27 /111.77 /133.62|基线|
| 只共享 |307.79|70.05 /111.23 /69.24|吞吐最好，短请求仍被阻塞|
| 只QoS |462.62|2.47 /2.35 /2.39|降低短延迟但总时间增加|
| 共享+QoS |337.08|2.46 /2.33 /2.32|推荐混合负载；无关组+6.1%成本|

首先是消掉重复计算，再是避免长预填充卡住短任务；二者收益不能简单相乘。上面的首思考不等于首段可见正文；组合的可见正文首字分别17.77/16.43/17.73秒，原生139.95/117.95/140.03秒。总耗时的优化建议使用共享为主，混合时再启用QoS（实际量词/负载范围见源文件）。

## 2. 其他方案：有价值但有明确适用边界

| 方向 | 已有实测 | 限制/建议 |
|---|---|---|
| 原生两卡→四卡（单槽、444956 输入、同 F16 视觉） | 冷首思考646.159→422.847s；预填充692.65→1061.96 tok/s；解码19.25→17.85 tok/s；热后缀9.855→10.420s | 单纯加卡有利预填充，不利单步解码。[部署验收](ACCEPTANCE-20261221.md) |
| 独立两单卡副本 vs 双卡统一（同1M物理总容量、Q4_1双425K热） | 完成平均60.407→41.555s（-31.2%）；8/8 | 多占5852MiB，恢复时间独立等价；不是四卡加速。[长分叉](parallel-research-20261221/LONG-FORK-EQUAL-CAPACITY-RESULTS.md) |
| F16 425K保存+反序恢复 | 冷789.109→25.798s（30.6×避免重算） | 不计权重重启/等待；同两卡反序并非实时独立卡组迁移。[迁移](parallel-research-20261221/SLOT-PORTABILITY-V2-RESULTS.md) |
| Q4_1双卡改单卡/两物理单卡迁移 | 425173 冷765.905→19.105s（40.1×避免重算），文件5.919→1.854GB | 不含模型加载，实测跨卡数、不是实时 handoff，量化解码约9tok/s。[迁移](parallel-research-20261221/SLOT-SHAPE-LONG-RESULTS.md) |
| 原生磁盘共享 | 75K 冷120.874→保存+目标请求4.876s，9/9 | 已存在的机制，排除驱逐填充；128MiB RAM会拒绝大状态。[磁盘](parallel-research-20261221/SPLIT-KV-DISK-SHARE-V2-RESULTS.md) |
| DFlash2 | 444K冷解码19.28→46.31tok/s，但完整649.566→840.128s；104K暖3次请求中位8.711→3.580s | 长冷不默认启用，热且草稿已暖才有利；输出轨迹可变。[初验](ACCEPTANCE-20261221.md) · [暖](parallel-research-20261221/GQA16-WARM-RESULTS.md) |
| DFlash V3/V5 裁剪 |104K V3冷首字127.374→108.579s，V5 132.809→115.450s；400K stock 818.896→761.039s，但无draft654.068s| 相对原始DFlash；V5后续接受轨迹有差异，暂不进最终默认组合。[V3](parallel-research-20261221/DFLASH-V3-REWIND-RESULTS.md) · [V5](parallel-research-20261221/DFLASH-V5-CKPT-RESULTS.md) · [400K](parallel-research-20261221/DFLASH-400K-V4-RESULTS.md) |
| 免训练n-gram | 60K暖代码编辑28.85→55.45tok/s，14.720→10.700s | 该样本指纹一致；新推导和JSON不同，不全局启用。[初验](ACCEPTANCE-20261221.md) |
| 分层KV量化 | 全F16→global Q4_1/SWA F16，25988→22248MiB；热25.681→20.269tok/s | 省容量、解码慢21.1%；用做容量选择而非默认加速。[量化](parallel-research-20261221/SPLIT-KV-DISK-SHARE-V2-RESULTS.md) |
| SM75原生 Q4_1 FlashAttention | 单卡445K冷解码5.46→8.82tok/s，预填充几乎不动 | 对单卡容量优选；输出长度也变化，仍慢于双卡F16。[初验](ACCEPTANCE-20261221.md) |
| GQA16合并访存 | 409600 KV算子819.82→749.98us（-8.5%） | 不是整模加速，32K几乎不变。[微基准](parallel-research-20261221/GQA16-WARM-RESULTS.md) |
| 检查点恢复（原生） | 104K在512输出cap后回放111.849→3.260s | 与检查点关闭对照，不是原创/生产历史 bug。[检查点](parallel-research-20261221/DFLASH-V3-REWIND-RESULTS.md) |

### 明确不采用/失败案例（保留，不能抹掉）
- 第一版5臂150次答题仅93/150正确；两种原生都20/30。工具规则存在干扰，随后独立的稳定规则ABBA 120/120不能反填100%到旧试验。[原150](parallel-research-20261221/COMBINED-TRACE-150-RESULTS.md)
- 25K混合固定64 token限额使长任务+108%，第三短任务也变慢；304K留出虽短任务402.535→3.806s，长任务仍+6.6%。固定策略不是通用最优。[原数据](ACCEPTANCE-20261221.md)
- 400K冷DFlash裁剪仍比完全不开慢；V4特征搬运额外收益有限而接受轨迹有差异，V5暖回退不宣称token等价。
- 容量v1输出严格校验未过、v2 chat grammar烟测拒绝，v3是新原生输入+grammar结构条件，不追溯改成成功。[v1](parallel-research-20261221/UNIFIED-KV-CAPACITY-V1-RESULTS.md) · [v3](parallel-research-20261221/UNIFIED-KV-CAPACITY-V3-RESULTS.md)
- 旧 Qwen4（独立vLLM，Modal 4T4）约102K保护76160，回放51.91→14.21s；拆分填充留出仍51.9s；65280保护十二轮51.58→20.418s、短请求同时到达多1.1–1.23s，严格格式0/12。不能纳入Glimmer性能统计。[初始](../sm75-hybrid-prefix-recovery/RESULTS.md) · [留出](../sm75-hybrid-prefix-recovery/HOLDOUT_RESULTS.md) · [12轮](../sm75-hybrid-prefix-recovery/REPEAT65K_RESULTS.md)

## 3. 目前最适合作为最终候选的配置

四卡等层切分、官方INT4权重、全F16 KV、512K统一物理池、4槽、长冷时不用DFlash、不改模型算术。组合为 bounded-SWA exact live fork + unified mixed QoS + **仅观测**的实际共享归属预算，不能把其他互斥的方案全部叠起来。正式多模态线上尚未换成这套纯文本候选；容量准入和视觉兼容待验。追加的最终2×2原生/组合 × 双卡/四卡已在12:09开始四卡，双卡脚本准备完毕，单独收结果。[最终方案/基线](parallel-research-20261221/FINAL-FOURCARD-V1-PLAN-AND-BASELINE.md)。

## 4. 公共实现和论文关系

在当前针对此模型和条件的检索中未发现相同完整四卡组合；不要宣称首创。原生llama.cpp有精确前缀共享但有界SWA路径原先被禁止；Sarathi-Serve已做分块预填充调度；Muser已实现Muse异构KV交接；Llumnix与LoongServe有实时迁移/弹性并行；PR #35154、Discussion #35263有Glimmer1.5分层量化与长上下文L4效果。详尽链接在[最终方案文档](parallel-research-20261221/FINAL-FOURCARD-V1-PLAN-AND-BASELINE.md)。

## 5. 原始记录索引
- [ADMISSION-GLOBAL-SHADOW-CPU-PREFLIGHT.md](parallel-research-20261221/ADMISSION-GLOBAL-SHADOW-CPU-PREFLIGHT.md)
- [ADMISSION-GLOBAL-SHADOW-DESIGN.md](parallel-research-20261221/ADMISSION-GLOBAL-SHADOW-DESIGN.md)
- [ADMISSION-GLOBAL-SHADOW-LIVE-SMOKE-RESULTS.md](parallel-research-20261221/ADMISSION-GLOBAL-SHADOW-LIVE-SMOKE-RESULTS.md)
- [BOUNDED-SWA-FANOUT-RESULTS.md](parallel-research-20261221/BOUNDED-SWA-FANOUT-RESULTS.md)
- [BOUNDED-SWA-FORK-V2-RESULTS.md](parallel-research-20261221/BOUNDED-SWA-FORK-V2-RESULTS.md)
- [BOUNDED-SWA-LONG-FANOUT-RESULTS.md](parallel-research-20261221/BOUNDED-SWA-LONG-FANOUT-RESULTS.md)
- [CHECKPOINT-DEMAND-MODEL.md](parallel-research-20261221/CHECKPOINT-DEMAND-MODEL.md)
- [CHECKPOINT-DEMAND-TRACE-RESULTS.md](parallel-research-20261221/CHECKPOINT-DEMAND-TRACE-RESULTS.md)
- [COMBINED-ARCHITECTURE-TEST-PLAN.md](parallel-research-20261221/COMBINED-ARCHITECTURE-TEST-PLAN.md)
- [COMBINED-TOOLRULE-ABBA-RESULTS.md](parallel-research-20261221/COMBINED-TOOLRULE-ABBA-RESULTS.md)
- [COMBINED-TRACE-150-RESULTS.md](parallel-research-20261221/COMBINED-TRACE-150-RESULTS.md)
- [CONTINUITY-ARCHITECTURE-REVIEW.md](parallel-research-20261221/CONTINUITY-ARCHITECTURE-REVIEW.md)
- [DFLASH-400K-V4-RESULTS.md](parallel-research-20261221/DFLASH-400K-V4-RESULTS.md)
- [DFLASH-V2-GUARD.md](parallel-research-20261221/DFLASH-V2-GUARD.md)
- [DFLASH-V3-REWIND-RESULTS.md](parallel-research-20261221/DFLASH-V3-REWIND-RESULTS.md)
- [DFLASH-V5-CKPT-RESULTS.md](parallel-research-20261221/DFLASH-V5-CKPT-RESULTS.md)
- [DFLASH-V5-REWIND-HOLDOUT-DISK-BASELINE.md](parallel-research-20261221/DFLASH-V5-REWIND-HOLDOUT-DISK-BASELINE.md)
- [DIVERSE-WARM-RESULTS.md](parallel-research-20261221/DIVERSE-WARM-RESULTS.md)
- [FINAL-FOURCARD-V1-PLAN-AND-BASELINE.md](parallel-research-20261221/FINAL-FOURCARD-V1-PLAN-AND-BASELINE.md)
- [FOURCARD-F16-COMBINED-RESULTS.md](parallel-research-20261221/FOURCARD-F16-COMBINED-RESULTS.md)
- [GQA16-WARM-RESULTS.md](parallel-research-20261221/GQA16-WARM-RESULTS.md)
- [LIVE-FORK-EQUAL-BUDGET-RESULTS.md](parallel-research-20261221/LIVE-FORK-EQUAL-BUDGET-RESULTS.md)
- [LONG-EXACT-BOUNDARY-RESULTS.md](parallel-research-20261221/LONG-EXACT-BOUNDARY-RESULTS.md)
- [LONG-FORK-EQUAL-CAPACITY-RESULTS.md](parallel-research-20261221/LONG-FORK-EQUAL-CAPACITY-RESULTS.md)
- [RESEARCH-MAP.md](parallel-research-20261221/RESEARCH-MAP.md)
- [SLOT-PORTABILITY-V2-RESULTS.md](parallel-research-20261221/SLOT-PORTABILITY-V2-RESULTS.md)
- [SLOT-RESTORE-ROLLBACK-AND-DISK-SHARE.md](parallel-research-20261221/SLOT-RESTORE-ROLLBACK-AND-DISK-SHARE.md)
- [SLOT-SHAPE-LONG-RESULTS.md](parallel-research-20261221/SLOT-SHAPE-LONG-RESULTS.md)
- [SLOT-SHAPE-RESULTS.md](parallel-research-20261221/SLOT-SHAPE-RESULTS.md)
- [SPLIT-KV-DISK-SHARE-V2-RESULTS.md](parallel-research-20261221/SPLIT-KV-DISK-SHARE-V2-RESULTS.md)
- [SWA-MIXED-HOLDOUT-RESULTS.md](parallel-research-20261221/SWA-MIXED-HOLDOUT-RESULTS.md)
- [SWA-SHADOW-COUNTS-PREFLIGHT.md](parallel-research-20261221/SWA-SHADOW-COUNTS-PREFLIGHT.md)
- [SWA-SHADOW-LIVE-SMOKE-RESULTS.md](parallel-research-20261221/SWA-SHADOW-LIVE-SMOKE-RESULTS.md)
- [UNIFIED-FORK-AND-EXACT-BOUNDARY-RESULTS.md](parallel-research-20261221/UNIFIED-FORK-AND-EXACT-BOUNDARY-RESULTS.md)
- [UNIFIED-KV-CAPACITY-V1-RESULTS.md](parallel-research-20261221/UNIFIED-KV-CAPACITY-V1-RESULTS.md)
- [UNIFIED-KV-CAPACITY-V3-RESULTS.md](parallel-research-20261221/UNIFIED-KV-CAPACITY-V3-RESULTS.md)
- [UNIFIED-KV-CAPACITY-WITNESS.md](parallel-research-20261221/UNIFIED-KV-CAPACITY-WITNESS.md)
- [UNIFIED-QOS-ADVERSARIAL-HOLDOUT.md](parallel-research-20261221/UNIFIED-QOS-ADVERSARIAL-HOLDOUT.md)
- [UNIFIED-QOS-ADVERSARIAL-RESULTS.md](parallel-research-20261221/UNIFIED-QOS-ADVERSARIAL-RESULTS.md)
- [UNIFIED-QOS-FOURARM-RESULTS.md](parallel-research-20261221/UNIFIED-QOS-FOURARM-RESULTS.md)
- [UNIFIED-QOS-V0-DESIGN.md](parallel-research-20261221/UNIFIED-QOS-V0-DESIGN.md)
- [UNIFIED-QOS-V0-SM75-BUILD.md](parallel-research-20261221/UNIFIED-QOS-V0-SM75-BUILD.md)
- [UNIFIED-SWA-ADMISSION-SHADOW-REPLAY.md](parallel-research-20261221/UNIFIED-SWA-ADMISSION-SHADOW-REPLAY.md)
- [UNIFIED-SWA-CAPACITY-ADMISSION.md](parallel-research-20261221/UNIFIED-SWA-CAPACITY-ADMISSION.md)

## 最终同条件 2×2 对照（13:08 更新）

[完整结果、四组时间和原始数据](parallel-research-20261221/FINAL-2X2-RESULTS.md)。双卡原生1175.669秒、双卡组合743.460秒、四卡原生814.870秒、四卡组合537.013秒；168/168精确答对。双卡组合较双卡原生省36.76%，四卡组合较四卡原生省34.10%，双卡组合比四卡原生省8.76%。四卡组合总等待最短；双卡组合热解码略快且 GPU·秒少30.8%。最终组合仅bounded SWA共享+混合QoS+容量观测，不含DFlash、量化KV和迁移。原生产维持双卡单槽带视觉，尚未部署实验组合。


## 13:42 四卡正式上线

[最终部署、方案比对及视觉兼容验收](parallel-research-20261221/FINAL-FOURCARD-VISION-DEPLOYMENT.md)。

[主流模块及一手来源效果对照](parallel-research-20261221/MAINSTREAM-INFERENCE-OPTIMIZATION-COMPARISON.md)。
