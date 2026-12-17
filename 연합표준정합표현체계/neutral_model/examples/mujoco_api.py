"""simulator_api.py 의 동작을 MuJoCo 용으로 채운 예시.

중립 모델과 동작 목록만으로 시뮬레이터의 장면을 만들 수 있는지 확인하려고 만든 것이다.
LLM 이 다른 시뮬레이터용으로 고칠 때 참고할 수 있다.

MuJoCo 는 몸체를 부모 안에 자식을 넣는 구조(MJCF)로 받으므로,
동작이 불릴 때는 값을 모아 두기만 하고 finish_scene 에서 한꺼번에 MJCF 를 만든다.

중립 규약과 MuJoCo 의 차이를 여기서 바꾼다
    상자 크기 : 중립은 전체 길이, MuJoCo 는 절반 길이
    관절 이름 : Revolute 는 hinge, Prismatic 은 slide
    평면 이동 : MuJoCo 에는 Planar 가 없으므로 slide 두 개와 hinge 하나로 나타낸다
    각도 단위 : compiler 의 angle 을 degree 로 두어 중립 값을 그대로 넣는다
길이 단위(m), 축 방향(+Z), 쿼터니언 순서(w x y z)는 MuJoCo 와 같아서 바꾸지 않는다.
"""
import xml.etree.ElementTree as ET

JOINT_TYPES = {"Revolute": "hinge", "Prismatic": "slide"}
DEFAULT_COLOR = [0.7, 0.7, 0.7, 1.0]
OUTPUT_PATH = "scene_mujoco.xml"
scene = {}


def numbers(values):
    return " ".join(str(v) for v in values)


def box_geom(parent, name, size, position, orientation, color):
    ET.SubElement(parent, "geom", {
        "name": name, "type": "box", "size": numbers(s / 2 for s in size), "pos": numbers(position),
        "quat": numbers(orientation), "rgba": numbers(DEFAULT_COLOR if color is None else color),
    })


def begin_scene(scene_id, metadata):
    scene.clear()
    scene.update({"id": scene_id, "structures": [], "units": {}})


def add_structure(structure_id, category, shape_type, size, position, orientation):
    scene["structures"].append((structure_id, size, position, orientation))


def add_unit(unit_id, category, base_link, mount_type, position, orientation, max_velocity, effective_region):
    scene["units"][unit_id] = {"base_link": base_link, "mount_type": mount_type, "position": position,
                               "orientation": orientation, "links": {}, "joints": [], "frames": []}


def add_link(unit_id, link_id, shape_type, size, position, orientation, color):
    scene["units"][unit_id]["links"][link_id] = (size, position, orientation, color)


def add_joint(unit_id, joint_id, joint_type, parent_link, child_link, position, orientation, axis,
              lower, upper, max_velocity):
    scene["units"][unit_id]["joints"].append({
        "id": joint_id, "type": joint_type, "parent": parent_link, "child": child_link, "position": position,
        "orientation": orientation, "axis": axis, "lower": lower, "upper": upper})


def add_frame(unit_id, frame_id, parent_link, position, orientation):
    scene["units"][unit_id]["frames"].append((frame_id, parent_link, position, orientation))


def add_link_geom(body, unit_id, unit, link_id):
    size, position, orientation, color = unit["links"][link_id]
    box_geom(body, f"{unit_id}_{link_id}", size, position, orientation, color)


def finish_scene():
    root = ET.Element("mujoco", model=scene["id"])
    ET.SubElement(root, "compiler", angle="degree")
    ET.SubElement(root, "option", gravity="0 0 0")
    worldbody = ET.SubElement(root, "worldbody")
    for structure_id, size, position, orientation in scene["structures"]:
        box_geom(worldbody, structure_id, size, position, orientation, None)

    for unit_id, unit in scene["units"].items():
        base = ET.SubElement(worldbody, "body", {"name": f"{unit_id}_{unit['base_link']}",
                                                 "pos": numbers(unit["position"]), "quat": numbers(unit["orientation"])})
        if unit["mount_type"] == "Planar":
            ET.SubElement(base, "joint", {"name": f"{unit_id}_move_x", "type": "slide", "axis": "1 0 0"})
            ET.SubElement(base, "joint", {"name": f"{unit_id}_move_y", "type": "slide", "axis": "0 1 0"})
            ET.SubElement(base, "joint", {"name": f"{unit_id}_turn", "type": "hinge", "axis": "0 0 1"})
        add_link_geom(base, unit_id, unit, unit["base_link"])
        bodies = {unit["base_link"]: base}
        for joint in unit["joints"]:
            body = ET.SubElement(bodies[joint["parent"]], "body", {
                "name": f"{unit_id}_{joint['child']}", "pos": numbers(joint["position"]), "quat": numbers(joint["orientation"])})
            ET.SubElement(body, "joint", {
                "name": f"{unit_id}_{joint['id']}", "type": JOINT_TYPES[joint["type"]], "axis": numbers(joint["axis"]),
                "range": numbers([joint["lower"], joint["upper"]]), "limited": "true"})
            add_link_geom(body, unit_id, unit, joint["child"])
            bodies[joint["child"]] = body
        for frame_id, parent_link, position, orientation in unit["frames"]:
            ET.SubElement(bodies[parent_link], "site", {"name": f"{unit_id}_{frame_id}", "pos": numbers(position),
                                                        "quat": numbers(orientation), "size": "0.03"})
    ET.indent(root)
    ET.ElementTree(root).write(OUTPUT_PATH, encoding="utf-8", xml_declaration=True)
