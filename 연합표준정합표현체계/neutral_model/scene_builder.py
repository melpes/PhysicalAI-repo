"""Simulation 의 중립 모델을 시뮬레이터에 만든다.

이 파일은 시뮬레이터와 무관하다. 무엇을 어떤 순서로 만들지만 정하고,
실제로 만드는 일은 api 가 한다. api 는 simulator_api.py 와 같은 이름의 동작을 가진 모듈이다.

공간(구조물)은 Simulation 이 가리키는 Layout 에서, 유닛과 놓인 자리는 Simulation 의 배치에서 온다.
풀에 등록되지 않은 코드의 배치는 세부 내용이 없으므로 만들지 않는다.

사용 예
    import mujoco_api
    from simulation_model import read_simulation
    from scene_builder import build_scene

    simulation = read_simulation("instances", "Simulation_01")
    build_scene(simulation, mujoco_api)
"""


def build_unit(placement, api):
    unit = placement["unit"]
    mount = unit["mount"]
    api.add_unit(unit["id"], unit["category"], unit["base_link"], mount["type"],
                 placement["position"], placement["orientation"], mount["max_velocity"], mount["effective_region"])
    for visual in unit["visuals"]:
        api.add_link(unit["id"], visual["link"], visual["type"], visual["size"],
                     visual["position"], visual["orientation"], visual["color"])
    for joint in unit["joints"]:
        api.add_joint(unit["id"], joint["id"], joint["type"], joint["parent"], joint["child"],
                      joint["position"], joint["orientation"], joint["axis"],
                      joint["effective_lower"], joint["effective_upper"], joint["velocity"])
    for frame in unit["frames"]:
        api.add_frame(unit["id"], frame["id"], frame["parent"], frame["position"], frame["orientation"])


def build_scene(simulation, api):
    """simulation 이 가리키는 Layout 의 구조물과, 배치된 유닛을 api 로 만든다."""
    layout = simulation["layout"]
    api.begin_scene(simulation["id"], layout["metadata"])
    for structure in layout["structures"]:
        if structure["type"] is not None:
            api.add_structure(structure["id"], structure["category"], structure["type"], structure["size"],
                              structure["position"], structure["orientation"])
    for placement in simulation["placements"]:
        if placement["unit"] is not None:
            build_unit(placement, api)
    api.finish_scene()
