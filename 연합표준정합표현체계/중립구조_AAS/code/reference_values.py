"""검증용 기준 Instance 에 넣을 값. 사람이 근거 문서에서 옮겨 적은 것이다.

쓰임은 두 가지다.
    1. 중립 파이썬 모델이 새 구조를 바르게 읽는지 확인하는 입력
    2. 뒤의 추출 실험에서 LLM 이 채운 Instance 와 비교할 기준값
LLM 이 Template 을 채워 만든 Instance 가 아니다.

로봇 (IRB 4600-40/2.55)
    관절의 위치, 축, 범위, 속도와 몸체의 상자는 기존 중립 XML(0.3)에서 규칙으로 옮긴다 (단위 m, deg).
    중량, 가반하중, 소비 전력, 구동부의 기능, 4 축과 6 축의 최대 범위는 제품 사양서에서 옮겨 적는다.
운송수단 (MiR250, Standard 설정)
    사양서의 값을 사양서의 단위 그대로 적는다 (치수 mm, 통로 폭 m). 몸체의 상자는 CAD 의 경계 상자다.
"""
import xml.etree.ElementTree as ET

from aas_builder import Provenance, Sourced
from aas_structure import COMPONENT_NAMES

ROBOT_DOCUMENT = "ABB Product specification IRB 4600, 3HAC032885-001 Revision AK"
TRANSPORT_DOCUMENT = "MiR250 Specifications 2.99 (2025-04-14)"
TRANSPORT_CAD = "MiR250 1.0.stp, bounding box of the whole assembly (step_boxes.py)"
IDENTITY = {"OrientationType": "Quaternion", "WValue": 1.0, "XValue": 0.0, "YValue": 0.0, "ZValue": 0.0}
# 제품 사양서 62 쪽 표의 Type of motion 열
ROBOT_FUNCTIONS = ["Rotation motion", "Arm motion", "Arm motion", "Rotation motion", "Bend motion", "Turn motion"]
# 제품 사양서 62 쪽: 4 축과 6 축은 소프트웨어 값을 바꾸면 이 범위까지 넓힐 수 있다 (단위 rev)
ROBOT_EXTENDED_RANGES = {"J4": 201.0, "J6": 241.0}
# CAD 조립품 전체의 경계 상자 (m). 원점은 바닥 면적의 중심, 길이가 x, 폭이 y, 높이가 z 다.
TRANSPORT_CAD_BOX_MIN = (-0.405297, -0.295297, -0.003989)
TRANSPORT_CAD_BOX_MAX = (0.405297, 0.295297, 0.412061)


def robot_page(page, note=None, unit=None, origin="Mapped"):
    text = f"{ROBOT_DOCUMENT} p.{page}" if note is None else f"{ROBOT_DOCUMENT} p.{page}, {note}"
    return Provenance(origin, text, unit)


def transport_page(page, note=None, unit=None, origin="Mapped"):
    text = f"{TRANSPORT_DOCUMENT} p.{page}" if note is None else f"{TRANSPORT_DOCUMENT} p.{page}, {note}"
    return Provenance(origin, text, unit)


def vector(values, unit=None):
    """x, y, z 값 셋을 성분 이름으로 적는다. unit 을 주면 단위 표기를 붙인다."""
    components = {COMPONENT_NAMES[axis]: value for axis, value in zip("xyz", values)}
    return components if unit is None else Sourced(components, Provenance(None, None, unit))


def vector_values(el, keys):
    return {COMPONENT_NAMES[key]: float(el.get(key)) for key in keys}


def pose_values(el):
    pose = el.find("Pose")
    return {
        "RelativeTo": pose.get("relativeTo"),
        "Position": vector_values(pose.find("Position"), "xyz"),
        "Orientation": dict(vector_values(pose.find("Orientation"), "wxyz"), OrientationType="Quaternion"),
    }


def provenance_of(el, sources, inherited=None):
    """요소의 source 와 approximate 속성을 근거로 바꾼다. 없으면 inherited 를 쓴다."""
    source_id = el.get("source")
    if source_id is None:
        return inherited
    origin = "Inferred" if el.get("approximate") == "true" else "Mapped"
    return Provenance(origin, sources[source_id])


def with_provenance(value, provenance):
    return value if provenance is None else Sourced(value, provenance)


def operating_range(quantity, unit, basic=None, effective=None, condition=None, provenance=None):
    """작동 범위 항목 하나. basic 과 effective 는 (최소, 최대) 이고 없는 쪽은 None 이다."""
    entry = {"QuantityName": quantity, "Unit": unit, "Condition": condition}
    if basic is None:
        entry["EffectiveRange"] = with_provenance(effective, provenance)
    else:
        entry["BasicRange"] = with_provenance(basic, provenance)
        entry["EffectiveRange"] = effective
    return entry


def read_robot_values(neutral_path):
    root = ET.parse(neutral_path).getroot()
    sources = {s.get("id"): s.get("document") for s in root.findall("Sources/Source")}
    robot = root.find("Robot")

    links = []
    for link in robot.findall("Link"):
        visual = next(v for v in robot.findall("Visual") if v.find("Pose").get("relativeTo") == link.get("id"))
        provenance = provenance_of(visual, sources)
        links.append({
            "LinkId": link.get("id"),
            "Color": vector_values(visual.find("Appearance/Color"), "rgba"),
            "Collision": {
                "Shape": with_provenance({
                    "ShapeType": visual.find("Geometry").get("type"),
                    "Size": vector_values(visual.find("Geometry/Size"), "xyz"),
                }, provenance),
                "Pose": with_provenance(pose_values(visual), provenance),
            },
        })

    drive_units = []
    for joint, function in zip(robot.findall("Joint"), ROBOT_FUNCTIONS):
        limit = joint.find("Limit")
        limit_provenance = provenance_of(limit, sources)
        motion_range = (float(limit.get("lower")), float(limit.get("upper")))
        extended = ROBOT_EXTENDED_RANGES.get(joint.get("id"))
        ranges = [operating_range("Position", root.get("angleUnit"), motion_range, motion_range,
                                  None if extended is None else "Default", limit_provenance)]
        if extended is not None:
            ranges.append(operating_range("Position", "rev", (-extended, extended), None,
                                          "Maximum, after changing parameter values in the software", robot_page(62)))
        ranges.append(operating_range("Velocity", root.get("angleUnit") + "/" + root.get("timeUnit"),
                                      (None, float(limit.get("velocity"))), None, None, limit_provenance))
        drive_units.append({
            "DriveUnitName": joint.get("id"),
            "Function": Sourced(function, robot_page(62, "Type of motion")),
            "DriveType": Sourced("AC motor with gearbox", robot_page(61)),
            "OperatingRanges": ranges,
            "Motion": {
                "MotionType": joint.get("type"),
                "ParentLink": joint.find("Pose").get("relativeTo"),
                "ChildLink": joint.get("child"),
                "Pose": with_provenance(pose_values(joint), provenance_of(joint.find("Pose"), sources)),
                "Axis": vector_values(joint.find("Axis"), "xyz"),
            },
        })

    specification = robot.find("Specification")
    frames = []
    for frame in robot.findall("Frame"):
        frames.append({
            "FrameId": frame.get("id"),
            "ParentLink": frame.find("Pose").get("relativeTo"),
            "Pose": with_provenance(pose_values(frame), provenance_of(frame.find("Pose"), sources)),
            "MaxLoad": Sourced(float(specification.get("payload")), robot_page(15, "Handling capacity", "kg")),
        })

    placement = next(o for o in root.findall("Object") if o.get("ref") == robot.get("id"))
    return {
        "unit_id": placement.get("id"),
        "placement_pose": pose_values(placement),
        "AxisConvention": {"UpAxis": root.get("upAxis"), "FrontAxis": "+X", "Handedness": root.get("handedness").capitalize()},
        "Identification": {"ResourceCategory": "Robot", "Manufacturer": robot.get("manufacturer"),
                           "Model": robot.get("model")},
        "ReferencePoint": "Centre of axis 1 on the mounting surface",
        "base_link": robot.get("baseLink"),
        "Weight": Sourced(float(specification.get("mass")), robot_page(21, None, "kg")),
        "Links": links,
        "Frames": frames,
        "DriveUnits": drive_units,
        "ElectricalCharacteristics": {
            "PowerConsumption": {
                "RatedPower": Sourced(1.62, robot_page(15, "ISO Cube, max. velocity", "kW")),
                "StandbyPower": Sourced(0.24, robot_page(15, "calibration position, brakes engaged", "kW")),
            },
        },
    }


def read_transport_values(floor_size):
    """MiR250 의 값. floor_size 는 유효 이동 범위의 처음 값을 정하는 바닥의 크기 (m) 다."""
    box_size = [round(high - low, 6) for low, high in zip(TRANSPORT_CAD_BOX_MIN, TRANSPORT_CAD_BOX_MAX)]
    box_center = [round((high + low) / 2, 6) for low, high in zip(TRANSPORT_CAD_BOX_MIN, TRANSPORT_CAD_BOX_MAX)]
    from_cad = Provenance("Inferred", TRANSPORT_CAD, "m")
    from_floor = Provenance("Inferred", "Equal to the top surface of the mounted structure at generation")
    standard = "Standard settings"
    drive = {
        "DriveUnitName": "Drive",
        "Function": "Travel on the floor",
        "DriveType": Sourced("DifferentialDrive", transport_page(2, "drive wheels and caster wheels are listed; "
                                                                "the drive type itself is not stated", None, "Inferred")),
        "Components": [
            {"ComponentName": "Drive wheel", "ComponentType": "Wheel, diameter 200 mm"},
            {"ComponentName": "Caster wheel", "ComponentType": "Wheel, diameter 125 mm"},
        ],
        "OperatingRanges": [
            operating_range("Velocity", "m/s", (None, 2.0), None, "With maximum payload on a flat surface",
                            transport_page(2)),
            operating_range("PositionX", "m", None, (-floor_size[0] / 2, floor_size[0] / 2), None, from_floor),
            operating_range("PositionY", "m", None, (-floor_size[1] / 2, floor_size[1] / 2), None, from_floor),
            operating_range("Operational corridor width", "m", (1.45, None), None, standard,
                            transport_page(4, "unit is not printed in the source")),
            operating_range("Operational corridor width for a 90 degree turn", "m", (1.50, None), None, standard,
                            transport_page(4)),
            operating_range("Operational corridor width for a U-turn", "m", (1.60, None), None, standard,
                            transport_page(4)),
            operating_range("Operational width for pivoting", "m", (1.80, None), None, standard, transport_page(5)),
            operating_range("Operational doorway width", "m", (1.50, None), None, standard, transport_page(5)),
            operating_range("Incline", "%", (None, 5.0), None, "At 0.5 m/s", transport_page(11)),
        ],
        "Motion": {
            "MotionType": "Planar",
            "ChildLink": "Base",
            "Pose": {"RelativeTo": "Unit", "Position": vector((0.0, 0.0, 0.0)), "Orientation": IDENTITY},
            "Axis": vector((0.0, 0.0, 1.0)),
        },
    }
    return {
        "unit_id": "Transport_01",
        "Identification": {"ResourceCategory": "Transport", "Manufacturer": "Mobile Industrial Robots A/S",
                           "Model": "MiR250"},
        "ReferencePoint": "Centre of the footprint on the floor",
        "base_link": "Base",
        "BoundingBox": {
            "Shape": Sourced({"ShapeType": "Box", "Size": vector((800.0, 580.0, 300.0), "mm")}, transport_page(1)),
            "Pose": Sourced({"RelativeTo": "Unit", "Position": vector((0.0, 0.0, 150.0), "mm"), "Orientation": IDENTITY},
                            transport_page(1, "centre of the stated dimensions", None, "Inferred")),
        },
        "Weight": Sourced(94.0, transport_page(1, "without traction kit", "kg")),
        "Links": [{
            "LinkId": "Base",
            "Collision": {
                "Shape": Sourced({"ShapeType": "Box", "Size": vector(box_size)}, from_cad),
                "Pose": Sourced({"RelativeTo": "Base", "Position": vector(box_center), "Orientation": IDENTITY}, from_cad),
            },
        }],
        "Frames": [{
            "FrameId": "LoadSurface",
            "ParentLink": "Base",
            "Pose": Sourced({"RelativeTo": "Base", "Position": vector((0.0, 0.0, 300.0), "mm"), "Orientation": IDENTITY},
                            transport_page(1, "top of the stated height", None, "Inferred")),
            "MaxLoad": Sourced(250.0, transport_page(2, "Maximum payload", "kg")),
        }],
        "DriveUnits": [drive],
        "MaterialFlow": {"Load": {"FrameId": "LoadSurface"}, "Unload": {"FrameId": "LoadSurface"}},
        "ElectricalCharacteristics": {
            "PowerSupply": {"SupplyType": Sourced("Battery", transport_page(9)),
                            "RatedVoltage": Sourced(47.7, transport_page(10, "nominal", "V"))},
            "Battery": {
                "BatteryType": Sourced("Lithium-ion", transport_page(9)),
                "Capacity": Sourced(1.63, transport_page(10, None, "kWh")),
                "ChargingTime": Sourced(52.0, transport_page(9, "from 10% to 90% with MiR Charge 48V", "min")),
                "OperatingTime": Sourced(13.0, transport_page(10, "active operation with maximum payload", "h")),
            },
        },
    }
