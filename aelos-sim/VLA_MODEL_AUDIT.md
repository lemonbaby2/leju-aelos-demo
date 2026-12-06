# 五家 VLA / 世界模型在乐聚 Aelos 上的可用性核查

**核查时间**：2026-12-07 01:35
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
