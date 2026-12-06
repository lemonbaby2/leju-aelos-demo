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
