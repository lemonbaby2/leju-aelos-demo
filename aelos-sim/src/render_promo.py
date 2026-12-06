#!/usr/bin/env python3
"""乐聚 Aelos 官方动作 20 类 -> 4 分钟宣传片帧序列（960x540, 24fps）。

所有动作均来自 LET-HumanMotion-Aelos 官方 CSV，不生成任何新动作。
每类 288 帧 = 12 秒；20 类 = 5760 帧 = 240.000 秒。
画面叠加中文动作标题与序号，便于宣传片直接使用。
"""
import os, time
import numpy as np
import mujoco
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/leju_sim/LET-HumanMotion-Aelos")
OUT = os.path.expanduser("~/leju_sim/out/promo_frames")
os.makedirs(OUT, exist_ok=True)

ORIG = os.path.join(ROOT, "scripts/robot/xml/aelos.xml")
XML = os.path.join(os.path.dirname(ORIG), "aelos_promo_cam.xml")
src = open(ORIG, encoding="utf-8").read()
if "<camera " not in src:
    cam = '<camera name="render_cam" mode="fixed" pos="0.9 -1.2 0.85" xyaxes="0.652 0.759 0 -0.200 0.172 0.965"/>'
    src = src.replace("<worldbody>", "<worldbody>\n    " + cam, 1)
    open(XML, "w", encoding="utf-8").write(src)

model = mujoco.MjModel.from_xml_path(XML)
data = mujoco.MjData(model)
W, H = 960, 540
renderer = mujoco.Renderer(model, height=H, width=W)

# (中文标题, 官方类别目录)
ACTS = [
    ("行走",        "Locomotion/Basic_Gait"),
    ("小跑",        "Locomotion/Running"),
    ("鞠躬",        "Emotion_Social/Bowing"),
    ("比心",        "Emotion_Social/Symbolic Gestures_eg_Heart"),
    ("握手",        "Emotion_Social/Handshake"),
    ("挥手",        "Emotion_Social/Waving"),
    ("爬行",        "Ground_Motion/Bear_Crawling"),
    ("俯卧爬行",    "Ground_Motion/Military_Prone_Crawling"),
    ("瑜伽",        "Balance/Yoga"),
    ("小苹果",      "Dance/D0325_Little Apple"),
    ("玩球",        "Object_Interaction/Ball_Control"),
    ("投篮",        "Object_Interaction/Basketball_Throw"),
    ("勾拳",        "Combat/Hook_Punch"),
    ("格挡",        "Combat/Blocking"),
    ("跳跃",        "Jumping/Jumping_Movements"),
    ("太极",        "Wushu/Tai_Chi1"),
    ("平衡",        "Balance/Balance_and_Stability_Control"),
    ("谢幕",        "Performance/Curtain_Call"),
    ("起身",        "Ground_Motion/Get_Up"),
    ("手臂画",      "Performance/Arm_Trajectory_Drawing"),
]
PER = 288  # 12s @ 24fps
FPS = 24

FONT_PATH = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
try:
    f_title = ImageFont.truetype(FONT_PATH, 34)
    f_sub = ImageFont.truetype(FONT_PATH, 16)
    f_num = ImageFont.truetype(FONT_PATH, 20)
except Exception:
    f_title = f_sub = f_num = ImageFont.load_default()


def load_csv(path):
    raw = np.loadtxt(path, delimiter=",", dtype=np.float64)
    if raw.ndim == 1:
        raw = raw[None, :]
    T = raw.shape[0]
    q = np.zeros((T, 23))
    q[:, 0:3] = raw[:, 0:3]
    q[:, 3] = raw[:, 6]
    q[:, 4:7] = raw[:, 3:6]
    q[:, 7:13] = raw[:, 17:23]
    q[:, 13:23] = raw[:, 7:17]
    return q


def find_csv(rel):
    d = os.path.join(ROOT, rel)
    files = sorted(p for p in
                   (os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith(".csv")))
    return files[0] if files else None


def overlay(img, title, cat, idx):
    """前 4 秒叠加标题，全程叠加角标。"""
    a = Image.fromarray(img).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    if idx < 96:
        alpha = int(210 * min(1.0, (96 - idx) / 24.0))
        dr.rectangle([0, H - 132, W, H - 58], fill=(8, 14, 26, alpha))
        dr.text((30, H - 118), title, font=f_title, fill=(232, 238, 248, min(255, alpha + 40)))
        dr.text((32, H - 76), "LET-HumanMotion-Aelos / " + cat.split("/")[0],
                font=f_sub, fill=(147, 161, 184, min(255, alpha + 20)))
    # 右上角序号
    dr.rounded_rectangle([W - 130, 18, W - 22, 54], radius=10, fill=(8, 14, 26, 170))
    dr.text((W - 116, 26), "%02d / 20" % (idx // PER + 1), font=f_num, fill=(77, 163, 255, 255))
    # 底部进度条
    prog = (idx + 1) / (PER * len(ACTS))
    dr.rectangle([0, H - 5, int(W * prog), H], fill=(77, 163, 255, 220))
    a = Image.alpha_composite(a, layer)
    return np.asarray(a.convert("RGB"))


t0 = time.time()
manifest = []
for ci, (label, rel) in enumerate(ACTS):
    csv = find_csv(rel)
    if not csv:
        print("MISSING", rel, flush=True)
        continue
    q = load_csv(csv)
    T = q.shape[0]
    picks = [int(i * (T - 1) / (PER - 1)) for i in range(PER)]
    print("[%02d/20] %s  %s  T=%d" % (ci + 1, label, os.path.basename(csv), T), flush=True)
    for j, pi in enumerate(picks):
        data.qpos[:] = q[pi]
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera="render_cam")
        frame = overlay(renderer.render(), label, rel, j)
        Image.fromarray(frame).save(os.path.join(OUT, "p%02d_%04d.png" % (ci, j)), optimize=True)
    manifest.append("%s\t%s\tT=%d\tframes=%d" % (label, os.path.relpath(csv, ROOT), T, PER))
    print("    elapsed %.1fs" % (time.time() - t0), flush=True)

with open(os.path.join(OUT, "manifest.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(manifest) + "\n")
print("ALL DONE frames=%d elapsed=%.1fs" % (len(manifest) * PER, time.time() - t0), flush=True)
