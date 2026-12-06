# 乐聚 Aelos 语音交互 + VLA 仿真控制台 · 部署说明

## 一、访问地址

| 界面 | 地址 | 说明 |
|---|---|---|
| **仿真控制台** | http://192.168.1.78:8400/ | 实时 3D 画面 + 语音输入 + VLA 决策 |
| **Isaac Sim 桌面** | http://192.168.1.78:8210/vnc.html | noVNC 远程桌面（Isaac Sim GUI 已开） |
| 控制台（Tailscale） | http://100.97.27.19:8400/ | 外网访问 |

## 二、系统组成

```
浏览器（控制台 8400）
   ├── MJPEG 实时画面 ← MuJoCo EGL 渲染（30fps，480×640）
   ├── 语音按钮 → 录音 → POST /voice
   │        └→ Whisper small（中文 ASR）→ 文本
   └── 文本指令 → POST /vla
            └→ Qwen3-VL 30B（Ollama）→ 动作 key
                     └→ 切换官方动作 CSV 回放
```

| 层 | 技术 | 位置 |
|---|---|---|
| 物理仿真 | MuJoCo 4.1.0 + 官方 `aelos.xml`（16 DOF，34 个 STL） | `~/leju_sim/LET-HumanMotion-Aelos/` |
| 渲染 | MuJoCo EGL 硬件渲染，独立线程 30fps | 服务内 |
| 语音识别 | Whisper small（CPU，中文） | `/home/nvidia/isaacsim-venv/bin/python` |
| VLA 决策 | Qwen3-VL 30B-A3B（Ollama） | `127.0.0.1:11434` |
| 动作库 | 10 类官方动作 CSV（行走/鞠躬/爬行/玩球/手臂画/跳舞/格挡/跳跃/武术/平衡） | `LET-HumanMotion-Aelos` |

## 三、启停命令

```bash
bash ~/leju_sim/start_console.sh start    # 启动
bash ~/leju_sim/start_console.sh status   # 状态
bash ~/leju_sim/start_console.sh stop     # 停止
bash ~/leju_sim/start_console.sh restart  # 重启
```

## 四、API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 控制台页面 |
| GET | `/stream` | MJPEG 实时流 |
| GET | `/actions` | 动作清单（key/中文名/帧数） |
| POST | `/action/{key}` | 直接切换动作 |
| GET | `/state` | 当前动作、帧号、帧新鲜度、错误 |
| POST | `/vla` | 表单 `text=跳个舞` → VLA 决策 |
| POST | `/voice` | 上传音频 → Whisper → VLA |

## 五、已验证结果（2026-12-07 00:30）

**VLA 决策 5/5 正确**：

| 指令 | 决策 |
|---|---|
| 跳个舞 | dance（跳舞） |
| 打一套拳 | wushu（武术） |
| 向前走几步 | walk（行走） |
| 跳一下 | jump（跳跃） |
| 保持平衡 | balance（平衡） |

**语音链路**：上传 `tts_command.wav` → Whisper 识别「前方檢測到行人,請注意安全。」→ VLA 决策 `bow`（鞠躬）。

**实时画面**：EGL 渲染 30fps，`/state` 的 `fps_age` 稳定在 0.0–0.03s。

## 六、资源与约束（诚实说明）

- **GPU**：GB10 统一内存 128GB。Ollama 加载 Qwen3-VL 30B 占约 45GB；Isaac Sim GUI 2.2GB；生产视觉 `sop-vision` 4.5GB。剩余充足，但**未在 Isaac Sim 内加载 Aelos**——避免与现有 GUI 实例冲突及抢占生产资源。
- **Isaac Sim**：GUI 已运行（12-02 启动，空场景），仅作为可视化桌面；实际仿真由 MuJoCo 承担。
- **动作来源**：全部为 `LET-HumanMotion-Aelos` 官方 CSV，**未生成任何新动作**。
- **VLA 性质**：当前是「语音/文本 → 动作检索」的**高层决策**，不是端到端视觉-动作策略网络。要做真正的端到端 VLA（如 GR00T N1），需额外训练与权重。

## 七、已知问题

- Whisper small 对繁体/口音输出可能不准（示例返回繁体），可换 `medium` 或 `large-v3`（`~/whisper_models/` 已备）。
- 首次 VLA 请求需加载 30B 模型（约 30–60 秒），后续常驻。
- 控制台音频录音依赖浏览器麦克风权限，需 HTTPS 或 localhost；局域网 HTTP 下 Chrome 可能拒绝 `getUserMedia`（可用文本指令替代）。

生成时间：2026-12-07 | 平台：DGX Spark `spark-a8d2` (192.168.1.78)
