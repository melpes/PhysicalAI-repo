"""AASX 파일을 읽는 공통 코드.

파이썬 기본 기능만 쓴다. AASX 는 압축 파일 안에 XML 이 들어 있는 형식이므로
zipfile 과 xml.etree 만으로 읽을 수 있다. 그래서 별도 라이브러리를 설치하기 어려운
시뮬레이터의 내장 파이썬에서도 그대로 쓸 수 있다.

이 파일은 시뮬레이터와 무관하다. 시뮬레이터에 맞게 고치는 곳은 simulator_api.py 하나뿐이다.

단위와 방향 표기의 환산도 여기서 한다.
    AAS 의 값은 근거 문서의 단위 그대로 적혀 있고, 값이나 그 값을 담은 묶음에 Unit 표기가 붙어 있다.
    읽을 때 중립 단위(길이 m, 각도 deg, 질량 kg, 시간 h, 전력 kW, 에너지 kWh)로 바꾼다.
    방향은 Quaternion 또는 RollPitchYaw 로 적혀 있고, 읽을 때 쿼터니언 [w, x, y, z] 로 바꾼다.

용어
    Submodel  : AAS 안에서 한 가지 주제의 정보를 담는 단위 (Robot, Transport, Layout, Resource)
    요소      : Submodel 안의 항목. 묶음, 목록, 값, 범위, 참조가 있다
    idShort   : 요소의 이름
"""
import math
import os
import xml.etree.ElementTree as ET
import zipfile

NAMESPACE = "{https://admin-shell.io/aas/3/1}"
COLLECTION_TAGS = ("submodelElementCollection", "submodelElementList")
NUMBER_TYPES = ("xs:double", "xs:float", "xs:decimal")
INTEGER_TYPES = ("xs:int", "xs:integer", "xs:long", "xs:short")
VECTOR_NAMES = ("XValue", "YValue", "ZValue")
QUATERNION_NAMES = ("WValue", "XValue", "YValue", "ZValue")
COLOR_NAMES = ("Red", "Green", "Blue", "Alpha")
# 단위마다 (중립 단위, 곱할 값). 여기에 없는 단위의 값은 바꾸지 않고 단위 이름과 함께 그대로 돌려준다.
UNIT_FACTORS = {
    "m": ("m", 1.0), "mm": ("m", 0.001), "cm": ("m", 0.01),
    "deg": ("deg", 1.0), "rad": ("deg", 180.0 / math.pi), "rev": ("deg", 360.0),
    "kg": ("kg", 1.0), "g": ("kg", 0.001), "t": ("kg", 1000.0),
    "h": ("h", 1.0), "min": ("h", 1.0 / 60.0), "s": ("h", 1.0 / 3600.0),
    "m/s": ("m/s", 1.0), "mm/s": ("m/s", 0.001), "km/h": ("m/s", 1.0 / 3.6),
    "deg/s": ("deg/s", 1.0), "rad/s": ("deg/s", 180.0 / math.pi),
    "kW": ("kW", 1.0), "W": ("kW", 0.001), "kWh": ("kWh", 1.0), "Wh": ("kWh", 0.001),
}


def tag(name):
    return NAMESPACE + name


def text_of(element, name):
    child = element.find(tag(name))
    return None if child is None else child.text


def version_key(version_text):
    """'1.0.2' 같은 버전을 크기를 비교할 수 있는 (1, 0, 2) 로 바꾼다."""
    return tuple(int(part) for part in version_text.split("."))


def typed_value(value_type, text):
    """XML 에 글자로 적힌 값을 자료형에 맞는 파이썬 값으로 바꾼다."""
    if text is None:
        return None
    if value_type in NUMBER_TYPES:
        return float(text)
    if value_type in INTEGER_TYPES:
        return int(text)
    if value_type == "xs:boolean":
        return text == "true"
    return text


def children(element):
    """묶음이나 목록 안의 요소들을 돌려준다. Submodel 이면 최상위 요소들을 돌려준다."""
    holder = element.find(tag("submodelElements"))
    if holder is None:
        holder = element.find(tag("value"))
    return [] if holder is None else list(holder)


def child(element, id_short):
    """element 바로 아래에서 이름이 id_short 인 요소를 찾는다. 없으면 None 이다."""
    for candidate in children(element):
        if text_of(candidate, "idShort") == id_short:
            return candidate
    return None


def filled(element):
    """요소에 값이 하나라도 들어 있는지 본다.

    Instance 는 Template 의 항목을 모두 갖고 있고 값이 없는 항목은 비어 있다.
    그래서 항목이 있는지가 아니라 값이 채워졌는지를 보고 읽을지 정한다.
    묶음과 목록은 그 안의 어느 항목에든 값이 있으면 채워진 것으로 본다.
    """
    if element is None:
        return False
    if element.tag in (tag("submodelElementCollection"), tag("submodelElementList")):
        return any(filled(item) for item in children(element))
    if element.tag == tag("range"):
        return text_of(element, "min") is not None or text_of(element, "max") is not None
    return element.find(tag("value")) is not None


def pose_filled(element):
    """요소의 Pose 에 위치와 방향이 모두 채워졌는지 본다."""
    pose = None if element is None else child(element, "Pose")
    return pose is not None and filled(child(pose, "Position")) and filled(child(pose, "Orientation"))


def value(element, id_short):
    """element 바로 아래의 값 항목(Property)을 읽는다. 항목이 없으면 None 이다."""
    target = child(element, id_short)
    if target is None:
        return None
    return typed_value(text_of(target, "valueType"), text_of(target, "value"))


def range_values(element, id_short):
    """범위 항목(Range)의 최소와 최대를 읽는다. 항목이 없거나 한쪽이 비어 있으면 그 자리는 None 이다."""
    target = child(element, id_short)
    if target is None:
        return None, None
    value_type = text_of(target, "valueType")
    return typed_value(value_type, text_of(target, "min")), typed_value(value_type, text_of(target, "max"))


def components(element, id_short, names):
    """성분으로 나뉜 묶음(예: Position 의 XValue, YValue, ZValue)을 숫자 목록으로 읽는다."""
    target = child(element, id_short)
    return [value(target, name) for name in names]


def entries(element, id_short):
    """목록 항목의 내용물을 돌려준다. 목록이 없으면 빈 목록이다."""
    target = child(element, id_short)
    return [] if target is None else children(target)


def reference_keys(element, id_short):
    """참조 항목이 가리키는 경로를 (종류, 값) 의 목록으로 읽는다. 참조가 비어 있으면 None 이다."""
    target = child(element, id_short)
    if target is None:
        return None
    reference = target.find(tag("value"))
    if reference is None:
        return None
    return [(text_of(key, "type"), text_of(key, "value")) for key in reference.find(tag("keys"))]


def qualifier_value(element, qualifier_type):
    """요소에 붙은 표기(Qualifier) 가운데 종류가 qualifier_type 인 것의 값을 읽는다. 없으면 None 이다."""
    qualifiers = element.find(tag("qualifiers"))
    if qualifiers is None:
        return None
    for qualifier in qualifiers:
        if text_of(qualifier, "type") == qualifier_type:
            return text_of(qualifier, "value")
    return None


def provenance(element):
    """요소에 붙은 근거 표기를 읽는다. origin 은 Mapped, Inferred, Extended 중 하나, source 는 근거 문서다."""
    return {"origin": qualifier_value(element, "ValueOrigin"), "source": qualifier_value(element, "SourceDocument")}


def unit_of(elements):
    """elements 를 앞에서부터 보며 처음 나오는 Unit 표기를 돌려준다. 값에 가까운 요소를 앞에 둔다."""
    for element in elements:
        unit = qualifier_value(element, "Unit")
        if unit is not None:
            return unit
    return None


def convert(number, unit):
    """number 를 중립 단위로 바꾼다. (바꾼 값, 그 값의 단위) 를 돌려준다.

    unit 이 None 이면 이미 중립 단위로 적힌 값으로 본다. 표에 없는 단위는 값을 바꾸지 않는다.
    """
    if number is None or unit not in UNIT_FACTORS:
        return number, unit
    neutral_unit, factor = UNIT_FACTORS[unit]
    return number * factor, neutral_unit


def converted_value(element, id_short):
    """숫자 값 항목을 읽어 중립 단위로 바꾼다. 항목이 없으면 None 이다."""
    target = child(element, id_short)
    if not filled(target):
        return None
    return convert(value(element, id_short), unit_of([target]))[0]


def converted_components(element, id_short, outer_elements):
    """x, y, z 성분의 묶음을 읽어 중립 단위로 바꾼다. Unit 표기는 그 묶음, 그다음 outer_elements 순서로 찾는다."""
    unit = unit_of([child(element, id_short)] + outer_elements)
    return [convert(number, unit)[0] for number in components(element, id_short, VECTOR_NAMES)]


def quaternion_product(a, b):
    """쿼터니언 두 개의 곱. 회전 b 를 먼저 하고 a 를 하는 회전이다. 성분 순서는 [w, x, y, z]."""
    return [
        a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
        a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
        a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
        a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0],
    ]


def axis_rotation(axis_index, angle_deg):
    """x(0), y(1), z(2) 축 둘레로 angle_deg 만큼 도는 회전의 쿼터니언."""
    half = math.radians(angle_deg) / 2
    quaternion = [math.cos(half), 0.0, 0.0, 0.0]
    quaternion[axis_index + 1] = math.sin(half)
    return quaternion


def read_orientation(pose):
    """Orientation 묶음을 쿼터니언 [w, x, y, z] 로 읽는다.

    OrientationType 이 Quaternion 이면 성분을 그대로 읽는다.
    RollPitchYaw 이면 고정된 x, y, z 축 둘레로 x, y, z 순서로 도는 회전이므로,
    z 회전 * y 회전 * x 회전의 곱으로 쿼터니언을 만든다 (먼저 하는 회전이 오른쪽에 온다).
    """
    orientation = child(pose, "Orientation")
    if value(orientation, "OrientationType") == "Quaternion":
        return components(pose, "Orientation", QUATERNION_NAMES)
    unit = unit_of([orientation])
    roll, pitch, yaw = [convert(angle, unit)[0] for angle in components(pose, "Orientation", VECTOR_NAMES)]
    return quaternion_product(axis_rotation(2, yaw), quaternion_product(axis_rotation(1, pitch), axis_rotation(0, roll)))


def read_pose(element):
    """Pose 묶음을 읽는다. position 은 [x, y, z] (m), orientation 은 쿼터니언 [w, x, y, z] 다."""
    pose = child(element, "Pose")
    return {
        "relative_to": value(pose, "RelativeTo"),
        "position": converted_components(pose, "Position", [pose]),
        "orientation": read_orientation(pose),
        "provenance": provenance(pose),
    }


def read_shape(element):
    """Shape 묶음을 읽는다. size 는 [x, y, z] 방향의 크기 (m) 다."""
    shape = child(element, "Shape")
    return {
        "type": value(shape, "ShapeType"),
        "size": converted_components(shape, "Size", [shape]),
        "provenance": provenance(shape),
    }


def read_metadata(submodel):
    """모든 Submodel 이 함께 갖는 Metadata 묶음을 읽는다. 공간 좌표를 담지 않는 Submodel 은 축 방향 규약이 None 이다.

    change_log 는 변경 이력이다. 변경마다 변경 번호, 버전, 날짜, 주체, 이유, 바뀐 항목의 경로, 이전 값, 이후 값이 들어 있다.
    """
    metadata = child(submodel, "Metadata")
    axes = child(metadata, "AxisConvention")
    return {
        "creator": value(metadata, "Creator"),
        "created_date": value(metadata, "CreatedDate"),
        "modified_date": value(metadata, "ModifiedDate"),
        "version": value(metadata, "Version"),
        "change_reason": value(metadata, "ChangeReason"),
        "change_log": [{"change_id": value(entry, "ChangeId"), "version": value(entry, "ChangedVersion"),
                        "date": value(entry, "ChangedDate"), "changed_by": value(entry, "ChangedBy"),
                        "changed_by_name": value(entry, "ChangedByName"), "reason": value(entry, "Reason"),
                        "path": value(entry, "ElementPath"), "previous": value(entry, "PreviousValue"),
                        "new": value(entry, "NewValue")} for entry in entries(metadata, "ChangeLog")],
        "change_trigger": [[(text_of(key, "type"), text_of(key, "value")) for key in entry.find(tag("value")).find(tag("keys"))]
                           for entry in entries(metadata, "ChangeTrigger") if filled(entry)],
        "up_axis": None if axes is None else value(axes, "UpAxis"),
        "front_axis": None if axes is None else value(axes, "FrontAxis"),
        "handedness": None if axes is None else value(axes, "Handedness"),
    }


class AasStore:
    """한 폴더의 AASX 를 모두 읽어 Submodel 을 id 로 찾을 수 있게 모아 둔다.

    Instance 는 유닛마다 파일이 나뉘어 있고 서로 참조하므로(Layout → Resource 풀 → 유닛),
    참조를 따라가려면 관련 파일을 한꺼번에 읽어 두어야 한다.
    같은 id 의 Submodel 이 여러 버전으로 있으면 Metadata 의 Version 이 가장 높은 것을 쓴다.
    """

    def __init__(self, folder):
        self.submodels = {}
        for file_name in sorted(os.listdir(folder)):
            if file_name.endswith(".aasx"):
                self.add_file(os.path.join(folder, file_name))

    def add_file(self, path):
        with zipfile.ZipFile(path) as package:
            part_name = [name for name in package.namelist() if name.endswith(".aas.xml")][0]
            root = ET.fromstring(package.read(part_name))
        for submodel in root.find(tag("submodels")):
            submodel_id = text_of(submodel, "id")
            known = self.submodels.get(submodel_id)
            if known is None or self.version_of(submodel) > self.version_of(known):
                self.submodels[submodel_id] = submodel

    def version_of(self, submodel):
        metadata = child(submodel, "Metadata")
        if metadata is None:
            return (0, 0, 0)
        return version_key(value(metadata, "Version"))

    def submodel_named(self, instance_name, submodel_name):
        """Instance 이름(예: Robot_01)과 Submodel 이름(예: Robot)으로 Submodel 을 찾는다."""
        ending = "/sm/" + instance_name + "/" + submodel_name
        for submodel_id, submodel in self.submodels.items():
            if submodel_id.endswith(ending):
                return submodel
        raise KeyError(instance_name + " / " + submodel_name + " is not found")

    def resolve(self, keys):
        """참조 경로를 따라가 가리키는 Submodel 이나 요소를 돌려준다.

        경로의 첫 칸은 Submodel 의 id 이고, 그 뒤는 요소의 이름이다. 목록 안에서는 0 부터 세는 번호다.
        """
        element = self.submodels[keys[0][1]]
        for _key_type, key_value in keys[1:]:
            if element.tag == tag("submodelElementList"):
                element = children(element)[int(key_value)]
            else:
                element = child(element, key_value)
        return element
