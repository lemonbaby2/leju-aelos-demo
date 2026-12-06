#!/usr/bin/env python3
"""Isaac Sim 启动后执行：乐聚 Aelos 官方本体 + VLA 决策驱动的关节动画。

关节角来自 LET-HumanMotion-Aelos 官方 CSV（qpos[7:23]），
经 USD PhysicsDriveAPI 的 drive:targetPos 写入 16 个 PhysicsRevoluteJoint。
VLA 决策通过控制台 /vla 接口得到动作 key，再播放对应官方轨迹。
"""
import asyncio
import json
import os
import time

import numpy as np
import omni.usd
from pxr import Usd, Sdf

ROOT = "/home/nvidia/leju_sim/LET-HumanMotion-Aelos"
USD = "/home/nvidia/leju_sim/out/aelos_isaac.usd/aelos/aelos.usda"
STATE_FILE = "/home/nvidia/leju_sim/out/isaac_vla_state.json"

ACTIONS = {
    "walk": "Locomotion/Basic_Gait",
    "bow": "Emotion_Social/Bowing",
    "heart": "Emotion_Social/Symbolic Gestures_eg_Heart",
    "crawl": "Ground_Motion/Bear_Crawling",
    "prone": "Ground_Motion/Military_Prone_Crawling",
    "dance": "Dance/D0325_Little Apple",
    "jump": "Jumping/Jumping_Movements",
    "wushu": "Wushu/Tai_Chi1",
    "wave": "Emotion_Social/Waving",
    "balance": "Balance/Balance_and_Stability_Control",
}
JOINTS = ["jointRarm1", "jointRarm2", "jointRarm3",
          "jointLarm1", "jointLarm2", "jointLarm3",
          "jointRleg1", "jointRleg2", "jointRleg3", "jointRleg4", "jointRleg5",
          "jointLleg1", "jointLleg2", "jointLleg3", "jointLleg4", "jointLleg5"]

ctx = omni.usd.get_context()
ctx.open_stage(USD)
stage = ctx.get_stage()

joints = []
for n in JOINTS:
    p = stage.GetPrimAtPath("/Aelos/Physics/" + n)
    if p.IsValid():
        attr = p.GetAttribute("drive:targetPos")
        if not attr.IsValid() or not attr.GetTypeName():
            attr = p.CreateAttribute("drive:targetPos", Sdf.ValueTypeNames.Float)
        attr.Set(0.0)
        joints.append((n, attr))
print("[ISAAC_VLA] joints=%d" % len(joints), flush=True)


def load_track(key):
    d = os.path.join(ROOT, ACTIONS.get(key, ACTIONS["walk"]))
    files = sorted(os.path.join(r, f) for r, _, fs in os.walk(d)
                   for f in fs if f.endswith(".csv"))
    raw = np.loadtxt(files[0], delimiter=",", dtype=np.float64)
    if raw.ndim == 1:
        raw = raw[None, :]
    q = np.zeros((raw.shape[0], 23))
    q[:, :3] = raw[:, :3]
    q[:, 3] = raw[:, 6]
    q[:, 4:7] = raw[:, 3:6]
    q[:, 7:13] = raw[:, 17:23]
    q[:, 13:23] = raw[:, 7:17]
    return q, os.path.basename(files[0])


async def animate():
    key = "walk"
    q, src = load_track(key)
    idx = 0
    last_key = key
    while True:
        # 读取外部 VLA 决策（控制台写入 state 文件）
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                want = json.load(f).get("action", key)
        except Exception:
            want = key
        if want in ACTIONS and want != last_key:
            key = want
            q, src = load_track(key)
            idx = 0
            last_key = key
            print("[ISAAC_VLA] VLA -> %s (%s)" % (key, src), flush=True)

        angles = q[idx % q.shape[0], 7:23]
        for (name, attr), a in zip(joints, angles):
            attr.Set(float(a))
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"action": key, "label": key, "frame": idx,
                       "total": int(q.shape[0]), "source": src,
                       "ts": time.time()}, f, ensure_ascii=False)
        idx += 1
        await asyncio.sleep(1.0 / 24.0)


asyncio.ensure_future(animate())
print("[ISAAC_VLA] animation loop started", flush=True)
