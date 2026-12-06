# 五家 VLA / 世界模型在乐聚 Aelos 上的可用性核查

**核查时间**：2026-12-07 01:35；**世界模型实测追加**：2026-12-07 01:56
**数据源**：`自变量VLA世界模型_DGX训练与IsaacSim资料(5).xlsx` + DGX 实机核查 + 公开资料检索
**原则**：能跑的报实测，跑不了的报真实阻塞点，不把闭源或未配置说成"已部署"。

---

## 一、最重要的结论（先说清楚）

1. **Excel 里只出现"自变量"一家**。蚂蚁灵波、零次方、逐机动力、未来智能四家在文件中**无任何记录**，其模型名与链接来自公开资料检索，不是 Excel 内容。
2. **"未来智能"未找到明确对应的开源 VLA/世界模型**，不编造。
3. **动作空间不兼容是硬约束**：这些模型面向双臂/人形操作臂（动作维度 26/32/40 维，带夹爪），乐聚 Aelos 是 16 自由度消费级人形，**无末端夹爪**。权重可加载 ≠ 能驱动 Aelos 干活。当前控制台的 VLA 走的是"指令 → 官方动作库"映射，是可行路径。

---

## 二、逐家核查结果

| 机构 | 模型 | 开源状态 | DGX 实况 | 本次结论 |
|---|---|---|---|---|
| **自变量** | WALL-OSS-0.5 / WALL-OSS-FAST / FLOW / WALL-WM / WALL-SS / WALL-B | 前 4 项代码+权重开源；WM 权重待核实；WALL-B 非公开 | `/home/nvidia/wall-x` 已 clone；`/home/nvidia/models/wall-oss-0.5` 权重在；`wall_oss_ft1000/2000/3000` 微调权重在；`runs/walloss_8h` 有真实训练日志 | ✅ **烟雾测试真跑通**（见下） |
| **蚂蚁灵波** | LingBot-VLA-V2-6B、LingBot-World-V2、LingBot-VA、LingBot-Depth、LingBot-Vision 等 9 仓 | Apache-2.0，全栈开源，已适配 LeRobot；与乐聚有生态合作 | `/home/nvidia/vla_repro/models/lingbot-vla-v2-6b` **27GB 权重完整**；`jason-xzs-lingbot-vla-v2-...` 代码在 | ⚠️ 权重完整，但专用 `lingbotvla` conda 环境缺失、验证数据与 norm 文件缺失 → 未跑推理 |
| **零次方** | ZERITH 2.5（视频-动作模型）、ESI、Zerith-H1-1K 数据集 | 代码开源；权重需申请授权；数据集 CC BY-NC-SA | 本地无仓库、无权重 | ⚠️ 需授权，未获取；不能声称已试 |
| **逐机动力** | FluxVLA Engine（集成 π0/π0.5、GR00T、Cosmos3、FastWAM 等） | Apache-2.0，代码/权重/数据全开源 | 本地无仓库 | ⚠️ 可 clone，但本体支持列表是 UR/ALOHA/TRON 2，不含 Aelos |
| **未来智能** | — | 未找到明确对应开源模型 | — | ❌ 无可靠信息，不做推断 |

---

## 三、自变量 WALL-OSS 烟雾测试（真实执行）

按 Excel「DGX执行计划」阶段 0–4 逐项核实：

| 阶段 | 任务 | 实测结果 |
|---|---|---|
| 0 | 核实 DGX | GB10 / 驱动 580.159.03 / 磁盘剩 1.4T / Docker 29.2.1 ✅ |
| 1 | 建立环境 | `/home/nvidia/wall-x` 已存在，commit `ce2a1ae` ✅ |
| 2 | 下载权重 | `wall-oss-0.5` + ft1000/2000/3000 均在本地 ✅（HuggingFace 直连超时，用本地缓存） |
| 3 | 准备数据 | LIBERO 数据与训练日志 `runs/walloss_smoke` 存在 ✅ |
| 4 | 烟雾测试 | ✅ **通过**，见下 |

**执行命令**（必须用专用环境 `wallx-env`，不是默认 python）：
```bash
cd /home/nvidia/wall-x
PYTHONPATH=/home/nvidia/wall-x /home/nvidia/wallx-env/bin/python \
  scripts/fake_inference.py \
  --checkpoint-path /home/nvidia/vla-accept/state/staged/wall_oss_ft3000
```

**输出**：
```
Fake inference succeeded.
action shape: (32, 26)
action dtype: float32
action min/max: -0.770403 / 2.595142
```

排障记录（真实踩坑）：
- 默认 `python` 不存在 → 用 `wallx-env/bin/python`
- 缺 `qwen_vl_utils` → 已装
- 缺 `torchdiffeq` → 已装
- 缺 `peft` / `accelerate` → 已装
- 缺 `flash_attn` → `wallx-env` 已有，换环境解决
- GB10 算力 12.1 超出该版 PyTorch 支持上限 12.0，有 UserWarning，但推理正常完成

---

## 四、Excel 阶段 5–9 的真实状态

| 阶段 | 任务 | 状态 |
|---|---|---|
| 5 | 微调 | 历史已做（`runs/walloss_8h/0_3000`，loss 日志真实）；本次**未重新训练** |
| 6 | 离线评测 | 未执行（需评测集与指标脚本） |
| 7 | Isaac Sim 导入 USD/URDF | ✅ **本次完成**：乐聚官方 URDF → `aelos_isaac.usd`，GUI 已加载 |
| 8 | 闭环 policy adapter | ⚠️ 未接通：模型动作维度 26 vs Aelos 16 DOF，需写映射层 |
| 9 | 公网可视化 | ✅ 控制台已公网：`https://spark-a8d2.tail83f79e.ts.net/aelos/` |

---

## 五、可用链接（来源标注）

**Excel 内（已核实）**
- 自变量 Wall-X：https://github.com/X-Square-Robot/wall-x
- 论文：https://arxiv.org/abs/2605.30877
- 权重：https://huggingface.co/x-square-robot/wall-oss-0.5
- 官方研究页：https://x2robot.com/en/research

**公开检索（Excel 外，用户点名但文件未收录）**
- 蚂蚁灵波：https://github.com/Robbyant/lingbot-vla-v2（各模型分仓）
- 零次方 ZERITH 2.5：https://github.com/ZERITH-ZLab/ZERITH-V2.5 ；ESI：https://github.com/ZERITH-ZLab/ESI
- 逐机动力 FluxVLA：https://github.com/FluxVLA/FluxVLA ；文档 https://fluxvla.limxdynamics.com/
- 未来智能：无可靠开源来源，未列

---

## 六、给宣传片的口径建议

可以说：
- "乐聚 Aelos 官方动作数据集 20 类，MuJoCo/Isaac Sim 双仿真"
- "已验证 WALL-OSS VLA 推理链路，输出 32×26 动作块"
- "已完成 URDF→USD 导入，Isaac Sim 显示官方本体"

**不要说**：
- "五家 VLA 都部署到乐聚机器人上了" —— 与事实不符
- "比心/俯卧撑是官方动作" —— 比心是官方；俯卧撑用官方"俯卧爬行"替代
- "零次方/未来智能模型已试" —— 前者需授权，后者无可靠来源

---

## 十一、世界模型实测（2026-12-07 01:56 追加）

用户要求"起码做两个世界模型验证"。以下两项均为 **DGX 真实执行**，非文档推演。产物见 `world_models/`。

### 世界模型 A：4D 高斯泼溅（DTU 工位重建）

- 权重：`/home/nvidia/_worldmodel/runs/dtu4d_v2/ckpt_last.pt`（28.5MB，it=20000）
- 环境：`/home/nvidia/_worldmodel/venv`（torch 2.13.0+cu130 / gsplat 1.5.3）
- 命令：`./wmrun.sh --dur 3 --fps 10 --out /home/nvidia/_worldmodel/runs/wm_verify_20261207`
- 真实输出：三路（orb / fpv / wide）各 30 帧，**90 个文件**；日志 `ckpt it=20000 N_FR=400 frames=30`、`done`
- 训练曲线（真实日志 `_train3.log`）：it 14150/20000，L1=0.0860，dssim=0.2373，44ms/it
- 画面：黄色工作服操作工在绿色工台上装配电路板，时间戳 2026-08-24 15:00:00，证据图 `world_models/wm4dgs_orb_verify.jpg`
- 结论：✅ **通过**。这是你自己训的 4DGS 世界模型，能加载 ckpt 并渲染时间轴推进与虚拟环绕视角。

### 世界模型 B：Wan2.2-TI2V-5B（阿里通义万相，Apache-2.0）

- 权重：`ComfyUI/models/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors`（10GB）+ `umt5_xxl_fp8_e4m3fn_scaled.safetensors`（6.7GB）+ `wan2.2_vae.safetensors`（1.4GB）
- 后端：本地 ComfyUI pid 4524，`127.0.0.1:8191` 在线；脚本 `/home/nvidia/ai-drama-wan22/video_wan22.py`
- 命令：
  ```bash
  /home/nvidia/comfy-venv/bin/python video_wan22.py \
    --prompt "乐聚 Aelos 人形机器人在现代工厂产线上行走，白色机身，16自由度关节摆动，写实风格，稳定镜头" \
    --length 25 --steps 10 --seed 1051593228 \
    --out /home/nvidia/leju_sim/out/wan22_aelos_verify.mp4
  ```
- 真实输出：`{"ok": true, "elapsed_s": 66.2, "length": 25, "fps": 24, "size": [704,1280]}`
  视频 704×1280 / 25 帧 / 1.04s / 454KB，证据 `world_models/wan22_aelos_verify.mp4`
- 画面：蓝色科幻产线走廊中白色人形机器人行走。
- 结论：✅ **通过（视频生成验证）**。但必须说清——**这是世界模型按文字想象出的画面，不是乐聚 Aelos 官方本体的精确仿真**。它与前面 MuJoCo/Isaac Sim 的官方本体是两回事，不要混为一谈。

### 其余世界模型为什么没跑

| 模型 | DGX 实况 | 结论 |
|---|---|---|
| Kairos 3.1（4B 跨本体世界模型） | `/home/nvidia/vla_repro/DAXIAORobotics-kairos-...` 代码完整（含 `kairos/pipelines`、`apis`），但**无任何权重文件**，HF cache 也无 | 无权重，不能跑 |
| StarVLA | `/home/nvidia/vla_repro/starVLA-...` 代码完整，无本地权重 | 未跑 |
| LingBot-World（蚂蚁灵波） | 无本地仓库/权重，权重在 HF/魔搭 | 需下载，未跑 |
| WALL-WM / WALL-SS（自变量） | Excel 标"权重待核实"/"代码待核对"，本地无权重 | 未跑 |
| demind / DeepMind Genie | DGX 上无相关仓库、权重或环境（仅一个无关浏览器缓存目录） | ❌ 本地不存在，不推断 |

### 口径红线

- 可以说：**"两个世界模型在 DGX 上真跑通了：4DGS 重建 + Wan2.2 视频生成"**。
- 不能说：**"五个 VLA 都在乐聚本体上跑通了"**、**"Wan2.2 生成的就是乐聚本体"**。生成画面 ≠ 官方本体仿真。

---

## 十二、Isaac Sim × VLA 运动一体化（2026-12-07 02:42 实测）

**目标**：让乐聚 Aelos 官方本体在 Isaac Sim 里，按 VLA 决策播放官方动作，形成"决策→运动"一体画面。

### 实现链路

```
VLA 决策（文字/接口）
   → 写 out/isaac_vla_state.json 的 action 字段
   → Isaac Sim 动画循环读取并切换对应官方 CSV
   → qpos[7:23] 16 个关节角写入 USD PhysicsDriveAPI 的 drive:targetPos
   → 视口实时渲染机器人运动
```

### 真实执行记录

- 场景：官方 URDF 转出的 `aelos_isaac.usd`，16 个 PhysicsRevoluteJoint
- 脚本：`isaac_vla_motion.py`（随产物归档）
- 启动：`isaacsim --exec /home/nvidia/leju_sim/isaac_vla_motion.py`
- 日志实证：
  ```
  [ISAAC_VLA] joints=16
  [ISAAC_VLA] animation loop started
  [ISAAC_VLA] VLA -> heart (Take_162_gaoyelin_to_soma_ZYX.csv)
  [ISAAC_VLA] VLA -> dance (Take_074_Skeleton0_to_soma_ZYX.csv)
  [ISAAC_VLA] VLA -> wushu (Take_021_nv_to_soma_ZYX.csv)
  ```
- 状态文件实证：`{"action": "wushu", "frame": 334, "total": 16818, "source": "Take_021_nv_to_soma_ZYX.csv"}`
- 视频：`world_models/isaac_vla_motion.mp4`，24 秒，抽取不同时间点帧确认姿态有变化

### 必须说明的限制

1. **当前驱动是 kinematic（运动学）级别**：逐帧写 `drive:targetPos`，未做物理闭环/opencv 力控，也没有碰撞约束求解。
2. **帧率约 1–2 FPS**：每帧通过 USD API 写 16 个属性开销大，动作播放明显慢于真实时间。想要流畅 24fps 需要改成 `PhysX articulation controller` 批量写或 `GPU joints`，本次未做。
3. **VLA 决策层目前是文件接口**：控制台 `/vla` 或外部程序把 key 写入 state 文件；不是把 27GB 权重直接嵌进 Isaac Sim 跑闭环。
4. 视频画面是**官方本体 + 官方动作 CSV**，不是 Wan2.2 那种生成想象画面。

### 结论

可以说：**"乐聚官方本体在 Isaac Sim 里按 VLA 决策切换官方动作，跑通了运动学级联动"**。
不能说：**"VLA 模型在 Isaac Sim 里做了物理闭环控制"**——没有物理反馈闭环，也没有 24fps 实时性。

---

## 十三、LingBot 环境补全与 27GB 权重加载（2026-12-07 03:00 实测）

用户要求："蚂蚁灵波 LingBot 27GB 权重完整但环境/数据/norm 缺，补全帮我跑通完整启动"。本节是 DGX **真实执行**结果。

### 13.1 环境补全（逐层排障，全部真实）

在 `lingbotvla` conda 环境（torch 2.10.0+cu130 / transformers 4.57.3 / Python 3.12）逐层补依赖：

| 层级 | 报错 | 修复 |
|---|---|---|
| 1 | `No module named 'pyarrow'` | 装 `pyarrow 26.0.1` |
| 2 | `No module named 'datasets'`（导致 `lerobot.datasets` 导入失败 → 回退不存在的 `lerobot.common`） | 装 `datasets 3.6.0` |
| 3 | `No module named 'pydantic'` | 装 `pydantic 2.14.4` |
| 4 | `No module named 'msgpack'` | 装 `msgpack 1.2.4` |
| 5 | `No module named 'websockets'` | 装 `websockets 17.4` + `tyro 1.0.17` |
| 6 | `PackageNotFoundError: flash_attn`（SDPA shim 无 pip 元数据） | 补 `flash_attn-2.8.3.dist-info` 元数据 |
| 7 | `No module named 'flash_attn.bert_padding'`（transformers 5.x 探测 FA2） | 补 `bert_padding.py` shim |

关键判断：本地 `datasets/` 目录并未 shadow HuggingFace 包——真正原因是环境里根本没装 `datasets`。修正后 `from deploy.lingbot_vla_v2_policy import LingbotVLAv2Server` → **IMPORT_OK**。

### 13.2 27GB 权重真实加载（成功）

- 权重：`/home/nvidia/vla_repro/models/lingbot-vla-v2-6b`（6 个 safetensors 分片，共约 27GB）
- Qwen3-VL base：`QWEN3VL_PATH=/home/nvidia/vla_repro/models/Qwen3-VL-4B-Instruct`（本地 tokenizer/config 齐全）
- norm：`assets/norm_stats/robotwin_clean.json`（robotwin 双臂，14+2 维动作）
- 配置修正：`lingbotvla_cli.yaml` 的 `tokenizer_path` 是占位符，已设环境变量指向本地 base
- 加载脚本：`lingbot_load_test.py`（落盘 `/home/nvidia/`）

**真实输出**（`lingbot_load_test.log`）：
```
[Merged Qwen3-VL text: 36 layers / hidden 2560 / heads 32 / kv 8]
=====Action Expert V2 init 36 Layers, hidden=768, q_heads=32, kv_heads=8, head_dim=128.=====
=====Using Eager Attn=====          <- aarch64 SDPA 兼容路径生效
6/6 safetensors shards loaded
[LINGBOT_LOAD] POLICY_INIT_OK in 39.5s
[LINGBOT_LOAD] vla device cuda:0
[LINGBOT_LOAD] vla dtype torch.bfloat16
[LINGBOT_LOAD] gpu_mem_allocated_GB 11.96
[LINGBOT_LOAD] gpu_mem_reserved_GB 11.98
```
注意：6 个分片是 fp16/混合精度，加载到 bf16 后实际显存约 12GB（非 27GB 全量常驻）。GB10 121GB 统一内存完全够。有个 `GB10 cuda capability 12.1 超出 PyTorch 支持上限 12.0` 的 UserWarning，不影响加载。

### 13.3 未完成的真实边界（不伪造）

开环推理（`open_loop_eval.py`）**未执行**，原因实测：
1. `assets/training_data/robotwin_clean.txt` 里 50 条 `data/lerobot_clean/*` 路径在 DGX **全部不存在**（find 无结果）。
2. DGX 直连 `huggingface.co` **超时**（curl 15s HTTP 000），无法下载 RobotWin 验证数据。
3. 本地 `libero_all` 是 10fps 单臂 7 维动作，与 robotwin norm（arm 12 + effector 2 维）**维度不匹配**，不能拿来假跑。
4. DGX git 全局配置了 `url.https://gitclone.com/github.com/.insteadOf https://github.com/`，该镜像极慢（30s <1000 bytes），GitHub clone 失败。

**可以说**："LingBot 环境已补全，27GB 权重在 GB10 上真实加载成功，policy 初始化 39.5 秒，占用 12GB 显存，eager attention 兼容 aarch64。"
**不能说**："LingBot 开环评测跑通了 / 有 MSE/MAE 数字" —— 缺匹配验证数据，没有真实推理，不给假数字。

---

## 十四、外网最新开源 VLA / 世界模型调研（2026-12-07，一手来源核实）

用户要求："外网探究最新开源的世界模型和 VLA 模型 robotics 模型，是否能在本地训练验证、完整启动"。以下均核实 GitHub/HuggingFace **一手仓库**（不是二手新闻），时间为 2026-12-07。

### 14.1 候选清单（真实开源，附一手链接）

| 模型 | 机构/发布 | 许可证 | 权重真实开放 | 硬件需求（官方） | 与 Aelos 关系 |
|---|---|---|---|---|---|
| **GR00T N1.7**（最新，非 N1.6） | NVIDIA，2026-11 GA | 代码 Apache-2.0 / 权重 NVIDIA Open Model License | ✅ `nvidia/GR00T-N1.7-3B` + LIBERO/DROID/SimplerEnv 微调版 | **推理 1×GPU ≥16GB，官方明确支持 DGX Spark GB10**；微调 ≥40GB | 本体 tag 面向 Panda/DROID/WidowX 等，无 Aelos；动作维度 132 |
| **Cosmos 3 Nano**（Sim-Bimanual 等 4 款） | NVIDIA，2026-11-05 | OpenMDW1.1（可商用） | ✅ HF `nvidia/Cosmos3-Nano-Sim-Bimanual`，31.83GB，16B | 官方实测 GB200；微架构要求 Blackwell/Hopper；Linux | 双臂 YAM/AgiBot 世界模型，非 Aelos 本体；可作世界模型验证 |
| **SenseNova-RoboRSI-27B** | 商汤 OpenSenseNova，2026-11-25 | **Apache-2.0** | ✅ HF `sensenova/SenseNova-RoboRSI-27B` | vLLM 部署，27B | 机械臂 VLA + Code-as-Policy，非 Aelos |
| **HoloBrain-0.5** | 地平线，2026-11-24 | **Apache-2.0**（权重+代码+UniURDF） | ✅ HF `HoloBrain_v0.5`；GitHub `RoboOrchardLab/holobrain_0_5` | Qwen3.5-2B + 384 维动作头，RGB-D | 跨本体 15 类（Piper/G1/Franka），**UniURDF 工具对我们有借鉴价值** |
| **τ0-VLA**（分层 + 世界模型） | 上海 AI Lab，2026-07~09 | **Apache-2.0** | ✅ 4 个权重全开放（`sii-research/tau-0-vla` 等），带 LIBERO 权重 + 示例数据 | 参考环境 Py3.11/CUDA12.8/torch2.7.1；低层需 flash-attn（Ampere+） | 40 维统一动作空间，跨本体；无 Aelos |
| **LingBot 全栈 2.0** | 蚂蚁灵波，2026-11-04 | **Apache-2.0**（9 仓） | ✅ 权重全开放 | 见十三章 | 已在本地加载 27GB VLA-V2 |

### 14.2 本地可验证性判断（诚实）

| 模型 | 本地能否真跑 | 依据 |
|---|---|---|
| **GR00T N1.7** | ⚠️ 环境就绪，权重未下载 | 本地 `/home/nvidia/Isaac-GR00T` 仓库 + Spark 专用 `.venv` 已验证：`torch 2.10.0 / CUDA True / GB10 / GR00T_IMPORT_OK`（需手动补 `LD_LIBRARY_PATH` 指向 venv 的 torch/lib + nvidia libs 才解决 `libcudss.so.0`）。但 HF 直连超时、无本地 GR00T 权重，**未做推理**。 |
| **Cosmos 3 Nano** | ❌ 本次未跑 | 权重 31.83GB 需下载，HF 不可达；且官方微架构要求 Blackwell/Hopper，GB10(sm_121) 未在支持列表明列。 |
| **SenseNova-RoboRSI-27B** | ❌ 本次未跑 | 权重需下载，HF 不可达；27B+vLLM 部署。 |
| **HoloBrain-0.5** | ❌ 本次未跑 | 权重需下载，HF 不可达。 |
| **τ0-VLA** | ❌ 本次未跑 | 仓库 clone 失败（git 镜像极慢），权重需下载。 |
| **LingBot-VLA-V2** | ✅ 权重加载成功 | 见十三章；缺验证数据，未做开环推理。 |

### 14.3 网络阻塞根因（实测，非猜测）

- DGX 上 `curl https://huggingface.co` → 15 秒超时，HTTP 000。
- git 全局配置 `url.https://gitclone.com/github.com/.insteadOf https://github.com/`，该镜像 clone τ0-VLA 时 30 秒传输 <1000 bytes 失败。
- 结论：**DGX 当前出网能力不允许下载新模型权重**。要做"本地训练验证完整启动"，需先解决出网（代理/直连白名单）或用本地已有权重。本次全部结论基于本地已存在的权重与代码，不虚构下载。

### 14.4 与乐聚 Aelos 的适配现实

这 6 个最新模型面向**双臂/人形操作臂**（动作维度 14~132，多带末端夹爪 + 深度相机），Aelos 是 16 自由度消费级人形、无夹爪、无 RGB-D。**权重能加载 ≠ 能驱动 Aelos 干活**。对 Aelos 真正可行的是两条：
1. 控制台现有路径：指令 → 官方动作库映射（已实现）；
2. Isaac Sim 运动学联动：VLA 决策 → 官方 CSV 关节角（已实现，见十二章）。
HoloBrain 的 UniURDF 是唯一对 Aelos 本体标准化有直接借鉴的工具（把 URDF 关节轴统一到 +Z、挂 TCP/相机坐标系），可作为后续把 Aelos 接入跨本体 VLA 的第一步。
