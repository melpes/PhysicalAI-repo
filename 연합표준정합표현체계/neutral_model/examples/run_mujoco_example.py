"""AASX 폴더의 Simulation 을 읽어 MuJoCo 장면 파일을 만든다.

실행:  python run_mujoco_example.py <AASX 폴더> <Simulation 이름> <만들 MJCF 경로>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mujoco_api
from scene_builder import build_scene
from simulation_model import read_simulation


def main(aasx_folder, simulation_id, mjcf_path):
    mujoco_api.OUTPUT_PATH = mjcf_path
    build_scene(read_simulation(aasx_folder, simulation_id), mujoco_api)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
