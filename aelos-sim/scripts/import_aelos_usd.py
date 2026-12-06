#!/usr/bin/env python3
"""用 Isaac Sim 官方 URDFImporter 把乐聚 Aelos 官方本体转成 USD 场景。"""
import os
from isaacsim import SimulationApp

simulation_app = SimulationApp({"headless": True})

from isaacsim.asset.importer.urdf import URDFImporter, URDFImporterConfig

URDF = "/home/nvidia/leju_sim/LET-HumanMotion-Aelos/scripts/robot/urdf/aelos.urdf"
USD = "/home/nvidia/leju_sim/out/aelos_isaac.usd"

cfg = URDFImporterConfig(
    usd_path=USD,
    merge_fixed_joints=True,
    fix_base=False,
    robot_type="Manipulator",
)
cfg.urdf_path = URDF
importer = URDFImporter()
importer.config = cfg
result = importer.import_urdf()
print("IMPORT_RESULT", result, flush=True)
print("USD_EXISTS", os.path.exists(USD), os.path.getsize(USD) if os.path.exists(USD) else 0, flush=True)

simulation_app.close()
