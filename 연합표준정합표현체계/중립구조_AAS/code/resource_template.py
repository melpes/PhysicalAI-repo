"""Resource Template 한 벌을 만든다.

하나의 AAS(Resource) 아래에 Submodel 다섯 개가 놓인다.
    Resource  : 자원 풀. 기존 Template 에 Robot 카테고리와 유닛 참조 항목을 더한 것
    Machine, Robot, Transport, Worker : 유닛 한 대의 상세. 풀의 유닛 항목이 참조로 가리킨다

AAS 표준에서는 Submodel 안에 Submodel 을 넣을 수 없다.
그래서 유닛 Submodel 을 풀과 같은 AAS 에 두어 Resource 에 속한다는 것을 나타낸다.
"""
import copy
import io
import zipfile

from basyx.aas import model
from basyx.aas.adapter.xml import write_aas_xml_file
from lxml import etree

from add_robot_category import add_robot_category, tag


def objects_to_xml(objects):
    """AAS 객체 목록을 XML 로 바꾼다."""
    buffer = io.BytesIO()
    write_aas_xml_file(buffer, model.DictIdentifiableStore(objects))
    return etree.fromstring(buffer.getvalue())


def merge_unit_templates(pool_root, unit_root):
    """유닛 Template 의 Submodel 과 ConceptDescription 을 풀의 XML 에 더하고, 풀의 AAS 가 그 Submodel 을 가리키게 한다."""
    shell = pool_root.find(f".//{tag('assetAdministrationShell')}")
    references = shell.find(tag("submodels"))
    reference_pattern = references.find(tag("reference"))
    submodels = pool_root.find(tag("submodels"))
    for submodel in unit_root.find(tag("submodels")):
        submodels.append(submodel)
        reference = copy.deepcopy(reference_pattern)
        reference.find(f".//{tag('value')}").text = submodel.findtext(tag("id"))
        references.append(reference)

    concepts = pool_root.find(tag("conceptDescriptions"))
    known_ids = {concept.findtext(tag("id")) for concept in concepts}
    for concept in unit_root.find(tag("conceptDescriptions")):
        if concept.findtext(tag("id")) not in known_ids:
            concepts.append(concept)


def build_resource_template(source_pool_path, target_path, unit_template_objects):
    """기존 풀 Template(source_pool_path)과 유닛 Template 객체들로 Resource Template AASX 를 만든다."""
    with zipfile.ZipFile(source_pool_path) as source:
        part_name = next(n for n in source.namelist() if n.endswith(".aas.xml"))
        pool_root = etree.fromstring(source.read(part_name))
        other_parts = {n: source.read(n) for n in source.namelist() if n != part_name}
    add_robot_category(pool_root)
    # 유닛 Template 네 벌은 같은 ConceptDescription 을 함께 쓰므로 id 가 같은 것은 하나만 남긴다.
    submodels_and_concepts = {o.id: o for o in unit_template_objects if not isinstance(o, model.AssetAdministrationShell)}
    merge_unit_templates(pool_root, objects_to_xml(submodels_and_concepts.values()))
    etree.cleanup_namespaces(pool_root)
    with zipfile.ZipFile(target_path, "w", zipfile.ZIP_DEFLATED) as target:
        for name, data in other_parts.items():
            target.writestr(name, data)
        target.writestr(part_name, etree.tostring(pool_root, xml_declaration=True, encoding="utf-8"))
