"""Layout 의 중립 모델.

AAS 의 Layout Submodel 을 읽는다. Layout 은 공간만 담는다 (구조물, 구역, 복도).
어떤 유닛이 어디에 놓이는지는 Simulation 에 있으므로 simulation_model.py 가 읽는다.

돌려주는 자료의 모양
    id, metadata, reference_point (원점이 놓인 자리의 설명)
    structures : 구조물마다 id, category (Floor, Wall), type, size, relative_to, position, orientation
    zones      : 구역마다 id, name, category, type, size, relative_to, position, orientation
    aisles     : 복도마다 id, width, segments (start, end)
범위가 아직 채워지지 않은 구조물과 구역은 형상 값이 None 이다.

사용 예
    layout = read_layout("instances", "Layout_01")
"""
from aas_reader import (AasStore, child, converted_components, converted_value, entries, filled, pose_filled,
                        read_metadata, read_pose, read_shape, value)

EMPTY_GEOMETRY = {"type": None, "size": None, "relative_to": None, "position": None, "orientation": None}


def shape_and_pose(element):
    """요소의 Shape 와 Pose 를 읽는다. 둘 중 하나라도 없으면 형상 값을 비워 돌려준다."""
    if element is None or not filled(child(element, "Shape")) or not pose_filled(element):
        return dict(EMPTY_GEOMETRY)
    shape = read_shape(element)
    pose = read_pose(element)
    return {"type": shape["type"], "size": shape["size"], "relative_to": pose["relative_to"],
            "position": pose["position"], "orientation": pose["orientation"]}


def read_structures(submodel):
    structures = []
    for structure in entries(submodel, "Structures"):
        entry = {"id": value(structure, "StructureId"), "category": value(structure, "StructureCategory")}
        entry.update(shape_and_pose(structure))
        structures.append(entry)
    return structures


def read_zones(submodel):
    zones = []
    for zone in entries(submodel, "Zones"):
        entry = {"id": value(zone, "ZoneId"), "name": value(zone, "ZoneName"), "category": value(zone, "ZoneCategory")}
        entry.update(shape_and_pose(child(zone, "Boundary")))
        zones.append(entry)
    return zones


def read_aisles(submodel):
    aisles = []
    for aisle in entries(submodel, "Aisles"):
        segments = [{"start": converted_components(segment, "Start", []), "end": converted_components(segment, "End", [])}
                    for segment in entries(aisle, "Segments")]
        aisles.append({"id": value(aisle, "AisleId"), "width": converted_value(aisle, "Width"), "segments": segments})
    return aisles


def read_layout_submodel(submodel, layout_id):
    """Layout 의 Submodel 을 중립 모델로 바꾼다."""
    return {
        "id": layout_id,
        "metadata": read_metadata(submodel),
        "reference_point": value(submodel, "ReferencePoint"),
        "structures": read_structures(submodel),
        "zones": read_zones(submodel),
        "aisles": read_aisles(submodel),
    }


def read_layout(aasx_folder, layout_id):
    """aasx_folder 의 AASX 에서 이름이 layout_id 인 Layout 을 읽는다."""
    return read_layout_submodel(AasStore(aasx_folder).submodel_named(layout_id, "Layout"), layout_id)
