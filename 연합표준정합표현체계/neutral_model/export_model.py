"""읽은 중립 모델을 JSON 파일 하나로 내보낸다.

파이썬을 쓰지 못하는 시뮬레이터(예: MATLAB)나 내장 파이썬의 버전이 맞지 않는 시뮬레이터는
이 파일을 읽으면 된다. 값은 이미 중립 단위(m, deg, kg)와 쿼터니언으로 환산되어 있다.
이 파일은 AAS 에서 언제든 다시 만들 수 있는 사본이다. 값을 고칠 때는 AAS 를 고치고 다시 내보낸다.

JSON 의 구성은 AAS 와 같다
    simulation : 범위, 시뮬레이터, 배치. 배치는 유닛을 코드로 가리킨다
    layout     : 공간. 구조물, 구역, 복도
    resource   : 풀. 카테고리마다 가용한 유닛의 코드
    units      : 유닛 코드마다 그 유닛의 세부 내용 (Robot, Transport 등의 Submodel 에서 읽은 것)

실행:  python export_model.py <AASX 폴더> <Simulation 이름> <만들 JSON 경로>
"""
import json
import sys

from simulation_model import read_simulation


def export_model(aasx_folder, simulation_id, json_path):
    simulation = read_simulation(aasx_folder, simulation_id)
    layout = simulation.pop("layout")
    pool = simulation.pop("resource")
    units = {}
    for placement in simulation["placements"]:
        unit = placement.pop("unit")
        if unit is not None:
            units[unit["id"]] = unit
    document = {
        "simulation": simulation,
        "layout": layout,
        "resource": None if pool is None else {name: [unit["code"] for unit in unit_list]
                                               for name, unit_list in pool["categories"].items()},
        "units": units,
    }
    with open(json_path, "w", encoding="utf-8") as output:
        json.dump(document, output, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    export_model(sys.argv[1], sys.argv[2], sys.argv[3])
