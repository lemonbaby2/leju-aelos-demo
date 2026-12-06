#!/usr/bin/env python3
"""Aelos 官方本体 + 动作 CSV -> 离屏渲染帧序列（无需 GUI 窗口）。
用法: python render_aelos.py <csv_path> <out_dir> <prefix> [frame_step]
"""
import sys, os, re
import numpy as np
import mujoco
from PIL import Image

CSV = sys.argv[1]
OUT = sys.argv[2]
PREFIX = sys.argv[3]
STEP = int(sys.argv[4]) if len(sys.argv) > 4 else 40

ROOT = os.path.expanduser("~/leju_sim/LET-HumanMotion-Aelos")
ORIG = os.path.join(ROOT, "scripts/robot/xml/aelos.xml")
os.makedirs(OUT, exist_ok=True)

# 复制官方 XML，仅注入一台自由相机（不改官方原文件）
XML = os.path.join(os.path.dirname(ORIG), "aelos_render.xml")
src = open(ORIG, encoding="utf-8").read()
if "<camera " not in src:
    cam_block = '<camera name="render_cam" mode="targetbody" target="robot_base" pos="0.62 -0.95 1.15"/>'
    if "<worldbody>" in src:
        src = src.replace("<worldbody>", "<worldbody>\n    " + cam_block, 1)
    else:
        src = src.replace("<mujoco", "<mujoco", 1)
        src = re.sub(r"(<compiler[^>]*/>)", r"\1\n  " + cam_block, src, count=1)
    open(XML, "w", encoding="utf-8").write(src)

raw = np.loadtxt(CSV, delimiter=",", dtype=np.float64)
if raw.ndim == 1:
    raw = raw[None, :]
assert raw.shape[1] == 23, f"expected 23 cols, got {raw.shape}"

T = raw.shape[0]
qpos = np.zeros((T, 23), dtype=np.float64)
qpos[:, 0:3] = raw[:, 0:3]
qpos[:, 3] = raw[:, 6]
qpos[:, 4:7] = raw[:, 3:6]
qpos[:, 7:13] = raw[:, 17:23]
qpos[:, 13:23] = raw[:, 7:17]

model = mujoco.MjModel.from_xml_path(XML)
data = mujoco.MjData(model)
renderer = mujoco.Renderer(model, height=720, width=960)

idx = 0
for f in range(0, T, STEP):
    data.qpos[:] = qpos[f]
    mujoco.mj_forward(model, data)
    renderer.update_scene(data, camera="render_cam")
    frame = renderer.render()
    path = os.path.join(OUT, f"{PREFIX}_{idx:03d}.png")
    Image.fromarray(frame).save(path)
    idx += 1

print(f"OK {PREFIX}: nq={model.nq} frames_in={T} rendered={idx} step={STEP}")
