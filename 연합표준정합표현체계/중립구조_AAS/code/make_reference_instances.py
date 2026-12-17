"""검증용 기준 Instance AASX 를 만든다.

실행:  python make_reference_instances.py <irb4600 중립 XML 경로> <출력 폴더>

만드는 파일 (모두 버전 1.0.0)
    Robot_01     : IRB 4600-40/2.55
    Transport_01 : MiR250
    Resource_01  : 두 유닛을 담은 풀. 유닛 코드와 그 유닛의 Submodel 을 가리키는 참조가 들어 있다
    Layout_01    : 바닥. 공간만 담는다
    Simulation_01: Layout_01 과 Resource_01 을 잇고, 두 유닛의 배치를 정한다. 배치는 유닛을 코드로 가리킨다
값은 reference_values.py 에서 온다. LLM 이 채운 Instance 가 아니라 사람이 만든 기준이다.
"""
import sys
from pathlib import Path

from basyx.aas import model

from aas_builder import (ID_ROOT, Provenance, Sourced, build_instance, concept_id, global_reference, instance_ids,
                         list_entry_reference, submodel_reference, write_aasx)
from aas_structure import TEMPLATE_VERSIONS, UNIT_SUBMODELS, template_structure, unit_structure
from reference_values import IDENTITY, read_robot_values, read_transport_values

CREATED_DATE = model.datatypes.Date(2026, 12, 11)
INITIAL_VERSION = (1, 0, 0)
LAYOUT_NAME = "Layout_01"
SIMULATION_NAME = "Simulation_01"
POOL_NAME = "Resource_01"
FLOOR_SIZE = {"XValue": 6.0, "YValue": 6.0, "ZValue": 0.2}
FLOOR_ASSUMPTION = Provenance(None, "Test case assumption: floor 6 x 6 x 0.2 m, top surface at z = 0", "m")
PLACEMENT_ASSUMPTION = Provenance(None, "Test case assumption: placed at x = 2, y = 2 on the floor", "m")
TRANSPORT_POSE = {"RelativeTo": "World", "Position": {"XValue": 2.0, "YValue": 2.0, "ZValue": 0.0}, "Orientation": IDENTITY}
POOL_DESCRIPTION = ("시뮬레이션에 포함될 수 있는 자원의 풀", "Pool of resources that can take part in a simulation")
# 풀에서 카테고리마다 유닛 목록, 유닛 코드, 유닛 Submodel 참조의 이름
POOL_UNIT_TERMS = {"Robot": ("RobotUnit", "RobotUnitCode", "RobotRef"),
                   "Transport": ("TransportUnit", "TransportUnitCode", "TransportRef")}


def metadata_values(axis_convention, change_reason):
    return {
        "CreatedDate": CREATED_DATE,
        "Version": ".".join(str(n) for n in INITIAL_VERSION),
        "ChangeReason": change_reason,
        "AxisConvention": axis_convention,
    }


def floor_reference():
    return list_entry_reference(instance_ids(LAYOUT_NAME, "Layout")["sm"], "Structures", 0)


def unit_instance(unit, axis_convention, mounting_type):
    """유닛 한 대의 값을 Template 의 구조에 맞춰 Instance 로 만든다. 카테고리는 unit 의 Identification 에 있다."""
    category = unit["Identification"]["ResourceCategory"]
    values = {
        "Metadata": metadata_values(axis_convention, f"Reference instance written by hand for the {category} template"),
        "Identification": unit["Identification"],
        "Appearance": {
            "ReferencePoint": unit["ReferencePoint"],
            "BoundingBox": unit.get("BoundingBox"),
            "InstallationConditions": {"MountingType": mounting_type, "BaseLink": unit["base_link"],
                                       "MountedOn": floor_reference(), "Weight": unit["Weight"]},
            "Links": unit["Links"],
            "Frames": unit["Frames"],
        },
        "DriveUnits": unit["DriveUnits"],
        "MaterialFlow": unit.get("MaterialFlow"),
        "ElectricalCharacteristics": unit["ElectricalCharacteristics"],
    }
    return build_instance(unit["unit_id"], category, UNIT_SUBMODELS[category], unit_structure(category), values,
                          INITIAL_VERSION)


def pool_instance(units):
    """유닛을 한 대씩 담은 풀 Instance 를 만든다. units 는 카테고리 이름과 유닛 이름의 짝이다.

    풀은 가용한 자원의 목록만 관리한다. 유닛 항목에는 코드와 그 유닛의 Submodel 을 가리키는 참조만 있고,
    세부 값은 참조를 따라간 Robot, Transport Submodel 에 있다.
    풀의 구조는 기존 Resource Template 을 따르므로 이름과 semanticId 를 그 Template 의 것으로 적는다.
    """
    categories = []
    for category, unit_id in units.items():
        unit_list_name, code_name, reference_name = POOL_UNIT_TERMS[category]
        entry = model.SubmodelElementCollection(None, value=[
            model.Property(code_name, value_type=str, value=unit_id, semantic_id=global_reference(concept_id(code_name))),
            model.ReferenceElement(reference_name, value=submodel_reference(instance_ids(unit_id, category)["sm"]),
                                   semantic_id=global_reference(concept_id(reference_name))),
        ])
        unit_list = model.SubmodelElementList(unit_list_name, type_value_list_element=model.SubmodelElementCollection,
                                              value=[entry], semantic_id=global_reference(concept_id(unit_list_name)))
        categories.append(model.SubmodelElementCollection(category, value=[unit_list],
                                                          semantic_id=global_reference(concept_id(category))))
    ids = instance_ids(POOL_NAME, "Resource")
    pool_template_id = f"{ID_ROOT}/sm/Resource/{'/'.join(TEMPLATE_VERSIONS['Resource'])}"
    submodel = model.Submodel(
        ids["sm"], [model.SubmodelElementCollection("ResourceCategories", value=categories,
                                                    semantic_id=global_reference(concept_id("ResourceCategories")))],
        id_short="Resource", description=model.MultiLanguageTextType({"ko": POOL_DESCRIPTION[0], "en": POOL_DESCRIPTION[1]}),
        administration=model.AdministrativeInformation(str(INITIAL_VERSION[0]), str(INITIAL_VERSION[1]),
                                                       template_id=pool_template_id),
        semantic_id=global_reference(pool_template_id), kind=model.ModellingKind.INSTANCE,
    )
    shell = model.AssetAdministrationShell(
        model.AssetInformation(model.AssetKind.INSTANCE, ids["asset"]), ids["aas"], id_short=POOL_NAME,
        administration=model.AdministrativeInformation(str(INITIAL_VERSION[0]), str(INITIAL_VERSION[1])),
        submodel={submodel_reference(submodel.id)} | {submodel_reference(instance_ids(unit_id, category)["sm"])
                                                      for category, unit_id in units.items()},
    )
    return [shell, submodel]


def layout_instance(axis_convention):
    """바닥 하나가 있는 Layout Instance 를 만든다. 바닥의 윗면이 높이 0 이다."""
    floor = {
        "StructureId": "Floor_01",
        "StructureCategory": "Floor",
        "Shape": Sourced({"ShapeType": "Box", "Size": FLOOR_SIZE}, FLOOR_ASSUMPTION),
        "Pose": Sourced({"RelativeTo": "World",
                         "Position": {"XValue": 0.0, "YValue": 0.0, "ZValue": -FLOOR_SIZE["ZValue"] / 2},
                         "Orientation": IDENTITY}, FLOOR_ASSUMPTION),
    }
    values = {
        "Metadata": metadata_values(axis_convention, "Reference instance written by hand for the Layout template"),
        "ReferencePoint": "Centre of the top surface of the floor",
        "Structures": [floor],
    }
    structure, description = template_structure("Layout")
    return build_instance(LAYOUT_NAME, "Layout", description, structure, values, INITIAL_VERSION)


def simulation_instance(robot, transport):
    """Layout 과 Resource 풀을 잇고 두 유닛의 배치를 정하는 Simulation Instance 를 만든다."""
    values = {
        "Metadata": {"CreatedDate": CREATED_DATE, "Version": ".".join(str(n) for n in INITIAL_VERSION),
                     "ChangeReason": "Reference instance written by hand for the Simulation template"},
        "Scope": {"ScopeLevel": "Cell"},
        "SimConnector": {
            "SourceModels": {
                "ResourceModelRef": submodel_reference(instance_ids(POOL_NAME, "Resource")["sm"]),
                "LayoutModelRef": submodel_reference(instance_ids(LAYOUT_NAME, "Layout")["sm"]),
            },
            "Relations": {"Placements": [
                {"UnitCode": robot["unit_id"], "Pose": robot["placement_pose"]},
                {"UnitCode": transport["unit_id"], "Pose": Sourced(TRANSPORT_POSE, PLACEMENT_ASSUMPTION)},
            ]},
        },
    }
    structure, description = template_structure("Simulation")
    return build_instance(SIMULATION_NAME, "Simulation", description, structure, values, INITIAL_VERSION)


def main(neutral_path, output_dir):
    instances = Path(output_dir)
    instances.mkdir(parents=True, exist_ok=True)
    version_text = ".".join(str(n) for n in INITIAL_VERSION)

    robot = read_robot_values(neutral_path)
    transport = read_transport_values((FLOOR_SIZE["XValue"], FLOOR_SIZE["YValue"]))
    units = {"Robot": robot["unit_id"], "Transport": transport["unit_id"]}
    write_aasx(unit_instance(robot, robot["AxisConvention"], "Fixed"),
               instances / f"{robot['unit_id']}_v{version_text}.aasx", robot["unit_id"])
    write_aasx(unit_instance(transport, robot["AxisConvention"], "Movable"),
               instances / f"{transport['unit_id']}_v{version_text}.aasx", transport["unit_id"])
    write_aasx(pool_instance(units), instances / f"{POOL_NAME}_v{version_text}.aasx", POOL_NAME)
    write_aasx(layout_instance(robot["AxisConvention"]), instances / f"{LAYOUT_NAME}_v{version_text}.aasx", LAYOUT_NAME)
    write_aasx(simulation_instance(robot, transport), instances / f"{SIMULATION_NAME}_v{version_text}.aasx",
               SIMULATION_NAME)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
