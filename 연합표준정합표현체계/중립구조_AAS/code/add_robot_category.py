"""기존 Resource 풀 Template 에 Robot 카테고리와 유닛 참조 항목을 더한다.

실행:  python add_robot_category.py <기존 Resource.aasx> <새 Resource.aasx>

하는 일
    1. Machine 카테고리를 복사해 Robot 카테고리를 만든다 (같은 모양: 그룹, 풀, 유닛).
    2. 유닛 항목에 그 유닛의 Submodel 을 가리키는 참조를 더한다 (MachineRef, RobotRef, TransportRef, WorkerRef).
    3. RobotUnit 에 붙어 있는 설비를 가리키는 HostUnitRef 를 더한다.
    4. 새 항목의 ConceptDescription 을 더하고, Template 의 버전을 1/0 에서 1/2 로 올린다 (구조 확장).
기존 항목의 구성은 바꾸지 않는다. 자원 분류의 설명 문장에만 Robot 을 더한다.
"""
import copy
import shutil
import sys
import zipfile

from lxml import etree

NS = "https://admin-shell.io/aas/3/1"
ID_ROOT = "https://www.smart-factory.kr/ids"
NEW_REVISION = "2"
VERSIONED_IDS = [f"{ID_ROOT}/{group}/Resource/1/" for group in ("aas", "asset", "sm")]
ROBOT_TERMS = {
    "Robot": ("로봇 자원", "Robot resources"),
    "RobotGroup": ("로봇군 목록", "List of robot groups"),
    "RobotGroupCode": ("로봇군 코드", "Code of the robot group"),
    "RobotPool": ("로봇군의 풀", "Pool of the robot group"),
    "RobotUnitList": ("각 로봇군이 보유한 개별 로봇 목록", "References to the robot units of this pool"),
    "RobotUnit": ("개별 로봇 목록", "List of robot units"),
    "RobotUnitCode": ("개별 로봇 코드", "Code of the robot unit"),
}
REFERENCE_TERMS = {
    "MachineRef": ("이 설비 한 대의 Machine Submodel 참조", "Reference to the Machine submodel of this unit"),
    "RobotRef": ("이 로봇 한 대의 Robot Submodel 참조", "Reference to the Robot submodel of this unit"),
    "TransportRef": ("이 운송수단 한 대의 Transport Submodel 참조", "Reference to the Transport submodel of this unit"),
    "WorkerRef": ("이 작업자 한 명의 Worker Submodel 참조", "Reference to the Worker submodel of this unit"),
    "HostUnitRef": ("이 로봇이 붙어 있는 설비 유닛의 참조", "Reference to the machine unit this robot is attached to"),
}


def tag(name):
    return f"{{{NS}}}{name}"


def child_by_id_short(parent, id_short):
    """parent 의 value 안에서 idShort 가 같은 요소를 찾는다."""
    for element in parent.find(tag("value")):
        if element.findtext(tag("idShort")) == id_short:
            return element
    raise ValueError(f"{id_short} is not found")


def rename_machine_to_robot(element):
    """복사한 Machine 가지의 이름, 설명, semanticId 를 Robot 으로 바꾼다. 공통 항목(PoolSize 등)은 그대로 둔다."""
    for node in element.iter():
        if node.text is None:
            continue
        if node.tag == tag("idShort") and node.text.startswith("Machine"):
            node.text = "Robot" + node.text[len("Machine"):]
        elif node.tag == tag("value") and node.text.startswith(f"{ID_ROOT}/cd/Machine"):
            node.text = node.text.replace("/cd/Machine", "/cd/Robot")
        elif node.tag == tag("text"):
            node.text = node.text.replace("설비군", "로봇군").replace("설비", "로봇")


def reference_element(id_short, pattern):
    """pattern(기존 ReferenceElement)의 틀을 복사해 이름과 뜻만 바꾼 참조 항목을 만든다."""
    element = copy.deepcopy(pattern)
    element.find(tag("idShort")).text = id_short
    element.find(tag("description")).find(f".//{tag('text')}").text = REFERENCE_TERMS[id_short][0]
    element.find(tag("semanticId")).find(f".//{tag('value')}").text = f"{ID_ROOT}/cd/{id_short}/1/0"
    return element


def concept_description(pattern, id_short, definition_ko, definition_en):
    """pattern(기존 ConceptDescription)의 틀을 복사해 새 항목의 뜻을 적는다."""
    concept = copy.deepcopy(pattern)
    concept.find(tag("idShort")).text = id_short
    concept.find(tag("id")).text = f"{ID_ROOT}/cd/{id_short}/1/0"
    for name in ("preferredName", "shortName"):
        for node in concept.iter(tag(name)):
            node.find(f".//{tag('text')}").text = id_short
    for node in concept.iter(tag("langStringDefinitionTypeIec61360")):
        language = node.findtext(tag("language"))
        node.find(tag("text")).text = definition_en if language == "en" else definition_ko
    return concept


def unit_entry(category, id_short):
    """카테고리의 유닛 목록에서 항목 하나의 구성(SubmodelElementCollection)을 돌려준다."""
    unit_list = child_by_id_short(category, id_short)
    return unit_list.find(tag("value")).find(tag("submodelElementCollection"))


def add_robot_category(root):
    submodel = root.find(f".//{tag('submodel')}")
    categories = submodel.find(tag("submodelElements")).find(tag("submodelElementCollection"))
    machine = child_by_id_short(categories, "Machine")
    worker = child_by_id_short(categories, "Worker")
    transport = child_by_id_short(categories, "Transport")

    robot = copy.deepcopy(machine)
    rename_machine_to_robot(robot)
    machine.addnext(robot)

    reference_pattern = unit_entry(worker, "WorkerUnit").find(tag("value")).find(tag("referenceElement"))
    additions = [(machine, "MachineUnit", ["MachineRef"]), (robot, "RobotUnit", ["RobotRef", "HostUnitRef"]),
                 (transport, "TransportUnit", ["TransportRef"]), (worker, "WorkerUnit", ["WorkerRef"])]
    for category, unit_list_name, reference_names in additions:
        entry_value = unit_entry(category, unit_list_name).find(tag("value"))
        for name in reference_names:
            entry_value.append(reference_element(name, reference_pattern))

    concepts = root.find(tag("conceptDescriptions"))
    concept_pattern = next(c for c in concepts if c.findtext(tag("idShort")) == "MachineUnitList")
    for id_short, (definition_ko, definition_en) in {**ROBOT_TERMS, **REFERENCE_TERMS}.items():
        concepts.append(concept_description(concept_pattern, id_short, definition_ko, definition_en))

    for owner in (root.find(f".//{tag('assetAdministrationShell')}"), submodel):
        owner.find(tag("administration")).find(tag("revision")).text = NEW_REVISION
    for node in root.iter():
        if node.text is None:
            continue
        if node.text in [prefix + "0" for prefix in VERSIONED_IDS]:
            node.text = node.text[:-1] + NEW_REVISION
        elif node.tag.endswith("text"):
            node.text = node.text.replace("설비(Machine), 작업자(Worker)", "설비(Machine), 로봇(Robot), 작업자(Worker)")
            node.text = node.text.replace("Machine, Worker, Transport", "Machine, Robot, Worker, Transport")
            node.text = node.text.replace("(machines, workers, transport means)", "(machines, robots, workers, transport means)")


def main(source_path, target_path):
    shutil.copyfile(source_path, target_path)
    with zipfile.ZipFile(source_path) as source:
        part_name = next(n for n in source.namelist() if n.endswith(".aas.xml"))
        root = etree.fromstring(source.read(part_name))
        other_parts = {n: source.read(n) for n in source.namelist() if n != part_name}
    add_robot_category(root)
    with zipfile.ZipFile(target_path, "w", zipfile.ZIP_DEFLATED) as target:
        for name, data in other_parts.items():
            target.writestr(name, data)
        target.writestr(part_name, etree.tostring(root, xml_declaration=True, encoding="utf-8"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
