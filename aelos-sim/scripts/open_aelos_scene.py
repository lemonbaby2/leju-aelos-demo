#!/usr/bin/env python3
"""Isaac Sim 启动后执行：打开乐聚 Aelos USD 场景并调整视角。"""
import omni.usd
from omni.kit.commands import execute

USD = "/home/nvidia/leju_sim/out/aelos_isaac.usd/aelos/aelos.usda"

ctx = omni.usd.get_context()
ok = ctx.open_stage(USD)
print("OPEN_STAGE_RESULT", ok, flush=True)
print("STAGE_URL", ctx.get_stage_url(), flush=True)
