"""중립 구조의 AAS 항목 정의.

이 파일은 구조만 담는다. 값은 들어 있지 않다.
Template(빈 구조)은 이 정의에서 만들어지고, 추출 프롬프트도 같은 정의(이름, 뜻, 단위, 필수 여부)에서 만들어진다.

유닛 한 대(Machine, Robot, Transport, Worker)의 Level 1 은 모두 같다.
    Metadata, Identification, Appearance, DriveUnits, MaterialFlow, ElectricalCharacteristics
카테고리마다 달라지는 것은 세 가지뿐이다.
    1. 필수 여부 (예: 몸체 목록과 Motion 은 Robot 에서 필수, 외형 상자는 Robot 에서 선택)
    2. MaterialFlow 아래의 이름 (Machine 은 Inlet, Outlet / Transport 는 Load, Unload)
    3. 아직 정의하지 않은 묶음 (reserved). 이 묶음은 추출 대상에서 빠진다

항목 하나는 Item 으로 적는다.
    kind 의 종류
        "SMC"   : 묶음 (SubmodelElementCollection)
        "SML"   : 목록 (SubmodelElementList). children 은 목록 항목 하나의 구성이다
        "PROP"  : 값 하나 (Property)
        "RANGE" : 최소와 최대 (Range). 한쪽만 있는 값은 그쪽만 적는다
        "REF"   : 다른 요소를 가리키는 참조 (ReferenceElement)
        "REFS"  : 참조의 목록
        "FILE"  : 파일 (File)
        "OPER"  : 연산 (Operation). children 은 입력, outputs 는 출력이다
    cardinality : One, ZeroToOne, OneToMany, ZeroToMany (IDTA Template 표기)
    unit        : 기준 단위. Instance 의 값은 근거 문서의 단위 그대로 적고 Unit 한정자로 그 단위를 밝힌다.
                  중립 파이썬 모델이 기준 단위로 환산한다
    reserved    : 이름만 정해 두고 하위 항목은 아직 정의하지 않은 묶음
"""
from dataclasses import dataclass, field
from typing import List, Optional


# AAS 표준은 idShort 를 두 글자 이상으로 요구하므로 성분 이름을 한 글자(X, Y, Z)로 쓰지 않는다.
COMPONENT_NAMES = {"x": "XValue", "y": "YValue", "z": "ZValue", "w": "WValue",
                   "r": "Red", "g": "Green", "b": "Blue", "a": "Alpha"}


@dataclass
class Item:
    id_short: str
    kind: str
    definition_ko: str
    definition_en: str
    cardinality: str = "One"
    value_type: Optional[type] = None
    unit: Optional[str] = None
    element_name: Optional[str] = None
    children: List["Item"] = field(default_factory=list)
    reserved: bool = False
    outputs: List["Item"] = field(default_factory=list)


def xyz(unit, what_ko, what_en):
    return [Item(COMPONENT_NAMES[axis], "PROP", f"{what_ko}의 {axis} 성분", f"{axis} component of the {what_en}",
                 value_type=float, unit=unit) for axis in "xyz"]


def shape():
    return Item("Shape", "SMC", "형상", "Geometric shape", children=[
        Item("ShapeType", "PROP", "형상의 종류 (Box)", "Kind of shape (Box)", value_type=str),
        Item("Size", "SMC", "형상의 크기. 상자는 x, y, z 방향의 전체 길이",
             "Size of the shape; full lengths along x, y and z for a box", children=xyz("m", "크기", "size")),
    ])


def orientation():
    """방향. 근거 자료의 표기를 그대로 적을 수 있도록 표기 방식을 함께 적는다. 중립 파이썬 모델이 쿼터니언으로 환산한다."""
    return Item("Orientation", "SMC", "방향", "Orientation", children=[
        Item("OrientationType", "PROP",
             "방향의 표기 방식. Quaternion 은 w, x, y, z 성분, "
             "RollPitchYaw 는 고정된 x, y, z 축 둘레의 회전각(도)이며 x, y, z 순서로 돌린다 (WValue 는 적지 않는다)",
             "Notation of the orientation: Quaternion with components w, x, y, z; RollPitchYaw with rotation angles "
             "in degrees about the fixed x, y, z axes applied in the order x, y, z (WValue is omitted)", value_type=str),
        Item(COMPONENT_NAMES["w"], "PROP", "쿼터니언의 w 성분", "w component of the quaternion", "ZeroToOne",
             value_type=float),
    ] + [Item(COMPONENT_NAMES[c], "PROP", f"쿼터니언의 {c} 성분 또는 {c} 축 둘레의 회전각",
              f"{c} component of the quaternion, or rotation angle about the {c} axis", value_type=float)
         for c in "xyz"])


def pose():
    return Item("Pose", "SMC", "기준 대상에 대한 위치와 방향", "Position and orientation relative to a reference", children=[
        Item("RelativeTo", "PROP", "위치와 방향의 기준 대상 (World, 유닛 원점을 뜻하는 Unit, 또는 몸체 이름)",
             "Reference of the pose (World, Unit for the unit origin, or a link name)", value_type=str),
        Item("Position", "SMC", "위치", "Position", children=xyz("m", "위치", "position")),
        orientation(),
    ])


def metadata(with_axes=True):
    """모든 Submodel 이 함께 갖는 묶음. 공간 좌표를 담지 않는 Submodel 은 축 방향 규약을 빼고 쓴다."""
    items = metadata_items()
    return Item("Metadata", "SMC", "작성과 변경 이력", "Authoring and change record",
                children=items if with_axes else items[:-1])


def metadata_items():
    return [
        Item("Creator", "PROP", "작성자", "Creator", "ZeroToOne", value_type=str),
        Item("CreatedDate", "PROP", "처음 생성한 날짜", "Date of first creation", value_type="date"),
        Item("ModifiedDate", "PROP", "이 버전을 만든 날짜", "Date this version was produced", "ZeroToOne", value_type="date"),
        Item("Version", "PROP",
             "버전. version.revision.patch 순서이며 version 은 Type 에서의 Instance 생성, revision 은 구조 확장, patch 는 값 변화",
             "Version written as version.revision.patch: version for generation from the Type, "
             "revision for structure extension, patch for value change", value_type=str),
        Item("ChangeReason", "PROP", "이 버전이 만들어진 이유", "Reason for this version", "ZeroToOne", value_type=str),
        Item("ChangeTrigger", "REFS", "변화를 일으킨 대상의 참조 목록", "References to what caused the change", "ZeroToOne",
             element_name="ChangeTriggerRef"),
        Item("ChangeLog", "SML", "변경 이력. 버전이 바뀔 때마다 바뀐 값 하나에 항목 하나가 쌓이며 지우지 않는다",
             "Change history; one entry per changed value is appended at every new version and never removed",
             "ZeroToMany", element_name="ChangeEntry", children=[
            Item("ChangeId", "PROP",
                 "변경 번호. Instance 이름 뒤에 -C 와 네 자리 일련번호를 붙인다 (예: 이름-C0002). "
                 "한 번의 변경으로 바뀐 값들은 같은 번호를 갖는다",
                 "Change number: the instance name followed by -C and a four-digit serial number; "
                 "values changed in one change share the same number", value_type=str),
            Item("ChangedVersion", "PROP", "이 변경으로 만들어진 버전", "Version produced by this change", value_type=str),
            Item("ChangedDate", "PROP", "변경한 날짜", "Date of the change", value_type="date"),
            Item("ChangedBy", "PROP",
                 "변경한 주체의 종류. Extraction 은 자료에서의 추출, Modeller 는 모델러의 검토, Interaction 은 환경과의 상호작용",
                 "Kind of actor: Extraction from source data, Modeller review, or Interaction with the environment",
                 value_type=str),
            Item("ChangedByName", "PROP", "변경한 주체의 이름 (LLM 모델 이름, 모델러 이름, 상호작용 대상 이름)",
                 "Name of the actor (LLM model, modeller, or the object interacted with)", "ZeroToOne", value_type=str),
            Item("Reason", "PROP", "변경한 이유", "Reason for the change", "ZeroToOne", value_type=str),
            Item("ElementPath", "PROP", "바뀐 항목의 경로. Instance 를 처음 만든 기록에는 적지 않는다",
                 "Path of the changed element; omitted for the entry that records the creation of the instance",
                 "ZeroToOne", value_type=str),
            Item("PreviousValue", "PROP", "바뀌기 전의 값", "Value before the change", "ZeroToOne", value_type=str),
            Item("NewValue", "PROP", "바뀐 뒤의 값", "Value after the change", "ZeroToOne", value_type=str),
        ]),
        Item("AxisConvention", "SMC", "축 방향 규약", "Convention of axis directions", children=[
            Item("UpAxis", "PROP", "위쪽을 가리키는 축 (예: +Z)", "Axis pointing up (e.g. +Z)", value_type=str),
            Item("FrontAxis", "PROP", "유닛의 앞쪽을 가리키는 축 (예: +X)", "Axis pointing to the front of the unit (e.g. +X)",
                 value_type=str),
            Item("Handedness", "PROP", "좌표계의 손 방향 (Right 또는 Left)", "Handedness of the coordinate system (Right or Left)",
                 value_type=str),
        ]),
    ]


def identification(category):
    """Worker 는 제조사와 모델이 없으므로 직무를 적는다."""
    items = [Item("ResourceCategory", "PROP",
                  "Resource 풀에서의 분류. Machine 은 자재를 받아 가공하거나 검사해 내보내는 설비, "
                  "Robot 은 관절로 이어진 몸체를 움직여 물체를 다루는 것, Transport 는 물체를 싣고 장소 사이를 옮기는 것, "
                  "Worker 는 작업자",
                  "Category in the resource pool: Machine receives material, processes or inspects it and releases it; "
                  "Robot handles objects by moving links connected by joints; Transport carries objects between places; "
                  "Worker is a human worker", value_type=str)]
    if category == "Worker":
        items.append(Item("Role", "PROP", "직무", "Job role", value_type=str))
    else:
        items += [
            Item("Manufacturer", "PROP", "제조사", "Manufacturer", "ZeroToOne", value_type=str),
            Item("Model", "PROP",
                 "모델명. 근거 문서가 여러 기종을 함께 다루면 대상 기종 하나의 이름을 끝까지 적는다",
                 "Model designation; when the source covers several variants, the full name of the one target variant",
                 value_type=str),
        ]
    return Item("Identification", "SMC", "식별 정보", "Identification", children=items)


def appearance(links_cardinality, box_cardinality):
    return Item("Appearance", "SMC", "외형과 설치 조건", "Outer form and installation conditions", children=[
        Item("ReferencePoint", "PROP",
             "유닛 원점이 유닛의 어느 지점에 놓였는지의 설명. 유닛 안의 위치는 모두 이 원점을 기준으로 적는다",
             "Description of which point of the unit the unit origin lies on; all positions inside the unit refer "
             "to this origin", value_type=str),
        Item("BoundingBox", "SMC", "유닛 전체를 감싸는 외형 상자. 몸체 목록이 없으면 이 상자를 몸체로 쓴다",
             "Box enclosing the whole unit; used as the body when there is no list of links", box_cardinality,
             children=[shape(), pose()]),
        Item("InstallationConditions", "SMC", "설치 조건", "Installation conditions", children=[
            Item("MountingType", "PROP", "설치 방식. Fixed 는 환경에 고정, Movable 은 고정되지 않고 이동",
                 "How the unit is installed: Fixed when fastened to the environment, Movable when it moves freely",
                 value_type=str),
            Item("BaseLink", "PROP", "환경과 맞닿는 몸체 이름", "Name of the link in contact with the environment",
                 "ZeroToOne", value_type=str),
            Item("MountedOn", "REF", "설치 대상의 참조. 이 대상과 BaseLink 의 접촉은 간섭으로 보지 않는다",
                 "Reference to what the unit is mounted on; contact between it and BaseLink is not treated as interference",
                 "ZeroToOne"),
            Item("Weight", "PROP", "유닛 전체의 중량. 공구와 적재물은 넣지 않는다",
                 "Weight of the whole unit without tools and loads", "ZeroToOne", value_type=float, unit="kg"),
        ]),
        Item("Links", "SML", "몸체 목록. 서로 상대 운동을 하는 덩어리마다 하나씩 적는다",
             "List of links, one for each rigid body that moves relative to the others", links_cardinality,
             element_name="Link", children=[
            Item("LinkId", "PROP", "몸체 이름", "Name of the link", value_type=str),
            Item("Mass", "PROP", "몸체의 질량", "Mass of the link", "ZeroToOne", value_type=float, unit="kg"),
            Item("Color", "SMC", "색 (0 에서 1 사이)", "Color (0 to 1)", "ZeroToOne", children=[
                Item(COMPONENT_NAMES[c], "PROP", f"색의 {c} 성분", f"{c} component of the color", value_type=float)
                for c in "rgba"]),
            Item("Collision", "SMC", "간섭 판정에 쓰는 형상", "Shape used for interference checks", children=[shape(), pose()]),
            Item("Visual", "SMC", "보이는 형상", "Shape used for display", "ZeroToOne", children=[
                Item("MeshFile", "FILE", "메시 파일", "Mesh file"),
                Item("MeshUnit", "PROP", "메시 파일 안의 좌표가 쓰는 길이 단위 (예: mm)",
                     "Unit of length of the coordinates inside the mesh file (e.g. mm)", value_type=str),
                pose(),
            ]),
        ]),
        Item("Frames", "SML", "기준 좌표 목록. 공구나 자재 같은 다른 대상이 붙거나 놓이는 자리",
             "List of reference frames where something else, such as a tool or material, is attached or placed",
             "ZeroToMany", element_name="Frame", children=[
            Item("FrameId", "PROP", "좌표 이름", "Name of the frame", value_type=str),
            Item("ParentLink", "PROP", "좌표가 붙어 있는 몸체", "Link the frame is attached to", value_type=str),
            pose(),
            Item("MaxLoad", "PROP", "이 자리에 붙이거나 올릴 수 있는 최대 질량",
                 "Maximum mass that can be attached or placed here",
                 "ZeroToOne", value_type=float, unit="kg"),
        ]),
    ])


def drive_units(cardinality, motion_cardinality):
    """구동부 목록. 개수와 종류는 정해 두지 않고, 대상의 기능을 보고 채운다.

    구동부 하나의 구성은 모든 카테고리에서 같다. Motion 은 몸체를 움직이는 구동부에만 적는다.
    """
    return Item("DriveUnits", "SML", "구동부 목록. 유닛이 기능을 수행할 때 작동하는 부분마다 하나씩 적는다",
                "List of drive units, one for each part that operates when the unit performs its function",
                cardinality, element_name="DriveUnit", children=[
        Item("DriveUnitName", "PROP", "구동부 이름", "Name of the drive unit", value_type=str),
        Item("Function", "PROP", "이 구동부가 하는 일", "What this drive unit does", value_type=str),
        Item("DriveType", "PROP", "작동 방식. 무엇으로 어떻게 작동하는지를 근거 자료의 용어로 적는다",
             "Way of actuation: by what and how it operates, in the terms of the source", "ZeroToOne", value_type=str),
        Item("Components", "SML", "구성품 목록", "List of components", "ZeroToMany", element_name="Component", children=[
            Item("ComponentName", "PROP", "구성품 이름", "Name of the component", value_type=str),
            Item("ComponentType", "PROP", "구성품의 종류", "Kind of component", "ZeroToOne", value_type=str),
            Item("Count", "PROP", "구성품의 개수", "Number of this component", "ZeroToOne", value_type=int),
        ]),
        Item("OperatingRanges", "SML",
             "작동 범위 목록. 물리량 하나와 조건 하나의 짝마다 항목 하나를 적는다. "
             "같은 물리량에 조건이 여럿이면 기본으로 쓰는 조건의 항목을 먼저 적는다",
             "List of operating ranges, one entry for each pair of a quantity and a condition; when a quantity has "
             "several conditions, the entry of the default condition comes first", "ZeroToMany",
             element_name="OperatingRange", children=[
            Item("QuantityName", "PROP",
                 "물리량 이름. 몸체의 움직임은 Position(회전은 각도, 직선은 거리), Velocity 로 적고 "
                 "평면 이동의 위치는 PositionX, PositionY 로 적는다. 그 밖에는 근거 문서의 용어를 쓴다",
                 "Name of the quantity. Motion of a link is written as Position (angle for rotation, distance for "
                 "translation) and Velocity; position of planar motion as PositionX and PositionY. "
                 "Otherwise the term of the source document is used", value_type=str),
            Item("BasicRange", "RANGE", "기본 범위. 근거 문서에 적힌 범위이며 한쪽만 있으면 그쪽만 적는다",
                 "Basic range as stated in the source document; only one side when only one is given",
                 "ZeroToOne", value_type=float),
            Item("EffectiveRange", "RANGE",
                 "유효 범위. 환경과의 상호작용을 반영한 범위이며 생성 시에는 BasicRange 와 같다",
                 "Effective range reflecting interaction with the environment; equal to BasicRange at generation",
                 "ZeroToOne", value_type=float),
            Item("Unit", "PROP", "범위 값의 단위. 근거 문서의 단위 그대로 적는다",
                 "Unit of the range values, as written in the source document", value_type=str),
            Item("Condition", "PROP", "이 범위가 성립하는 조건. 근거 자료에 적힌 그대로 적는다",
                 "Condition under which this range holds, as written in the source",
                 "ZeroToOne", value_type=str),
        ]),
        Item("Motion", "SMC",
             "이 구동부가 작동한 결과 몸체가 기준에 대해 움직이는 방식. 구동부 안의 구성품이 도는 것이 아니라 "
             "몸체 전체의 움직임을 적는다",
             "How a link moves relative to its reference as a result of this drive unit operating; the movement of "
             "the whole link, not the turning of components inside the drive unit", motion_cardinality,
             children=[
            Item("MotionType", "PROP", "Revolute 는 축 둘레의 회전, Prismatic 은 축 방향의 직선, Planar 는 평면 위의 이동",
                 "Revolute for rotation about the axis, Prismatic for translation along the axis, "
                 "Planar for movement on a plane", value_type=str),
            Item("ParentLink", "PROP", "움직임의 기준이 되는 몸체. 환경을 기준으로 움직이면 적지 않는다",
                 "Link the motion refers to; omitted when the motion refers to the environment",
                 "ZeroToOne", value_type=str),
            Item("ChildLink", "PROP", "움직이는 몸체", "Link that is moved", value_type=str),
            pose(),
            Item("Axis", "SMC", "움직임의 축 방향. Planar 에서는 평면에 수직인 방향",
                 "Direction of the motion axis; normal of the plane for Planar", children=xyz(None, "축", "axis")),
        ]),
    ])


def flow_point(id_short, definition_ko, definition_en):
    """자재가 드나드는 자리 하나. Inlet, Outlet, Load, Unload 가 같은 구성을 쓴다."""
    return Item(id_short, "SMC", definition_ko, definition_en, "ZeroToOne", children=[
        Item("FrameId", "PROP", "자재가 놓이거나 드나드는 자리. Appearance 의 Frames 에 있는 좌표 이름이며 최대 질량은 그 좌표에 적는다",
             "Where the material is placed or passes; name of a frame in Frames of Appearance, which also holds "
             "the maximum mass", "ZeroToOne",
             value_type=str),
        Item("MaxSize", "SMC", "다룰 수 있는 자재의 최대 크기", "Maximum size of material that can be handled",
             "ZeroToOne", children=xyz("m", "최대 크기", "maximum size")),
        Item("MaterialRefs", "REFS", "다루는 자재의 참조 목록", "References to the materials handled", "ZeroToOne",
             element_name="MaterialRef"),
    ])


FLOW_POINTS = {
    "Machine": [("Inlet", "자재가 들어오는 자리", "Where material enters the unit"),
                ("Outlet", "자재가 나가는 자리", "Where material leaves the unit")],
    "Transport": [("Load", "자재를 싣는 자리", "Where material is loaded onto the unit"),
                  ("Unload", "자재를 내리는 자리", "Where material is unloaded from the unit")],
}
RESERVED_NOTE = (". 이 버전에서는 하위 항목을 정의하지 않았으며 채우지 않는다",
                 "; no entries are defined in this version and it is left unfilled")


def material_flow(category):
    """Robot 은 말단부가, Worker 는 업무가 정해져야 정의할 수 있으므로 이름만 둔다."""
    children = [flow_point(*terms) for terms in FLOW_POINTS.get(category, [])]
    definition_ko, definition_en = "자재가 유닛에 드나드는 자리", "Where material enters and leaves the unit"
    if not children:
        return Item("MaterialFlow", "SMC", definition_ko + RESERVED_NOTE[0], definition_en + RESERVED_NOTE[1],
                    "ZeroToOne", reserved=True)
    return Item("MaterialFlow", "SMC", definition_ko, definition_en, children=children)


def electrical_characteristics():
    return Item("ElectricalCharacteristics", "SMC", "전기 특성", "Electrical characteristics", "ZeroToOne", children=[
        Item("PowerSupply", "SMC", "전원", "Power supply", "ZeroToOne", children=[
            Item("SupplyType", "PROP", "전원의 종류. Mains 는 외부 전원, Battery 는 내장 배터리",
                 "Kind of supply: Mains for external supply, Battery for built-in battery", value_type=str),
            Item("RatedVoltage", "PROP", "정격 전압", "Rated voltage", "ZeroToOne", value_type=float, unit="V"),
            Item("RatedCurrent", "PROP", "정격 전류", "Rated current", "ZeroToOne", value_type=float, unit="A"),
            Item("Frequency", "PROP", "전원 주파수", "Supply frequency", "ZeroToOne", value_type=float, unit="Hz"),
        ]),
        Item("PowerConsumption", "SMC", "소비 전력", "Power consumption", "ZeroToOne", children=[
            Item("RatedPower", "PROP", "작동 중의 소비 전력", "Power consumed in operation", "ZeroToOne",
                 value_type=float, unit="kW"),
            Item("StandbyPower", "PROP", "작동하지 않고 대기할 때의 소비 전력", "Power consumed while idle", "ZeroToOne",
                 value_type=float, unit="kW"),
        ]),
        Item("Battery", "SMC", "내장 배터리. SupplyType 이 Battery 일 때 적는다",
             "Built-in battery; given when SupplyType is Battery", "ZeroToOne", children=[
            Item("BatteryType", "PROP", "배터리의 종류", "Kind of battery", "ZeroToOne", value_type=str),
            Item("Capacity", "PROP", "배터리 용량", "Battery capacity", value_type=float, unit="kWh"),
            Item("ChargingTime", "PROP", "충전에 걸리는 시간", "Time needed for charging", "ZeroToOne",
                 value_type=float, unit="h"),
            Item("OperatingTime", "PROP", "한 번 충전으로 작동하는 시간", "Operating time on one charge", "ZeroToOne",
                 value_type=float, unit="h"),
        ]),
    ])


# 카테고리마다 달라지는 필수 여부: (몸체 목록, 외형 상자, 구동부 목록, Motion)
# Robot 의 외형 상자는 자세에 따라 달라지므로 선택이고, 대신 몸체 목록이 필수다.
UNIT_CARDINALITIES = {
    "Machine": ("ZeroToMany", "One", "ZeroToMany", "ZeroToOne"),
    "Robot": ("OneToMany", "ZeroToOne", "OneToMany", "One"),
    "Transport": ("ZeroToMany", "One", "OneToMany", "ZeroToOne"),
}


def unit_structure(category):
    """유닛 한 대의 구조. Level 1 의 이름과 순서는 모든 카테고리에서 같다."""
    if category == "Worker":
        return [
            metadata(),
            identification(category),
            appearance("ZeroToMany", "One"),
            Item("DriveUnits", "SML", "구동부 목록" + RESERVED_NOTE[0], "List of drive units" + RESERVED_NOTE[1],
                 "ZeroToOne", element_name="DriveUnit", reserved=True),
            material_flow(category),
        ]
    links_cardinality, box_cardinality, drive_cardinality, motion_cardinality = UNIT_CARDINALITIES[category]
    return [
        metadata(),
        identification(category),
        appearance(links_cardinality, box_cardinality),
        drive_units(drive_cardinality, motion_cardinality),
        material_flow(category),
        electrical_characteristics(),
    ]


def layout_structure():
    """공간만 적는다. 구조물, 구역, 복도는 누가 놓이든 바뀌지 않는다.

    어떤 유닛이 어디에 놓이는지와 어느 길로 다니는지는 주체 사이의 관계이므로 Simulation 에서 정한다.
    """
    return [
        metadata(),
        Item("ReferencePoint", "PROP", "원점이 공간의 어느 지점에 놓였는지의 설명. 공간 안의 위치는 모두 이 원점을 기준으로 적는다",
             "Description of which point of the space the origin lies on; all positions in the space refer to this origin",
             value_type=str),
        Item("Structures", "SML", "구조물 목록. 바닥, 벽처럼 공간을 이루는 고정된 것", "List of structures: fixed things that "
             "make up the space, such as floors and walls", "OneToMany", element_name="Structure", children=[
            Item("StructureId", "PROP", "구조물 이름", "Name of the structure", value_type=str),
            Item("StructureCategory", "PROP", "구조물의 종류 (Floor, Wall)", "Kind of structure (Floor, Wall)", value_type=str),
            shape(),
            pose(),
        ]),
        Item("Zones", "SML", "구역 목록. 공간을 나눈 영역", "List of zones: regions the space is divided into",
             "ZeroToMany", element_name="Zone", children=[
            Item("ZoneId", "PROP", "구역 이름", "Name of the zone", value_type=str),
            Item("ZoneName", "PROP", "구역의 표시 이름", "Display name of the zone", "ZeroToOne", value_type=str),
            Item("ZoneCategory", "PROP", "구역의 종류. 공간에 정해진 용도를 근거 자료의 용어로 적는다",
                 "Kind of zone: the use assigned to the space, in the terms of the source", "ZeroToOne", value_type=str),
            Item("Boundary", "SMC", "구역의 범위", "Extent of the zone", children=[shape(), pose()]),
        ]),
        Item("Aisles", "SML", "복도 목록. 사람이나 운송수단이 지나다니도록 비워 둔 길",
             "List of aisles: ways kept free for people and transport units to pass", "ZeroToMany",
             element_name="Aisle", children=[
            Item("AisleId", "PROP", "복도 이름", "Name of the aisle", value_type=str),
            Item("Width", "PROP", "복도의 폭", "Width of the aisle", "ZeroToOne", value_type=float, unit="m"),
            Item("Segments", "SML", "복도의 중심선을 이루는 구간 목록", "List of segments forming the centre line of the aisle",
                 "OneToMany", element_name="Segment", children=[
                Item("Start", "SMC", "구간의 시작점", "Start point of the segment", children=xyz("m", "시작점", "start point")),
                Item("End", "SMC", "구간의 끝점", "End point of the segment", children=xyz("m", "끝점", "end point")),
            ]),
        ]),
    ]


def condition_check(output_name, output_ko, output_en):
    """현재값을 받아 조건이 충족되었는지를 돌려주는 연산."""
    return Item("CheckStatus", "OPER", "현재값과 기준값을 비교해 조건의 충족 여부를 돌려주는 연산",
                "Operation that compares the current value with the target value and returns whether the condition is met",
                children=[Item("CheckCurrentValue", "PROP", "비교 대상 현재값", "Current value to compare", value_type=float)],
                outputs=[Item(output_name, "PROP", output_ko, output_en, value_type=bool)])


def simulation_relations():
    """미리 정하는 규칙. 스스로 정의되는 것(제품, 자원, 창고, 공간, 공정) 사이의 관계를 여기에 둔다."""
    return Item("Relations", "SMC", "원천 모델의 요소 사이의 관계", "Relations between the elements of the source models", children=[
        Item("Placements", "SML", "배치 목록. 어떤 유닛이 공간의 어디에 놓이는가",
             "List of placements: which unit is placed where in the space", "ZeroToMany", element_name="Placement", children=[
            Item("UnitCode", "PROP", "놓이는 유닛의 코드. Resource 풀에 등록된 유닛 코드와 같으면 그 유닛의 세부 내용으로 이어진다",
                 "Code of the placed unit; when it equals a unit code registered in the resource pool, it leads to "
                 "the details of that unit", value_type=str),
            Item("ZoneId", "PROP", "유닛이 놓인 구역. Layout 의 Zones 에 있는 구역 이름",
                 "Zone the unit is placed in; name of a zone in Zones of the layout", "ZeroToOne", value_type=str),
            pose(),
        ]),
        Item("ProcessFlows", "SML", "공정 흐름 목록. 선행 공정과 후행 공정의 순서",
             "List of process flows: order of preceding and following processes", "ZeroToMany",
             element_name="ProcessFlow", children=[
            Item("FromProcessRef", "REF", "선행 공정의 참조", "Reference to the preceding process"),
            Item("ToProcessRef", "REF", "후행 공정의 참조", "Reference to the following process"),
            Item("BranchProbability", "PROP", "공정 분기 확률. 같은 선행 공정에서 나가는 흐름의 합은 1",
                 "Branch probability; flows leaving the same preceding process sum to 1", "ZeroToOne", value_type=float),
            Item("EntryConditionList", "SML", "후행 공정 진입 조건 목록. 항목 사이는 OR",
                 "List of entry conditions of the following process; entries are combined with OR", "ZeroToMany",
                 element_name="EntryCondition", children=[
                Item("ConditionList", "REFS", "동시에 충족해야 하는 조건의 참조 목록. 항목 사이는 AND",
                     "References to conditions that must hold together; entries are combined with AND",
                     element_name="ConditionListRef"),
            ]),
        ]),
        Item("TransportFlows", "SML", "운송 흐름 목록. 무엇이 어디에서 어디로 어느 길로 옮겨지는가",
             "List of transport flows: what is moved from where to where along which way", "ZeroToMany",
             element_name="TransportFlow", children=[
            Item("FromProcessRef", "REF", "선행 공정의 참조", "Reference to the preceding process", "ZeroToOne"),
            Item("ToProcessRef", "REF", "후행 공정의 참조", "Reference to the following process", "ZeroToOne"),
            Item("FromZoneId", "PROP", "출발 구역. Layout 의 Zones 에 있는 구역 이름",
                 "Zone of departure; name of a zone in Zones of the layout", "ZeroToOne", value_type=str),
            Item("ToZoneId", "PROP", "도착 구역. Layout 의 Zones 에 있는 구역 이름",
                 "Zone of arrival; name of a zone in Zones of the layout", "ZeroToOne", value_type=str),
            Item("RouteAisleIds", "SML", "지나는 복도의 목록. 지나는 순서대로 적는다",
                 "List of aisles passed, in the order they are passed", "ZeroToMany", element_name="RouteAisle", children=[
                Item("AisleId", "PROP", "복도 이름. Layout 의 Aisles 에 있는 이름", "Name of an aisle in Aisles of the layout",
                     value_type=str),
            ]),
            Item("Distance", "PROP", "이동 거리", "Distance of the movement", "ZeroToOne", value_type=float, unit="m"),
            Item("TransportTime", "PROP", "이동 시간", "Time of the movement", "ZeroToOne", value_type=float, unit="h"),
            Item("TransportResourceGroupRef", "REF", "운반에 쓰는 운송수단 그룹의 참조", "Reference to the transport group used",
                 "ZeroToOne"),
            Item("TransportResourceUnitRef", "REF", "특정 운송수단을 지정할 때 그 유닛의 참조",
                 "Reference to the unit when a specific transport unit is assigned", "ZeroToOne"),
        ]),
        Item("Recipes", "SML", "레시피 목록. 공정마다 투입 품목, 산출 품목, 수행 자원",
             "List of recipes: input items, output item and performing resource of each process", "ZeroToMany",
             element_name="Recipe", children=[
            Item("ProcessCode", "REF", "레시피를 수행하는 공정의 참조", "Reference to the process that performs the recipe"),
            Item("InputItemCodeList", "SML", "투입 품목 목록", "List of input items", "ZeroToMany",
                 element_name="InputItem", children=[
                Item("InputItemCodeRef", "REF", "투입 품목의 참조", "Reference to the input item"),
                Item("InputItemQuantity", "PROP", "투입 수량", "Quantity of the input item", value_type=float),
            ]),
            Item("OutputItemCode", "PROP", "산출 품목 코드", "Code of the output item", "ZeroToOne", value_type=str),
            Item("ResourceGroupRef", "REF", "공정을 수행하는 자원 그룹의 참조", "Reference to the resource group that performs "
                 "the process", "ZeroToOne"),
            Item("ResourceUnitRef", "REF", "특정 자원을 지정할 때 그 유닛의 참조",
                 "Reference to the unit when a specific resource is assigned", "ZeroToOne"),
            Item("CycleTime", "PROP", "1 회 공정 소요 시간", "Time one run of the process takes", "ZeroToOne",
                 value_type=float, unit="h"),
        ]),
        Item("Events", "SML", "확률적으로 발생하는 사건 목록 (고장, 불량, 긴급 주문 등)",
             "List of events occurring at random (breakdown, defect, rush order, ...)", "ZeroToMany",
             element_name="Event", children=[
            Item("EventCode", "PROP", "사건 코드", "Code of the event", value_type=str),
            Item("TriggerDistribution", "SMC", "사건 발생 간격의 확률분포", "Probability distribution of the interval between events",
                 children=[
                Item("DistributionType", "PROP", "확률분포의 종류 (Const, Uniform, Normal, Lognorm, Exponential, Weibull, Triang)",
                     "Kind of distribution (Const, Uniform, Normal, Lognorm, Exponential, Weibull, Triang)", value_type=str),
                Item("Parameters", "SML", "분포 모수 목록. 순서는 분포의 종류가 정한다",
                     "List of distribution parameters, ordered as the kind of distribution defines", "ZeroToMany",
                     element_name="Parameter", children=[
                    Item("DistributionParameter", "PROP", "분포 모수 값", "Value of a distribution parameter", value_type=float),
                ]),
            ]),
            Item("TargetUnitResourceRef", "REF", "사건이 적용되는 유닛의 참조", "Reference to the unit the event applies to",
                 "ZeroToOne"),
            Item("TargetProcessRef", "REF", "사건이 적용되는 공정의 참조", "Reference to the process the event applies to",
                 "ZeroToOne"),
            Item("TargetItemRef", "REF", "사건이 적용되는 품목의 참조", "Reference to the item the event applies to", "ZeroToOne"),
        ]),
        Item("ReplenishConditions", "SML", "재고 보충 조건 목록", "List of replenishment conditions", "ZeroToMany",
             element_name="ReplenishCondition", children=[
            Item("TargetValue", "PROP", "보충 판정 기준값", "Target value for the replenishment decision", value_type=float),
            Item("Comparator", "PROP", "현재 재고와 기준값의 비교 연산자", "Comparator between current stock and target value",
                 value_type=str),
            condition_check("IsTriggered", "보충 조건의 충족 여부", "Whether the replenishment condition is met"),
            Item("SupplierRef", "REF", "보충할 품목의 공급처 참조", "Reference to the supplier of the item to replenish", "ZeroToOne"),
        ]),
    ])


def simulation_structure():
    """한 번의 시뮬레이션을 정의한다. 값을 직접 갖지 않고 다른 모델을 참조로 잇는다.

    앞의 다섯 묶음은 미리 정하는 것이고, RuntimeStatus 는 실행 중에 정해지는 것이다.
    """
    return [
        metadata(with_axes=False),
        Item("Scope", "SMC", "시뮬레이션의 대상 범위", "Scope of the simulation", children=[
            Item("ScopeLevel", "PROP", "범위의 수준 (Factory, Line, Cell, Unit)", "Level of the scope (Factory, Line, Cell, Unit)",
                 value_type=str),
            Item("TargetRef", "REF", "대상을 가리키는 참조", "Reference to the target", "ZeroToOne"),
            Item("SubSimulations", "REFS", "이 시뮬레이션이 포함하는 하위 시뮬레이션의 참조 목록",
                 "References to the simulations contained in this one", "ZeroToOne", element_name="SubSimulationRef"),
        ]),
        Item("SimConnector", "SMC", "시뮬레이션이 잇는 원천 모델과 그 사이의 관계",
             "Source models connected by the simulation and the relations between them", children=[
            Item("SourceModels", "SMC", "시뮬레이션이 참조하는 원천 모델", "Source models referenced by the simulation", children=[
                Item("ProductModelRef", "REF", "제품 구조의 참조", "Reference to the product structure", "ZeroToOne"),
                Item("ProcessModelRef", "REF", "공정의 참조", "Reference to the processes", "ZeroToOne"),
                Item("ResourceModelRef", "REF", "Resource 풀의 참조", "Reference to the resource pool", "ZeroToOne"),
                Item("WarehouseModelRef", "REF", "창고의 참조", "Reference to the warehouse", "ZeroToOne"),
                Item("LayoutModelRef", "REF", "Layout 의 참조", "Reference to the layout", "ZeroToOne"),
            ]),
            simulation_relations(),
        ]),
        Item("SimulationConfiguration", "SMC", "시뮬레이션 실행 설정", "Settings of the simulation run", children=[
            Item("BaseUnits", "SMC", "시뮬레이션 실행 단위", "Units of the simulation run", children=[
                Item("TimeUnit", "PROP", "시간 값의 기준 단위 (s, min, h, d)", "Unit of time values (s, min, h, d)", value_type=str),
                Item("DistanceUnit", "PROP", "거리 값의 기준 단위 (mm, m, km)", "Unit of distance values (mm, m, km)",
                     value_type=str),
            ]),
            Item("Run", "SMC", "시뮬레이션 실행 조건", "Conditions of the run", children=[
                Item("RunLength", "PROP", "1 회 실행의 최대 길이 (TimeUnit 기준)", "Maximum length of one run (in TimeUnit)",
                     value_type=float),
                Item("Replications", "PROP", "반복 실행 횟수", "Number of replications", value_type=int),
                Item("AnimationOption", "PROP", "애니메이션 표시 여부", "Whether animation is shown", "ZeroToOne", value_type=bool),
            ]),
            Item("TerminationConditions", "SMC", "시뮬레이션 종료 조건", "Termination conditions", "ZeroToOne", children=[
                Item("CombineMode", "PROP", "조건이 여럿일 때의 결합 방식 (AND, OR)", "How several conditions are combined (AND, OR)",
                     value_type=str),
                Item("TerminationCondition", "SML", "종료 조건 목록", "List of termination conditions", "OneToMany",
                     element_name="Condition", children=[
                    Item("TargetValue", "PROP", "종료 판정 기준값", "Target value for termination", value_type=float),
                    Item("Comparator", "PROP", "현재값과 기준값의 비교 연산자", "Comparator between current and target value",
                         value_type=str),
                    condition_check("IsTerminated", "종료 조건의 충족 여부", "Whether the termination condition is met"),
                ]),
            ]),
        ]),
        Item("SimulationTools", "SML", "시뮬레이터 목록. 같은 모델을 실행하는 시뮬레이터마다 하나씩 적는다",
             "List of simulators, one for each simulator that runs the same model", "ZeroToMany",
             element_name="SimulationTool", children=[
            Item("ToolName", "PROP", "시뮬레이터 이름", "Name of the simulator", value_type=str),
            Item("ToolVersion", "PROP", "시뮬레이터 버전", "Version of the simulator", "ZeroToOne", value_type=str),
            Item("FileExtension", "PROP", "이 시뮬레이터의 모델 파일 확장자", "File extension of the model file of this simulator",
                 "ZeroToOne", value_type=str),
            Item("ModelFile", "FILE", "이 시뮬레이터용으로 만들어진 모델 파일", "Model file generated for this simulator", "ZeroToOne"),
        ]),
        Item("RuntimeStatus", "SMC", "시뮬레이션 실행 중에 기록되는 정보", "Information recorded while the simulation runs",
             "ZeroToOne", children=[
            Item("RecordDefinitions", "SML", "기록되는 실행 변수의 정의 목록", "List of definitions of the recorded run variables",
                 "ZeroToMany", element_name="RecordDefinition", children=[
                Item("RecordName", "PROP", "기록 변수 이름", "Name of the recorded variable", value_type=str),
                Item("RecordUnit", "PROP", "기록 변수의 단위", "Unit of the recorded variable", "ZeroToOne", value_type=str),
            ]),
            Item("Segments", "SML", "실행 기록 구간 목록", "List of recorded segments", "ZeroToMany",
                 element_name="Segment", children=[
                Item("Name", "PROP", "구간 이름", "Name of the segment", value_type=str),
                Item("ToolName", "PROP", "이 구간을 실행한 시뮬레이터의 이름", "Name of the simulator that ran this segment",
                     "ZeroToOne", value_type=str),
                Item("SamplingInterval", "PROP", "기록 주기 (TimeUnit 기준)", "Sampling interval (in TimeUnit)", "ZeroToOne",
                     value_type=float),
                Item("StartTime", "PROP", "구간 시작 시각 (TimeUnit 기준)", "Start time of the segment (in TimeUnit)", value_type=float),
                Item("EndTime", "PROP", "구간 종료 시각 (TimeUnit 기준)", "End time of the segment (in TimeUnit)", "ZeroToOne",
                     value_type=float),
                Item("State", "PROP", "구간 기록 상태 (InProgress, Completed)", "State of the segment (InProgress, Completed)",
                     value_type=str),
                Item("EndpointRef", "REF", "구간 기록 데이터가 저장된 위치의 참조", "Reference to where the segment data is stored",
                     "ZeroToOne"),
            ]),
        ]),
    ]


# Template 의 버전 (version, revision).
# 유닛 Submodel 은 Level 1 을 다시 짰으므로 2/0 이다. Worker 는 새로 만들었다.
# Resource 풀은 WorkerUnit 에 WorkerRef 를 더해 1/2 다.
# Layout 은 배치를 Simulation 으로 옮기고 경로를 복도로 바꿔 2/0, Simulation 은 중립 모델을 담도록 다시 짜 2/0 이다.
TEMPLATE_VERSIONS = {"Machine": ("2", "0"), "Robot": ("2", "0"), "Transport": ("2", "0"), "Worker": ("1", "0"),
                     "Resource": ("1", "2"), "Layout": ("2", "0"), "Simulation": ("2", "0")}

# 유닛 Submodel 네 종
UNIT_SUBMODELS = {
    "Machine": ("설비 한 대의 외형, 구동부, 자재 흐름, 전기 특성",
                "Appearance, drive units, material flow and electrical characteristics of one machine unit"),
    "Robot": ("로봇 한 대의 외형, 구동부, 자재 흐름, 전기 특성",
              "Appearance, drive units, material flow and electrical characteristics of one robot unit"),
    "Transport": ("운송수단 한 대의 외형, 구동부, 자재 흐름, 전기 특성",
                  "Appearance, drive units, material flow and electrical characteristics of one transport unit"),
    "Worker": ("작업자 한 명의 외형. 구동부와 자재 흐름은 작업 위치와 업무가 정해지면 확장한다",
              "Appearance of one human worker; drive units and material flow are extended once the work position "
              "and tasks are defined"),
}
LAYOUT_SUBMODEL = ("공간의 구조. 바닥에서 시작해 벽, 구역, 복도가 덧붙는다",
                   "Structure of the space; starts from the floor and grows with walls, zones and aisles")
SIMULATION_SUBMODEL = ("한 번의 시뮬레이션. 원천 모델을 참조로 잇고 그 사이의 관계와 실행 조건을 정한다",
                       "One simulation: connects the source models by reference and defines the relations between "
                       "them and the conditions of the run")


def template_structure(name):
    """Template 이름으로 (항목 정의, 설명) 을 돌려준다. 프롬프트와 Instance 를 만드는 코드가 함께 쓴다."""
    if name == "Layout":
        return layout_structure(), LAYOUT_SUBMODEL
    if name == "Simulation":
        return simulation_structure(), SIMULATION_SUBMODEL
    return unit_structure(name), UNIT_SUBMODELS[name]
