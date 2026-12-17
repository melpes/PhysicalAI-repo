"""유닛 한 대(Machine, Robot, Transport, Worker)의 중립 모델.

네 카테고리는 AAS 에서 같은 Level 1 구조를 쓰므로 읽는 코드도 하나다.
robot_model.py, machine_model.py, transport_model.py, worker_model.py 는 이 코드를 불러 쓴다.

AAS 의 경로와 돌려주는 자료의 대응
    Identification                      → category, manufacturer, model, role
    Appearance/ReferencePoint           → reference_point
    Appearance/BoundingBox              → bounding_box
    Appearance/InstallationConditions   → mounting_type, base_link, weight, mount["mounted_on"]
    Appearance/Links                    → visuals  (몸체마다 id, link, type, size, position, orientation, color, mass, mesh)
    Appearance/Frames                   → frames   (기준 좌표마다 id, parent, position, orientation, max_load)
    DriveUnits                          → drive_units (구동부마다 name, function, drive_type, components, ranges, motion)
    DriveUnits 중 Motion 이 Revolute, Prismatic 인 것 → joints
               (id, type, parent, child, position, orientation, axis,
                lower, upper (기본 범위), effective_lower, effective_upper (유효 범위), velocity)
    DriveUnits 중 Motion 이 Planar 인 것 → mount (type, max_velocity, effective_region)
    MaterialFlow                        → material_flow (자리 이름마다 frame, max_size, materials)
    ElectricalCharacteristics           → electrical
    Metadata                            → metadata

visuals, joints, frames 의 이름은 기존 common/neutral_robot.py 의 read_robot 과 같다.
길이는 m, 각도는 deg, 질량은 kg, 방향은 쿼터니언 [w, x, y, z] 다 (aas_reader.py 가 환산한다).
"""
from aas_reader import (COLOR_NAMES, VECTOR_NAMES, child, children, components, convert, converted_components,
                        converted_value, entries, filled, pose_filled, range_values, read_metadata, read_pose, read_shape,
                        reference_keys, tag, text_of, typed_value, unit_of, value)

IDENTITY = [1.0, 0.0, 0.0, 0.0]


def read_mesh(link):
    """몸체의 보이는 형상(메시)을 읽는다. 없으면 None 이다. file 은 AASX 안의 경로, unit 은 메시 좌표의 길이 단위다."""
    visual = child(link, "Visual")
    if not filled(visual) or not pose_filled(visual):
        return None
    pose = read_pose(visual)
    return {"file": text_of(child(visual, "MeshFile"), "value"), "unit": value(visual, "MeshUnit"),
            "position": pose["position"], "orientation": pose["orientation"]}


def read_bounding_box(appearance):
    box = child(appearance, "BoundingBox")
    if box is None or not filled(child(box, "Shape")) or not pose_filled(box):
        return None
    shape = read_shape(box)
    pose = read_pose(box)
    return {"type": shape["type"], "size": shape["size"], "relative_to": pose["relative_to"],
            "position": pose["position"], "orientation": pose["orientation"]}


def read_visuals(appearance, base_link):
    """Appearance 의 Links 를 읽는다. 위치와 방향은 그 몸체 자신의 좌표를 기준으로 한 간섭 판정용 형상의 자세다.

    몸체 목록이 없으면 외형 상자(BoundingBox)를 몸체 하나로 쓴다.
    형상이 아직 다 채워지지 않은 몸체(Collision 의 Shape 나 Pose 가 비어 있는 것)는 건너뛴다.
    """
    visuals = []
    for link in entries(appearance, "Links"):
        collision = child(link, "Collision")
        if not filled(child(collision, "Shape")) or not pose_filled(collision):
            continue
        shape = read_shape(collision)
        pose = read_pose(collision)
        visuals.append({
            "id": value(link, "LinkId") + "_Visual",
            "link": value(link, "LinkId"),
            "type": shape["type"],
            "size": shape["size"],
            "position": pose["position"],
            "orientation": pose["orientation"],
            "color": components(link, "Color", COLOR_NAMES) if filled(child(link, "Color")) else None,
            "mass": converted_value(link, "Mass"),
            "mesh": read_mesh(link),
            "provenance": {"Shape": shape["provenance"], "Pose": pose["provenance"]},
        })
    box = read_bounding_box(appearance)
    if not visuals and box is not None:
        visuals.append({"id": base_link + "_Visual", "link": base_link, "type": box["type"], "size": box["size"],
                        "position": box["position"], "orientation": box["orientation"], "color": None, "mass": None,
                        "mesh": None, "provenance": {}})
    return visuals


def read_frames(appearance):
    """기준 좌표를 읽는다. 위치와 방향이 아직 채워지지 않은 좌표는 건너뛴다."""
    frames = []
    for frame in entries(appearance, "Frames"):
        if not pose_filled(frame):
            continue
        pose = read_pose(frame)
        frames.append({"id": value(frame, "FrameId"), "parent": value(frame, "ParentLink"),
                       "position": pose["position"], "orientation": pose["orientation"],
                       "max_load": converted_value(frame, "MaxLoad")})
    return frames


def read_ranges(drive_unit):
    """구동부의 작동 범위 목록을 읽는다. 한쪽만 있는 범위는 없는 쪽이 None 이다.

    유효 범위가 적혀 있지 않으면 기본 범위와 같다고 본다.
    단위가 환산표에 있으면 중립 단위로 바꾸고, 없으면(예: %) 값과 단위를 그대로 둔다.
    """
    ranges = []
    for entry in entries(drive_unit, "OperatingRanges"):
        source_unit = value(entry, "Unit")
        lower, upper = [convert(number, source_unit)[0] for number in range_values(entry, "BasicRange")]
        effective_lower, effective_upper = lower, upper
        if filled(child(entry, "EffectiveRange")):
            effective_lower, effective_upper = [convert(number, source_unit)[0]
                                                for number in range_values(entry, "EffectiveRange")]
        ranges.append({
            "quantity": value(entry, "QuantityName"),
            "lower": lower,
            "upper": upper,
            "effective_lower": effective_lower,
            "effective_upper": effective_upper,
            "unit": convert(0.0, source_unit)[1],
            "condition": value(entry, "Condition"),
        })
    return ranges


def first_range(ranges, quantity):
    """quantity 의 작동 범위 가운데 첫 항목을 돌려준다. 조건이 여럿이면 기본 조건이 먼저 적혀 있다. 없으면 빈 범위다."""
    for entry in ranges:
        if entry["quantity"] == quantity:
            return entry
    return {"lower": None, "upper": None, "effective_lower": None, "effective_upper": None}


def read_motion(drive_unit):
    """구동부가 몸체를 움직이는 방식을 읽는다. 몸체를 움직이지 않거나 위치와 방향이 채워지지 않은 구동부이면 None 이다."""
    motion = child(drive_unit, "Motion")
    if not filled(motion) or not pose_filled(motion):
        return None
    pose = read_pose(motion)
    return {"type": value(motion, "MotionType"), "parent": value(motion, "ParentLink"), "child": value(motion, "ChildLink"),
            "position": pose["position"], "orientation": pose["orientation"],
            "axis": components(motion, "Axis", VECTOR_NAMES), "provenance": {"Pose": pose["provenance"]}}


def read_drive_units(submodel):
    drive_units = []
    for drive_unit in entries(submodel, "DriveUnits"):
        parts = [{"name": value(part, "ComponentName"), "type": value(part, "ComponentType"), "count": value(part, "Count")}
                 for part in entries(drive_unit, "Components") if filled(part)]
        drive_units.append({
            "name": value(drive_unit, "DriveUnitName"),
            "function": value(drive_unit, "Function"),
            "drive_type": value(drive_unit, "DriveType"),
            "components": parts,
            "ranges": read_ranges(drive_unit),
            "motion": read_motion(drive_unit),
        })
    return drive_units


def joints_of(drive_units):
    """몸체와 몸체를 잇는 구동부(Revolute, Prismatic)를 관절로 돌려준다. 위치와 방향은 parent 몸체 기준이다."""
    joints = []
    for drive_unit in drive_units:
        motion = drive_unit["motion"]
        if motion is None or motion["type"] == "Planar":
            continue
        position = first_range(drive_unit["ranges"], "Position")
        joints.append({
            "id": drive_unit["name"],
            "type": motion["type"],
            "parent": motion["parent"],
            "child": motion["child"],
            "position": motion["position"],
            "orientation": motion["orientation"],
            "axis": motion["axis"],
            "lower": position["lower"],
            "upper": position["upper"],
            "effective_lower": position["effective_lower"],
            "effective_upper": position["effective_upper"],
            "velocity": first_range(drive_unit["ranges"], "Velocity")["upper"],
            "provenance": motion["provenance"],
        })
    return joints


def mount_of(drive_units, mounted_on):
    """유닛이 환경에 대해 움직이는 방식을 돌려준다.

    type             Planar 는 바닥 위 평면 이동 (Motion 이 Planar 인 구동부가 있을 때), 그 밖에는 Fixed
    mounted_on       설치 대상을 가리키는 참조 경로. 이 대상과 base_link 의 접촉은 간섭으로 보지 않는다
    max_velocity     평면 이동의 최대 속도 (m/s). Fixed 이면 None
    effective_region 평면 이동에서 base_link 의 중심이 있을 수 있는 영역의 목록 (World 기준). Fixed 이면 빈 목록.
                     PositionX 와 PositionY 의 유효 범위로 만든 직사각형이다
    """
    mount = {"type": "Fixed", "mounted_on": mounted_on, "max_velocity": None, "effective_region": []}
    for drive_unit in drive_units:
        if drive_unit["motion"] is None or drive_unit["motion"]["type"] != "Planar":
            continue
        mount["type"] = "Planar"
        mount["max_velocity"] = first_range(drive_unit["ranges"], "Velocity")["upper"]
        x_range = first_range(drive_unit["ranges"], "PositionX")
        y_range = first_range(drive_unit["ranges"], "PositionY")
        if x_range["effective_lower"] is not None and y_range["effective_lower"] is not None:
            mount["effective_region"].append({
                "type": "Box",
                "size": [x_range["effective_upper"] - x_range["effective_lower"],
                         y_range["effective_upper"] - y_range["effective_lower"], 0.0],
                "relative_to": "World",
                "position": [(x_range["effective_upper"] + x_range["effective_lower"]) / 2,
                             (y_range["effective_upper"] + y_range["effective_lower"]) / 2, 0.0],
                "orientation": IDENTITY,
            })
    return mount


def read_material_flow(submodel):
    """자재가 드나드는 자리를 읽는다. 자리의 이름(Inlet, Outlet, Load, Unload)은 카테고리마다 다르다."""
    flow = {}
    holder = child(submodel, "MaterialFlow")
    if holder is None:
        return flow
    for point in children(holder):
        if not filled(point):
            continue
        flow[text_of(point, "idShort")] = {
            "frame": value(point, "FrameId"),
            "max_size": converted_components(point, "MaxSize", []) if filled(child(point, "MaxSize")) else None,
            "materials": [[(text_of(key, "type"), text_of(key, "value")) for key in entry.iter(tag("key"))]
                          for entry in entries(point, "MaterialRefs") if filled(entry)],
        }
    return flow


def read_values(element):
    """묶음 안의 값을 이름으로 찾을 수 있게 읽는다. 묶음 안의 묶음은 같은 방식으로 다시 읽는다."""
    values = {}
    for item in children(element):
        name = text_of(item, "idShort")
        if item.find(tag("valueType")) is None:
            values[name] = read_values(item)
        else:
            values[name] = convert(typed_value(text_of(item, "valueType"), text_of(item, "value")), unit_of([item]))[0]
    return values


def read_unit_submodel(submodel, unit_id):
    """유닛 한 대의 Submodel 을 중립 모델로 바꾼다."""
    identification = child(submodel, "Identification")
    appearance = child(submodel, "Appearance")
    installation = child(appearance, "InstallationConditions")
    electrical = child(submodel, "ElectricalCharacteristics")
    base_link = value(installation, "BaseLink") or "Base"
    drive_units = read_drive_units(submodel)
    return {
        "id": unit_id,
        "category": value(identification, "ResourceCategory"),
        "manufacturer": value(identification, "Manufacturer"),
        "model": value(identification, "Model"),
        "role": value(identification, "Role"),
        "reference_point": value(appearance, "ReferencePoint"),
        "mounting_type": value(installation, "MountingType"),
        "base_link": base_link,
        "weight": converted_value(installation, "Weight"),
        "mount": mount_of(drive_units, reference_keys(installation, "MountedOn")),
        "bounding_box": read_bounding_box(appearance),
        "visuals": read_visuals(appearance, base_link),
        "joints": joints_of(drive_units),
        "frames": read_frames(appearance),
        "drive_units": drive_units,
        "material_flow": read_material_flow(submodel),
        "electrical": read_values(electrical) if filled(electrical) else {},
        "metadata": read_metadata(submodel),
    }


def read_unit(store, unit_id, category):
    """store 에서 이름이 unit_id 인 유닛의 Submodel(category 이름)을 읽어 중립 모델로 돌려준다."""
    return read_unit_submodel(store.submodel_named(unit_id, category), unit_id)
