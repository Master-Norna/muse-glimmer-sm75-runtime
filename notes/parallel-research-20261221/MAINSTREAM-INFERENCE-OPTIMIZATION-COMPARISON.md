# 主流推理优化与我们的模块对照

2026-12-22。一手论文、项目官方技术报告以及作者自身运行实测。不是横向排行榜：模型、硬件、上下文、并发、SLO、基线版本均不同。表中“×”是各自来源报告的比值；在同一硬件固定负载测量才可归因。我们仅对同条件四卡对照主张软件收益（总完成时间 -34.10%，1.52×）。

| 优化类别 / 代表工作 | 主要模块和公开结果（各自基线） | 我们对应模块、结果及差异 |
|---|---|---|
| [vLLM / PagedAttention (SOSP 2023)](https://arxiv.org/abs/2309.06180) | KV 分页、按需分配与跨请求共享、连续批处理；同延迟下对 FasterTransformer / Orca 吞吐2–4×。历史系统级对比。 | 继承 llama.cpp KV 管理，新增 bounded SWA live-slot 共享及安全检查；104K 四路分支省76%总耗时（4.17×），特殊高度同源负载。并非发明分页。 |
| [SGLang Unified Radix (2026)](https://www.sglang.io/blog/unified-radix-cache) | 混合 FULL/SWA/SSM 的统一安全复用与跨层缓存，SWE-bench TP8 统一树和会话淘汰策略相对 HiRadix+LRU 的首字延迟 -11% / -16.6%（DeepSeek-V4-Pro / Qwen3.5-397B-A17B）。另 4×H200 TP4 DeepSeek-V4-Flash 多轮 GPU→GPU+CPU→+Mooncake 有效输入吞吐9.4K→14.3K→145.5K tok/s；后段命中约98%，增加缓存层非单项核加速。 | 最贴近的先例。我们的差异是老版 llama.cpp 对有界 SWA 的禁止路径改为严格检查、仍能回收、真实视觉混合安全门控；固定显存、4×2080 Ti，无新缓存层。87K 双请求 49.45s（加载 mmproj）、真实共享83502。 |
| [Sarathi-Serve (OSDI 2024)](https://www.usenix.org/conference/osdi24/presentation/agrawal) | 分块预填充、融合预填充与解码以降低停顿；相对当时 vLLM，在延迟目标下 Mistral-7B 单 A100 服务容量2.6×，Yi-34B 双 A100 最高3.7×。 | 混合长短抢占式调度（不丢弃已有状态，限制长输入本轮工作）：四卡三组短请求首思考68–83→1.8–2.0s，首可见74.8–90.1→17.8–19.0s。无关混合组总耗时+14.1%，不是全部更快。 |
| [TensorRT-LLM / NVIDIA MLPerf v4.0](https://developer.nvidia.com/blog/nvidia-h200-tensor-core-gpus-and-nvidia-tensorrt-llm-set-mlperf-llm-inference-records/) | 动态批处理、分页KV、FP8、TP、XQA 等组合；同 H100 GPT-J 对前版 MLPerf v3.1，offline 2.4×、server 2.9×。NVIDIA 自报整栈收益，非逐模块消融。 | 同样整栈比较：四卡软件1.52×、双卡软件1.58×；双卡原生→四卡组合2.19×混入加卡。SM75没有原生FP8 Tensor Core，本项目不采用FP8/KV降精度换速。 |
| [DistServe (OSDI 2024)](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) | prefill/decode 分离、带宽感知部署；32×A100-80GB 多工作负载对当时先进系统，超过90%请求达标时最高7.4×服务量，或12.6×更紧SLO。 | 我们实测四卡冷预填充较双卡快（693→1062 tok/s），解码稍慢（19.25→17.85 tok/s）；状态跨布局搬运可行，但最终没有部署预填/解码异构分离，不声称同项增幅。 |
| [LoongServe (2024)](https://arxiv.org/html/2404.09526#S7) | 弹性序列并行、分布式KV及动态调度；8×A800/NVLink、长上下文 LWM 模型，最大总吞吐比 chunked prefill 基线高3.85×，比固定阶段分离基线高5.81×。 | 我们做旧卡无P2P状态迁移和卡数组合探索，不等于实现弹性序列并行。425K 双卡反序布局迁移保存+恢复+回答25.8s vs冷重算789.1s（30.6×、不含启动）；双改单19.1s vs765.9s；未上线。 |
| [Muser](https://github.com/High-Performance-AI-Lab/muser#the-three-numbers-that-matter) | Muse Glimmer 较早代：GB10 NVFP4 prefill→Mac Metal decode。32K首字114.3→30.5s、131K 570.1→137.4s；本地同平台 llama.cpp 32K 预填1.017×、投机解码1.196×、投机总耗时仅1.007×。已缓存65K/131K前缀跨 producer 回答0.61/1.06s（冷68.6/147.8s），已有安全KV交接，官方仓库自报。 | 状态迁移不是独创或最先实现。我们的不同条件是 Muse 1.5、消费级 SM75、无P2P、不同GPU数与布局。现有迁移数据还不是四卡生产任务的整体系统收益。 |
| [DFlash2 作者模型卡](https://huggingface.co/z-lab/Muse-Glimmer-30B-DFlash2#evaluation) | Glimmer 早期版本，单 H200 SGLang FA3；MT-Bench 并发1端到端输出吞吐64.0→197.4 tok/s（3.08×），并发32为1721.8→1975.5（1.15×）。 | 2080 Ti 1.5 双卡长历史：解码19.28→46.31 tok/s（2.40×），但额外冷预填；400K草稿窗口裁剪减少原草稿首思考57.9s，仍慢于关闭草稿。未上线。 |
| [FlashAttention-2 (ICLR 2024)](https://proceedings.iclr.cc/paper_files/paper/2024/file/98ed250b203d1ac6b24bbcf263e3d4a7-Paper-Conference.pdf) | IO 感知 attention、并行分工；A100单 attention 测试约为前一代2×（非本场景模型服务）。 | 继承 flash attention；SM75 GQA16 400K 单算子省8.5%，整模型未验证，不上线。 |
| [AWQ / TinyChat (2023)](https://arxiv.org/abs/2306.00978) | INT4 weight-only量化、内核融合和权重打包；相对 HF FP16在桌面/移动GPU上超过3×。 | 使用官方 Q4_K 权重，不把已有量化归为原创。我们对 KV 量化的探索单卡可用、容量省，解码速度和输出轨迹有代价；最终保留F16 KV。 |

## 核心定位
1. **最可靠的工程成果**是同一模型、同一四卡、同一容量、同一任务对照中的软件节时34.1%，而非挑选一个高收益样本宣传普遍加速。当前部署通过视觉、445K、4路并发和工具 API 验收；控制试验168/168答案正确，但思考轨迹非逐 token 等价，未进行大规模通用准确率评测。
2. **最明确的差异**是将已有优化思想落到老卡 Glimmer 1.5 的实际架构：局部窗口必须有效、安全共享与回收、媒体门控、保守物理容量以及低通信开销。没有找到相同硬件+同模型+同组合的公开实测，不能由此证明世界首创。
3. **不采用有明显损益交换的研究项**：DFlash 全量、KV量化、迁移、GQA16候选。保留实验数据，但不混入已上线组合或把收益相乘。
4. 后续若发工程报告，优先同环境复现与公开分项消融；若发学术论文，还需定义可推广的安全复用算法、负载条件与系统化对照，不能把实验优势直接当学术原创。以上研究比较不是与对方直接跑分。

本地原始结果见 [最终部署与方案对照](FINAL-FOURCARD-VISION-DEPLOYMENT.md) 和 [2×2 控制实验](FINAL-2X2-RESULTS.md)。
