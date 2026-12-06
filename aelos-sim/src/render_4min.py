#!/usr/bin/env python3
"""乐聚 Aelos 官方动作 10 大类 -> 4 分钟仿真视频帧（固定相机）。
从 LET-HumanMotion-Aelos 每大类取 1 条 CSV，均匀采样 576 帧（24fps×24s），
共 10×576=5760 帧 -> 240 秒。所有动作均来自官方数据集，不生成新动作。
"""
import os, sys, re, time
import numpy as np
import mujoco
from PIL import Image

ROOT = os.path.expanduser("~/leju_sim/LET-HumanMotion-Aelos")
OUT = os.path.expanduser("~/leju_sim/out/video_frames")
os.makedirs(OUT, exist_ok=True)

ORIG = os.path.join(ROOT, "scripts/robot/xml/aelos.xml")
XML = os.path.join(os.path.dirname(ORIG), "aelos_fixedcam.xml")
src = open(ORIG, encoding="utf-8").read()
if "<camera " not in src:
    cam = '<camera name="render_cam" mode="fixed" pos="0.9 -1.2 0.85" xyaxes="0.652 0.759 0 -0.200 0.172 0.965"/>'
    src = src.replace("<worldbody>", "<worldbody>\n    " + cam, 1)
    open(XML, "w", encoding="utf-8").write(src)

model = mujoco.MjModel.from_xml_path(XML)
data = mujoco.MjData(model)
renderer = mujoco.Renderer(model, height=480, width=640)

CATS = ["Locomotion", "Emotion_Social", "Ground_Motion", "Object_Interaction",
        "Performance", "Dance", "Combat", "Jumping", "Wushu", "Balance"]
PER = 576
W, H = 640, 480

def load_csv(csv):
    raw = np.loadtxt(csv, delimiter=",", dtype=np.float64)
    if raw.ndim == 1: raw = raw[None, :]
    T = raw.shape[0]
    q = np.zeros((T, 23))
    q[:, 0:3] = raw[:, 0:3]
    q[:, 3] = raw[:, 6]
    q[:, 4:7] = raw[:, 3:6]
    q[:, 7:13] = raw[:, 17:23]
    q[:, 13:23] = raw[:, 7:17]
    return q

t0 = time.time()
total = 0
manifest = []
for ci, cat in enumerate(CATS):
    d = os.path.join(ROOT, cat)
    files = sorted([os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith(".csv")])
    if not files:
        print(f"SKIP {cat}: no csv", flush=True); continue
    csv = files[0]
    q = load_csv(csv)
    T = q.shape[0]
    picks = [int(i * (T - 1) / (PER - 1)) for i in range(PER)]
    print(f"[{ci+1}/10] {cat}: {os.path.basename(csv)} T={T} -> {PER} frames", flush=True)
    for j, pi in enumerate(picks):
        data.qpos[:] = q[pi]
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera="render_cam")
        frame = renderer.render()
        name = f"{ci:02d}_{j:04d}.png"
        Image.fromarray(frame).save(os.path.join(OUT, name), optimize=True)
        total += 1
    manifest.append((cat, os.path.relpath(csv, ROOT), T, PER))
    print(f"    done in {time.time()-t0:.1f}s total_frames={total}", flush=True)

with open(os.path.join(OUT, "manifest.txt"), "w", encoding="utf-8") as f:
    for cat, csv, T, PER_ in manifest:
        f.write(f"{cat}\t{csv}\tT={T}\tframes={PER_}\n")
print(f"ALL DONE frames={total} elapsed={time.time()-t0:.1f}s", flush=True)
