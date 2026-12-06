#!/usr/bin/env python3
"""乐聚 Aelos 仿真控制台 —— 语音交互 + VLA 决策 + 实时渲染。

架构：独立渲染线程持续产出最新 JPEG，HTTP 只读缓存，避免锁竞争。
公网适配：支持反向代理路径前缀（/aelos）、MJPEG 反缓冲头、JPEG 快照备胎。
"""
import os, io, json, time, threading, subprocess, tempfile
from pathlib import Path

import numpy as np
import mujoco
import requests
from PIL import Image
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import StreamingResponse, HTMLResponse, JSONResponse, Response
import uvicorn

ROOT = Path.home() / "leju_sim/LET-HumanMotion-Aelos"
XML_ORIG = ROOT / "scripts/robot/xml/aelos.xml"
XML = ROOT / "scripts/robot/xml/aelos_console_cam.xml"
OLLAMA = "http://127.0.0.1:11434"
VLM_MODEL = "qwen3-vl:30b-a3b-instruct"

# 公网挂载前缀（Tailscale Funnel /aelos → 8400）。请求若带此前缀则剥离。
URL_PREFIX = "/aelos"

# 注入跟随相机（不改官方原文件）
_src = XML_ORIG.read_text(encoding="utf-8")
if 'name="console_cam"' not in _src:
    _cam = '<camera name="console_cam" mode="targetbody" target="robot_base" pos="0.55 -0.85 1.05"/>'
    _src = _src.replace("<worldbody>", "<worldbody>\n    " + _cam, 1)
    XML.write_text(_src, encoding="utf-8")

ACTIONS = {
    "walk":    ("行走",   "Locomotion/Action_Transition(Walk_Jump_Climb_Walk)/Take_064_HuangMingXuan_to_soma_ZYX.csv"),
    "bow":     ("鞠躬",   "Emotion_Social/Bowing/Take_185_CaiZhaiJun_to_soma_ZYX.csv"),
    "crawl":   ("爬行",   "Ground_Motion/Bear_Crawling/Take_223_HuangMingXuan_to_soma_ZYX.csv"),
    "ball":    ("玩球",   "Object_Interaction/Ball_Control/Take_488_BaiBing_to_soma_ZYX.csv"),
    "draw":    ("手臂画", "Performance/Arm_Trajectory_Drawing/Take_192_gaoyinuo_to_soma_ZYX.csv"),
    "dance":   ("跳舞",   "Dance/D0324_Happy Worship/Take_084_Skeleton1_to_soma_ZYX.csv"),
    "block":   ("格挡",   "Combat/Blocking/Take_314_FanJiaWei_to_soma_ZYX.csv"),
    "jump":    ("跳跃",   "Jumping/Jumping_Movements/Take_269_BaiHanYue_to_soma_ZYX.csv"),
    "wushu":   ("武术",   "Wushu/Basic_Fist/Take_017_nan_to_soma_ZYX.csv"),
    "balance": ("平衡",   "Balance/Balance_and_Stability_Control/Take_293_BaiHanYue_to_soma_ZYX.csv"),
}

model = None
data = None
renderer = None

state = {"action": "walk", "frame": 0, "label": "行走", "total": 0, "tracks": {}}
qpos_cache = {}
_latest = {"jpeg": b"", "ts": 0.0, "seq": 0}
_state_lock = threading.Lock()


def load_track(key):
    if key in qpos_cache:
        return qpos_cache[key]
    raw = np.loadtxt(str(ROOT / ACTIONS[key][1]), delimiter=",", dtype=np.float64)
    if raw.ndim == 1:
        raw = raw[None, :]
    T = raw.shape[0]
    q = np.zeros((T, 23))
    q[:, 0:3] = raw[:, 0:3]
    q[:, 3] = raw[:, 6]
    q[:, 4:7] = raw[:, 3:6]
    q[:, 7:13] = raw[:, 17:23]
    q[:, 13:23] = raw[:, 7:17]
    qpos_cache[key] = q
    return q


for k in ACTIONS:
    try:
        state["tracks"][k] = load_track(k).shape[0]
    except Exception:
        state["tracks"][k] = 0


def render_loop():
    """独立渲染线程：EGL 上下文必须在本线程创建，故 model/data/renderer 全在此初始化。"""
    global model, data, renderer
    model = mujoco.MjModel.from_xml_path(str(XML_ORIG))
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, height=480, width=640)

    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultCamera(cam)
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.distance = 1.15
    cam.azimuth = 135.0
    cam.elevation = -12.0
    hips_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "site_hips")

    while True:
        try:
            with _state_lock:
                key = state["action"]
                idx = state["frame"]
                q = load_track(key)
                T = q.shape[0]
                i = idx % T
                state["frame"] = (i + 1) % T
                state["total"] = T
            data.qpos[:] = q[i]
            mujoco.mj_forward(model, data)
            if hips_id >= 0:
                cam.lookat[:] = data.site_xpos[hips_id]
            else:
                cam.lookat[:] = [data.qpos[0], data.qpos[1], 0.35]
            renderer.update_scene(data, camera=cam)
            img = renderer.render()
            buf = io.BytesIO()
            Image.fromarray(img).save(buf, format="JPEG", quality=72)
            _latest["jpeg"] = buf.getvalue()
            _latest["ts"] = time.time()
            _latest["seq"] += 1
            time.sleep(1.0 / 25.0)
        except Exception as e:
            _latest["err"] = repr(e)[:200]
            time.sleep(0.3)


threading.Thread(target=render_loop, daemon=True).start()

app = FastAPI(title="Aelos Sim Console")


@app.middleware("http")
async def strip_prefix(request, call_next):
    """兼容反向代理是否剥离路径前缀：/aelos/xxx 与 /xxx 均可用。"""
    p = request.scope.get("path", "")
    if p == URL_PREFIX or p.startswith(URL_PREFIX + "/"):
        np_ = p[len(URL_PREFIX):] or "/"
        request.scope["path"] = np_
        request.scope["raw_path"] = np_.encode()
    return await call_next(request)


def mjpeg_gen():
    last_seq = -1
    while True:
        seq = _latest["seq"]
        j = _latest["jpeg"]
        if j and seq != last_seq:
            last_seq = seq
            yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                   + str(len(j)).encode() + b"\r\n\r\n" + j + b"\r\n")
        time.sleep(1.0 / 25.0)


@app.get("/stream")
def stream():
    return StreamingResponse(
        mjpeg_gen(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.get("/frame.jpg")
def frame():
    """单帧快照：MJPEG 被代理缓冲时的降级通道。"""
    j = _latest["jpeg"]
    if not j:
        return JSONResponse({"ok": False, "reason": "no frame yet"}, status_code=503)
    return Response(content=j, media_type="image/jpeg",
                    headers={"Cache-Control": "no-store"})


@app.get("/actions")
def actions():
    return JSONResponse([{"key": k, "label": v[0], "frames": state["tracks"].get(k, 0)}
                         for k, v in ACTIONS.items()])


@app.post("/action/{key}")
def set_action(key: str):
    if key not in ACTIONS:
        return JSONResponse({"ok": False, "error": "unknown action"}, status_code=400)
    with _state_lock:
        state["action"] = key
        state["frame"] = 0
        state["label"] = ACTIONS[key][0]
    return {"ok": True, "action": key, "label": ACTIONS[key][0]}


@app.get("/state")
def get_state():
    return {"action": state["action"], "label": state["label"],
            "frame": state["frame"], "total": state["total"],
            "fps_age": round(time.time() - _latest["ts"], 2) if _latest["ts"] else -1,
            "seq": _latest["seq"],
            "err": _latest.get("err", "")}


def whisper_transcribe(path):
    py = "/home/nvidia/isaacsim-venv/bin/python"
    code = (
        "import whisper,sys,json\n"
        "m=whisper.load_model('small', device='cpu')\n"
        "r=m.transcribe(sys.argv[1], language='zh')\n"
        "print(json.dumps({'text':r['text']}, ensure_ascii=False))\n"
    )
    p = subprocess.run([py, "-c", code, path], capture_output=True, text=True, timeout=240)
    if p.returncode != 0:
        return None, p.stderr[-300:]
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])["text"].strip(), None
    except Exception as e:
        return None, str(e)


VLA_PROMPT = """你是机器人动作决策器。用户指令：{text}
可选动作：{opts}
只输出一个动作 key，不要解释。"""


def vla_decide(text):
    opts = ", ".join(f"{k}({v[0]})" for k, v in ACTIONS.items())
    try:
        r = requests.post(f"{OLLAMA}/api/generate", json={
            "model": VLM_MODEL, "prompt": VLA_PROMPT.format(text=text, opts=opts),
            "stream": False, "options": {"temperature": 0.1, "num_predict": 20}
        }, timeout=120)
        out = r.json().get("response", "").strip()
        low = out.lower()
        for k in ACTIONS:
            if k in low:
                return k, out
        return None, out
    except Exception as e:
        return None, f"VLA error: {e}"


def apply_action(key):
    with _state_lock:
        state["action"] = key
        state["frame"] = 0
        state["label"] = ACTIONS[key][0]


@app.post("/voice")
async def voice(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as f:
        f.write(await file.read())
        path = f.name
    wav = path + ".wav"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", path, "-ar", "16000", "-ac", "1", wav],
                   capture_output=True)
    text, err = whisper_transcribe(wav if os.path.exists(wav) else path)
    for p in (path, wav):
        if os.path.exists(p):
            os.unlink(p)
    if not text:
        return JSONResponse({"ok": False, "stage": "asr", "error": err}, status_code=500)
    key, raw = vla_decide(text)
    if not key:
        return JSONResponse({"ok": False, "stage": "vla", "text": text, "raw": raw}, status_code=422)
    apply_action(key)
    return {"ok": True, "text": text, "action": key, "label": ACTIONS[key][0]}


@app.post("/vla")
async def vla(text: str = Form(...)):
    key, raw = vla_decide(text)
    if not key:
        return JSONResponse({"ok": False, "raw": raw}, status_code=422)
    apply_action(key)
    return {"ok": True, "text": text, "action": key, "label": ACTIONS[key][0]}


@app.get("/", response_class=HTMLResponse)
def index():
    return (Path(__file__).parent / "console.html").read_text(encoding="utf-8")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8400, log_level="warning")
