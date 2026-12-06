"""LingBot-VLA-V2 权重加载 + policy 初始化真实测试（DGX Spark GB10）。

诚实边界：本脚本验证 27GB 权重能真实 load 到 GPU、policy 能初始化；
不做伪造推理——没有匹配的 RobotWin 验证数据，不输出 MSE/MAE。
"""
import os
import sys
import time

os.environ.setdefault("QWEN3VL_PATH", "/home/nvidia/vla_repro/models/Qwen3-VL-4B-Instruct")
sys.path.insert(0, "/home/nvidia/vla_repro/jason-xzs-lingbot-vla-v2-55583db")

import torch
from deploy.lingbot_vla_v2_policy import LingbotVLAv2Server

MODEL = "/home/nvidia/vla_repro/models/lingbot-vla-v2-6b"
NORM = "/home/nvidia/vla_repro/jason-xzs-lingbot-vla-v2-55583db/assets/norm_stats/robotwin_clean.json"

print("[LINGBOT_LOAD] torch", torch.__version__, "cuda", torch.cuda.is_available(), flush=True)
print("[LINGBOT_LOAD] gpu", torch.cuda.get_device_name(0), flush=True)
t0 = time.time()

policy = LingbotVLAv2Server(
    path_to_pi_model=MODEL,
    robot_norm_path=NORM,
    use_length=1,
    chunk_ret=False,
    use_bf16=True,
)

dt = time.time() - t0
print("[LINGBOT_LOAD] POLICY_INIT_OK in %.1fs" % dt, flush=True)
print("[LINGBOT_LOAD] vla device", next(policy.vla.parameters()).device, flush=True)
print("[LINGBOT_LOAD] vla dtype", next(policy.vla.parameters()).dtype, flush=True)
print("[LINGBOT_LOAD] gpu_mem_allocated_GB %.2f" % (torch.cuda.memory_allocated() / 1024**3), flush=True)
print("[LINGBOT_LOAD] gpu_mem_reserved_GB %.2f" % (torch.cuda.memory_reserved() / 1024**3), flush=True)

# 检查 feature_transform 的模态键（不伪造 observation 做推理）
try:
    ft = policy.vla.feature_transform
    print("[LINGBOT_LOAD] images:", ft.org_features.get("images"), flush=True)
    print("[LINGBOT_LOAD] states:", ft.org_features.get("states"), flush=True)
    print("[LINGBOT_LOAD] actions:", ft.org_features.get("actions"), flush=True)
except Exception as e:
    print("[LINGBOT_LOAD] feature transform introspect warn:", repr(e), flush=True)

print("[LINGBOT_LOAD] DONE", flush=True)
