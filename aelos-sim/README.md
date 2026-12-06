# 乐聚 Aelos 人形机器人 MuJoCo 仿真与动作回放

本仓库在 **NVIDIA DGX Spark（GB10 / aarch64）** 上，用 MuJoCo 加载**乐聚 Aelos 官方本体模型**（16 自由度，含真实 STL 网格），回放 **OpenLET 官方动作数据集** `LET-HumanMotion-Aelos` 的 10 大类动作，生成 4 分钟仿真视频。

> 所有动作均直接来自官方数据集 CSV，**未生成、未篡改任何新动作**。

## 一、成果

| 文件 | 说明 |
|---|---|
| `videos/aelos_10actions_4min.mp4` | 4 分钟主视频（640×480 / 24fps / 5760 帧 / 240.000 秒） |
| `videos/aelos_10actions_4min_zoom.mp4` | 同上，裁剪放大版（760×570），机器人更清晰 |
| `assets/aelos_montage.png` | 4 套动作（行走/开心/舞蹈/武术）抽样拼图 |
| `assets/aelos_robot.tar.gz` | 官方本体资产：MuJoCo XML + URDF + 34 个 STL 网格 |
| `src/render_aelos.py` | 单条动作 CSV → 帧序列（离屏渲染） |
| `src/render_4min.py` | 10 大类各取 1 条 → 5760 帧（4 分钟） |
| `docs/action_manifest.txt` | 10 条动作的官方 CSV 路径、帧数、映射 |
| `videos/aelos_promo_4min_music.mp4` | **宣传片成片**：20 类官方动作 / 960×540 / 240.000 秒 / 原创配乐 |
| `assets/audio/promo_music.mp3` | 原创合成配乐（120BPM，Am-F-C-G，无版权风险） |
| `assets/isaac/aelos_isaac.usd/` | **Isaac Sim 场景**：官方 URDF 转换的 USD，16 自由度关节完整 |
| `screenshots/isaac_sim_aelos_final.png` | DGX Isaac Sim 6.2.0 加载乐聚本体的最终界面 |
| `console/` | 公网控制台：语音 + VLA 决策 + 实时 MJPEG |
| `PUBLIC_ACCESS.md` | 公网部署说明与实测结果 |
| `VLA_MODEL_AUDIT.md` | 五家 VLA / 世界模型核查 + LingBot 权重加载 + 2026-11 最新开源调研（十三/十四章） |
| `world_models/isaac_vla_motion.mp4` | **Isaac Sim × VLA 运动一体化**：官方本体按 VLA 决策切换官方动作（24 秒） |
| `world_models/isaac_vla_motion.py` | Isaac Sim 中读 state 文件、写 16 关节 `drive:targetPos` 的驱动脚本 |
| `scripts/lingbot_load_test.py` | LingBot 27GB 权重加载 + policy 初始化实测脚本（GB10 真实跑通） |
| `docs/CONSOLE_DEPLOY.md` | 公网控制台部署记录 |
| `docs/frames/` | MuJoCo / 控制台 / DGX 桌面 / Isaac Sim 抽样帧 |

## 二、10 大类动作（每类 24 秒，合计 240 秒）

| # | 类别 | 官方 CSV | 原始帧数 |
|---|---|---|---|
| 1 | Locomotion 行走 | `Locomotion/Action_Transition(Walk_Jump_Climb_Walk)/Take_064_...csv` | 1290 |
| 2 | Emotion_Social 情绪社交 | `Emotion_Social/Bowing/Take_185_...csv` | 1158 |
| 3 | Ground_Motion 地面动作 | `Ground_Motion/Bear_Crawling/Take_223_...csv` | 1131 |
| 4 | Object_Interaction 物体交互 | `Object_Interaction/Ball_Control/Take_488_...csv` | 955 |
| 5 | Performance 表演 | `Performance/Arm_Trajectory_Drawing/Take_192_...csv` | 737 |
| 6 | Dance 舞蹈 | `Dance/D0324_Happy Worship/Take_084_...csv` | 3514 |
| 7 | Combat 格斗 | `Combat/Blocking/Take_314_...csv` | 2774 |
| 8 | Jumping 跳跃 | `Jumping/Jumping_Movements/Take_269_...csv` | 719 |
| 9 | Wushu 武术 | `Wushu/Basic_Fist/Take_017_...csv` | 6631 |
| 10 | Balance 平衡 | `Balance/Balance_and_Stability_Control/Take_293_...csv` | 626 |

数据来源：`LET-HumanMotion-Aelos`（OpenLET，CC-BY-4.0），基于乐聚 Aelos 16 自由度骨架。

## 三、环境

- 硬件：NVIDIA DGX Spark（GB10，aarch64，121GB RAM）
- 软件：Ubuntu 24.04 + Python 3.12 + MuJoCo 4.1.0 + numpy 2.5.5 + Pillow + ffmpeg 6.1
- 无头渲染：`xvfb-run` + `MUJOCO_GL=glx` + `LIBGL_ALWAYS_SOFTWARE=1`

## 四、复现步骤

```bash
# 1. 环境
python3 -m venv venv && source venv/bin/activate
pip install mujoco numpy pillow

# 2. 下载官方数据集（CSV 是 Git LFS，必须 pull）
git clone --depth 1 https://gitcode.com/OpenLET/LET-HumanMotion-Aelos.git
cd LET-HumanMotion-Aelos && git lfs install --local && git lfs pull && cd ..

# 3. 解包本体资产（覆盖官方 robot 目录）
tar xzf assets/aelos_robot.tar.gz   # 生成 xml/ urdf/ meshes/

# 4. 单条动作渲染
export MUJOCO_GL=glx LIBGL_ALWAYS_SOFTWARE=1
xvfb-run -a -s "-screen 0 1280x960x24" python src/render_aelos.py \
  LET-HumanMotion-Aelos/Wushu/Basic_Fist/Take_017_nan_to_soma_ZYX.csv out demo 40

# 5. 4 分钟视频（10 大类各 576 帧）
xvfb-run -a -s "-screen 0 1280x960x24" python src/render_4min.py
ffmpeg -nostdin -y -framerate 24 -pattern_type glob -i 'out/video_frames/*.png' \
  -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -movflags +faststart out/aelos_10actions_4min.mp4
```

## 五、技术要点

- **CSV → qpos 映射**（官方 viewer 口径）：23 列 = root_pos(3) + root_quat(xyzw→MuJoCo 需换成 wxyz) + 16 关节角；关节顺序为**臂在前、腿在后**（`qpos[7:13]=臂, qpos[13:23]=腿`）。
- **相机**：官方 XML 无相机，渲染脚本注入一台固定相机（不修改官方原文件）。
- **离屏渲染**：MuJoCo 4.x 无 `MjCamera` 公共类，用 XML 注入相机 + `renderer.update_scene(data, camera="render_cam")` 最稳。
- **Git LFS 陷阱**：仓库 clone 后只有 1.5MB（全是 LFS 指针），必须 `git lfs pull` 才有 277MB 真实动作数据。

## 六、许可与致谢

- 动作数据与本体模型版权归乐聚机器人 / OpenLET 所有，仅用于学术研究与教学演示。
- 数据集：`LET-HumanMotion-Aelos`（CC-BY-4.0）。
- 渲染与视频合成脚本：原创，MIT。

## 七、20 类官方动作宣传片（2026-12-07 新增）

`videos/aelos_promo_4min_music.mp4`：每类 12 秒 × 20 类 = 5760 帧 = 精确 240.000 秒。
含动作中文标题、序号角标、进度条，配原创合成音乐（见 `src/make_promo_music.py`）。

| 新增动作 | 官方 CSV 类别 |
|---|---|
| 比心 | `Emotion_Social/Symbolic Gestures_eg_Heart` |
| 俯卧爬行（俯卧撑替代） | `Ground_Motion/Military_Prone_Crawling` |
| 瑜伽 / 小跑 / 握手 / 挥手 / 投篮 / 勾拳 / 太极 / 谢幕 / 起身 | 见 `out/promo_frames/manifest.txt` 口径 |

> 官方数据集 100 条 CSV 中**没有俯卧撑**，用最接近的官方"军事俯卧爬行"替代，未伪造动作。

复现：
```bash
MUJOCO_GL=egl ./venv/bin/python src/render_promo.py     # 5760 帧
./venv/bin/python src/make_promo_music.py               # 240s WAV
ffmpeg -framerate 24 -pattern_type glob -i 'out/promo_frames/p*.png' \
  -i out/promo_music.wav -c:v libx264 -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart out/aelos_promo_4min_music.mp4
```

## 八、Isaac Sim 场景

官方 URDF → USD 已转换完成并加载到 Isaac Sim 6.2.0：

```bash
# 生成 USD（headless）
OMNI_KIT_ACCEPT_EULA=YES LD_PRELOAD=/lib/aarch64-linux-gnu/libgomp.so.1 \
  /home/nvidia/isaac-env/bin/python scripts/import_aelos_usd.py

# GUI 启动并打开场景
isaacsim --exec /home/nvidia/leju_sim/open_aelos_scene.py
```

## 九、公网控制台

`https://spark-a8d2.tail83f79e.ts.net/aelos/`（Tailscale Funnel，复用 443 端口）
局域网：`http://192.168.1.78:8400/`

启动：`bash ~/leju_sim/start_console.sh restart`
功能：10 类动作切换 / Whisper 语音 / Qwen3-VL 文本决策 / MJPEG 实时画面（被代理缓冲时自动降级快照轮询）。

## 十、VLA 核查结论

**WALL-OSS 烟雾测试真跑通**：`action shape (32, 26)`，数值 -0.77 ~ 2.60。
命令见 `VLA_MODEL_AUDIT.md`。注意必须用 `wallx-env`，缺 `qwen_vl_utils`/`torchdiffeq`/`peft` 已补齐。

**LingBot 27GB 权重加载成功**（2026-12-07）：补全 pyarrow/datasets/pydantic/msgpack/websockets 等依赖 + flash-attn SDPA shim 元数据后，`POLICY_INIT_OK in 39.5s`，device `cuda:0`、dtype `bf16`、显存 11.96GB、Eager Attn 兼容 aarch64。开环推理未跑——缺 RobotWin 验证数据且 DGX 无法访问 HuggingFace，不伪造 MSE/MAE。

其余真实状态见 `VLA_MODEL_AUDIT.md`：ZERITH 需授权、FluxVLA 无 Aelos 本体支持、未来智能无可靠来源。

> 动作空间硬约束：VLA 模型输出 14~132 维带夹爪动作，Aelos 仅 16 自由度无夹爪，权重可加载 ≠ 能驱动本体。

## 十一、2026-11 最新开源模型调研（一手核实）

GR00T N1.7（官方支持 DGX Spark GB10）、Cosmos 3 Nano（16B 世界模型）、SenseNova-RoboRSI-27B、HoloBrain-0.5（UniURDF）、τ0-VLA、LingBot 全栈 2.0——许可证、权重开放状态、硬件需求、Aelos 适配性逐项列于 `VLA_MODEL_AUDIT.md` 第十四章。本地 GR00T Spark venv 已验证 `torch 2.10.0 / CUDA True / GB10 / GR00T_IMPORT_OK`，其余因 DGX 出网受限未下载权重，如实标注。

生成时间：2026-12-07 | 生成平台：DGX Spark `spark-a8d2`
