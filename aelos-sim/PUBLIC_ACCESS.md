# 乐聚 Aelos 仿真控制台 · 公网访问说明

**部署时间**：2026-12-07 00:50
**宿主机**：DGX Spark `spark-a8d2`（192.168.1.78 / Tailscale 100.97.27.19）
**服务进程**：pid 1862864，监听 `0.0.0.0:8400`

---

## 一、访问地址

| 通道 | 地址 | 适用场景 |
|---|---|---|
| **公网（主）** | `https://spark-a8d2.tail83f79e.ts.net/aelos/` | 任意网络、手机、异地演示 |
| 局域网直连 | `http://192.168.1.78:8400/` | 现场最稳、零延迟 |
| Tailscale 内网 | `http://100.97.27.19:8400/` | 已装 Tailscale 的设备 |

公网走 **Tailscale Funnel**，复用 443 端口已有配置，仅新增一条路径映射：

```
https://spark-a8d2.tail83f79e.ts.net (Funnel on)
|-- /           proxy 127.0.0.1:18910
|-- /dgx        proxy 127.0.0.1:18940
|-- /mjgz       proxy 127.0.0.1:8126
|-- /video      proxy 127.0.0.1:19500
|-- /aelos      proxy 127.0.0.1:8400     ← 本次新增
|-- /zhitu      proxy 127.0.0.1:18930
|-- /frozen     proxy 127.0.0.1:8084
|-- /ros2-lab   proxy 127.0.0.1:38431
|-- /ros2-class proxy 127.0.0.1:38421
```

**未新增端口、未改动任何既有映射**，配置已备份至
`/home/nvidia/tailscale_serve_backup_20261207_005039.txt`。

---

## 二、公网实测结果

| 项目 | 结果 |
|---|---|
| `GET /aelos/` | 200 · text/html · 10,661 B · 2.3–4.0 s |
| `GET /aelos/state` | 200 · JSON · 帧号正常递增 |
| `GET /aelos/actions` | 200 · 10 类动作全返回 |
| `GET /aelos/frame.jpg` | 200 · image/jpeg · 14.8 KB · 2.7 s |
| `GET /aelos/stream` | 200 · multipart MJPEG · 6 s 收到 1.03 MB（约 1.4 Mbps，真实流式非缓冲） |
| `POST /aelos/action/dance` | 200 · `{"ok":true,"label":"跳舞"}` · 2.6 s |
| `POST /aelos/vla`（跳个舞） | 200 · 决策 `dance` · 10.7 s |

---

## 三、为公网做的三项改造

1. **路径前缀兼容**
   FastAPI 中间件自动剥离 `/aelos` 前缀，`/aelos/state` 与 `/state` 均可访问；
   前端所有请求改为基于 `location.pathname` 计算的相对基址，挂在任意前缀下都不会 404。

2. **MJPEG 反缓冲**
   响应头补 `X-Accel-Buffering: no`、`Cache-Control: no-store`，帧间带 `Content-Length`；
   实测公网可流式输出，未被代理攒包。

3. **快照降级备胎**
   新增 `GET /frame.jpg` 单帧接口。前端若 4 秒内未收到 MJPEG 首帧，
   自动切换为 10fps 快照轮询，画面上方"通道"徽章同步显示当前模式。

---

## 四、启停与排障

```bash
# 在 DGX 上
bash ~/leju_sim/start_console.sh status     # 查看状态
bash ~/leju_sim/start_console.sh restart    # 重启
bash ~/leju_sim/start_console.sh stop       # 停止

# 公网映射（已生效，无需重复执行）
tailscale funnel --bg --set-path /aelos 8400
tailscale funnel status                      # 核对路径
```

日志：`/home/nvidia/leju_sim/console/server.log`

---

## 五、已知限制

- **公网首屏延迟 2–4 秒**：Tailscale Funnel 走中继 + 首次 TLS 握手，属正常；局域网直连无此延迟。
- **`*.ts.net` 域名在部分国内网络下可能被 DNS 污染**。若打不开，改用局域网地址，
  或另建 cloudflared 隧道换域名。
- **语音功能需浏览器授权麦克风**，且必须 HTTPS（公网地址已满足；局域网 http 下浏览器会禁用录音）。
- **VLA 单次推理 10–20 秒**：Ollama `qwen3-vl:30b-a3b-instruct` 在 GB10 上的正常耗时，页面已加"推理中"提示。
- **`/frozen` 路径 502 属既有问题**：8084 端口本就无服务监听，与本次改动无关。
- 控制台为**只读演示 + 动作切换**，不写任何生产数据，不影响 26 个生产容器与 SOP console（pid 1546983）。
