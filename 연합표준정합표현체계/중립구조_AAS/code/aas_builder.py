"""aas_structure.py 의 항목 정의를 AAS 객체로 바꾼다.

같은 정의에서 두 가지를 만든다.
    Template : 값이 없는 구조. 항목마다 필수 여부(Cardinality)가 붙는다.
    Instance : 값이 채워진 것. 구조는 Template 과 같고, 값이 없는 항목은 비운 채로 남는다.
               값마다 근거(ValueOrigin, SourceDocument)를 붙일 수 있다.

값에 붙는 한정자(Qualifier)의 이름과 뜻은 QUALIFIER_TERMS 에 있고, Template 에도 ConceptDescription 으로 들어간다.

식별자는 기존 템플릿의 규칙을 따른다.
    https://www.smart-factory.kr/ids/{aas, asset, sm, cd}/{이름}/{버전}
"""
from dataclasses import dataclass
from typing import Optional

from basyx.aas import model
from basyx.aas.adapter import aasx

from aas_structure import COMPONENT_NAMES, TEMPLATE_VERSIONS

ID_ROOT = "https://www.smart-factory.kr/ids"
CARDINALITY_ID = "https://admin-shell.io/SubmodelTemplates/Cardinality/1/0"
IEC61360_ID = "https://admin-shell.io/DataSpecificationTemplates/DataSpecificationIec61360/3/0"
CONCEPT_VERSION = ("1", "0")
MESH_CONTENT_TYPE = "model/stl"
QUALIFIER_TERMS = {
    "ValueOrigin": ("값의 출처 구분. Mapped 는 근거 문서에 적힌 값을 그대로 옮긴 것, "
                    "Inferred 는 근거 문서의 내용에서 계산하거나 판단한 것, Assumed 는 근거 문서 없이 가정한 것",
                    "Origin of the value: Mapped when copied as written in a source document, Inferred when computed "
                    "or judged from its content, Assumed when set without a source document"),
    "SourceDocument": ("값의 근거 문서와 그 안의 위치 (쪽, 표, 그림)",
                       "Document the value is based on and the place in it (page, table, figure)"),
    "Unit": ("값의 단위. 근거 문서의 단위 그대로 적는다", "Unit of the value, as written in the source document"),
    "ReviewStatus": ("모델러의 검토 상태. Proposed 는 제안됨, Accepted 는 반영, Modified 는 수정 후 반영, Rejected 는 미반영",
                     "Review status by the modeller: Proposed, Accepted, Modified (accepted after change) or Rejected"),
    "AppliedRule": ("값을 채울 때 쓴 규칙의 이름 (M1 에서 A3)", "Name of the rule used to fill the value (M1 to A3)"),
    "Reasoning": ("값을 계산하거나 판단하거나 가정한 과정", "How the value was computed, judged or assumed"),
}


@dataclass
class Provenance:
    """값의 근거. origin 은 Mapped, Inferred, Assumed 중 하나, source 는 근거 문서와 위치, unit 은 근거 문서의 단위,
    reasoning 은 추론 과정, review 는 모델러의 검토 상태, rule 은 값을 채울 때 쓴 규칙의 이름."""
    origin: Optional[str]
    source: Optional[str]
    unit: Optional[str] = None
    reasoning: Optional[str] = None
    review: Optional[str] = None
    rule: Optional[str] = None


@dataclass
class Sourced:
    """값에 근거를 함께 묶는다."""
    value: object
    provenance: Provenance


def concept_id(name):
    return f"{ID_ROOT}/cd/{name}/{CONCEPT_VERSION[0]}/{CONCEPT_VERSION[1]}"


def template_id(group, name):
    version, revision = TEMPLATE_VERSIONS[name]
    return f"{ID_ROOT}/{group}/{name}/{version}/{revision}"


def global_reference(identifier):
    return model.ExternalReference((model.Key(model.KeyTypes.GLOBAL_REFERENCE, identifier),))


def submodel_reference(submodel_id):
    return model.ModelReference((model.Key(model.KeyTypes.SUBMODEL, submodel_id),), model.Submodel)


def list_entry_reference(submodel_id, list_id_short, index):
    """Submodel 안의 목록에서 index 번째 항목을 가리킨다."""
    return model.ModelReference((
        model.Key(model.KeyTypes.SUBMODEL, submodel_id),
        model.Key(model.KeyTypes.SUBMODEL_ELEMENT_LIST, list_id_short),
        model.Key(model.KeyTypes.SUBMODEL_ELEMENT_COLLECTION, str(index)),
    ), model.SubmodelElementCollection)


class ConceptRegistry:
    """항목 이름마다 ConceptDescription 을 하나씩 만든다.

    semanticId 는 이 ConceptDescription 의 id 를 가리킨다.
    XValue, YValue 같은 성분 이름은 여러 묶음에서 함께 쓰이므로 뜻을 일반적으로 적는다.
    """

    def __init__(self):
        self.concepts = {}

    def add(self, name, definition_ko, definition_en, unit=None):
        if name in self.concepts:
            return
        if name in COMPONENT_NAMES.values():
            definition_ko = f"{name} 성분"
            definition_en = f"{name} component"
            unit = None
        content = model.DataSpecificationIEC61360(
            preferred_name=model.PreferredNameTypeIEC61360({"en": name}),
            definition=model.DefinitionTypeIEC61360({"en": definition_en, "ko": definition_ko}),
            unit=unit,
        )
        self.concepts[name] = model.ConceptDescription(
            concept_id(name), id_short=name,
            embedded_data_specifications=[model.EmbeddedDataSpecification(global_reference(IEC61360_ID), content)],
        )

    def add_item(self, item):
        child_units = {child.unit for child in item.children}
        unit = item.unit
        if item.kind == "SMC" and len(child_units) == 1:
            unit = child_units.pop()
        self.add(item.id_short, item.definition_ko, item.definition_en, unit)
        if item.element_name is not None:
            self.add(item.element_name, f"{item.definition_ko}의 항목 하나", f"One entry of: {item.definition_en}")


def value_type_of(item):
    if item.value_type == "date":
        return model.datatypes.Date
    return item.value_type


def cardinality_qualifier(cardinality):
    return model.Qualifier("SMT/Cardinality", str, cardinality, kind=model.QualifierKind.TEMPLATE_QUALIFIER,
                           semantic_id=global_reference(CARDINALITY_ID))


def provenance_qualifiers(provenance, registry):
    qualifiers = []
    for term, text in (("ValueOrigin", provenance.origin), ("SourceDocument", provenance.source),
                       ("Unit", provenance.unit), ("AppliedRule", provenance.rule),
                       ("Reasoning", provenance.reasoning),
                       ("ReviewStatus", provenance.review)):
        if text is None:
            continue
        registry.add(term, *QUALIFIER_TERMS[term])
        qualifiers.append(model.Qualifier(term, str, text, kind=model.QualifierKind.VALUE_QUALIFIER,
                                          semantic_id=global_reference(concept_id(term))))
    return qualifiers


def build_element(item, value, registry, as_template, in_list=False):
    """항목 하나를 AAS 요소로 만든다.

    Instance 에서도 Template 의 항목은 하나도 빠지지 않는다. 값이 없는 항목은 값을 비운 채로 남긴다.
    목록은 채워진 항목만큼만 늘어나고, 늘어난 항목은 모두 같은 구성을 갖는다.
    """
    qualifiers = []
    if isinstance(value, Sourced):
        qualifiers = provenance_qualifiers(value.provenance, registry)
        value = value.value
    if as_template:
        qualifiers = [cardinality_qualifier(item.cardinality)]

    registry.add_item(item)
    common = dict(
        id_short=None if in_list else item.id_short,
        description=model.MultiLanguageTextType({"ko": item.definition_ko}),
        semantic_id=global_reference(concept_id(item.id_short)),
        qualifier=qualifiers,
    )

    if item.kind == "PROP":
        return model.Property(value_type=value_type_of(item), value=value, **common)
    if item.kind == "RANGE":
        low, high = value if value is not None else (None, None)
        return model.Range(value_type=value_type_of(item), min=low, max=high, **common)
    if item.kind == "REF":
        return model.ReferenceElement(value=value, **common)
    if item.kind == "REFS":
        entry_semantic = global_reference(concept_id(item.element_name))
        references = [None] if as_template else (value or [])
        entries = [model.ReferenceElement(None, value=reference, semantic_id=entry_semantic) for reference in references]
        return model.SubmodelElementList(type_value_list_element=model.ReferenceElement, value=entries,
                                         semantic_id_list_element=entry_semantic, **common)
    if item.kind == "SMC":
        children = build_children(item.children, value, registry, as_template)
        return model.SubmodelElementCollection(value=children, **common)
    if item.kind == "FILE":
        return model.File(content_type=MESH_CONTENT_TYPE, value=value, **common)
    if item.kind == "OPER":
        variables = [[build_element(variable, None, registry, as_template) for variable in group]
                     for group in (item.children, item.outputs)]
        return model.Operation(input_variable=variables[0], output_variable=variables[1], **common)
    if item.kind == "SML":
        entry_semantic = global_reference(concept_id(item.element_name))
        entry_values = [None] if as_template else (value or [])
        if item.reserved:
            entry_values = []
        entries = []
        for entry_value in entry_values:
            entry_qualifiers = [cardinality_qualifier(item.cardinality)] if as_template else []
            if isinstance(entry_value, Sourced):
                entry_qualifiers = provenance_qualifiers(entry_value.provenance, registry)
                entry_value = entry_value.value
            entries.append(model.SubmodelElementCollection(
                None, value=build_children(item.children, entry_value, registry, as_template),
                semantic_id=entry_semantic, qualifier=entry_qualifiers))
        return model.SubmodelElementList(type_value_list_element=model.SubmodelElementCollection, value=entries,
                                         semantic_id_list_element=entry_semantic, **common)
    raise ValueError(f"{item.id_short}: kind {item.kind} is not supported")


def build_children(items, values, registry, as_template):
    values = values or {}
    elements = [build_element(item, values.get(item.id_short), registry, as_template) for item in items]
    return [element for element in elements if element is not None]


def build_template(name, description, items):
    """값이 없는 Template AAS 한 벌(AAS, Submodel, ConceptDescription)을 만든다."""
    registry = ConceptRegistry()
    for term, definitions in QUALIFIER_TERMS.items():
        registry.add(term, *definitions)
    submodel = model.Submodel(
        template_id("sm", name), build_children(items, None, registry, as_template=True), id_short=name,
        description=model.MultiLanguageTextType({"ko": description[0], "en": description[1]}),
        administration=model.AdministrativeInformation(*TEMPLATE_VERSIONS[name]),
        semantic_id=global_reference(template_id("sm", name)), kind=model.ModellingKind.TEMPLATE,
    )
    shell = model.AssetAdministrationShell(
        model.AssetInformation(model.AssetKind.TYPE, template_id("asset", name)), template_id("aas", name),
        id_short=name, administration=model.AdministrativeInformation(*TEMPLATE_VERSIONS[name]),
        submodel={submodel_reference(submodel.id)},
    )
    return [shell, submodel] + list(registry.concepts.values())


def instance_ids(instance_name, submodel_name):
    """Instance 의 식별자. 사업장 코드와 설비 코드의 형식이 정해지기 전까지 쓰는 임시 규칙이다."""
    return {
        "aas": f"{ID_ROOT}/aas/{instance_name}",
        "asset": f"{ID_ROOT}/asset/{instance_name}",
        "sm": f"{ID_ROOT}/sm/{instance_name}/{submodel_name}",
    }


def build_instance(instance_name, submodel_name, description, items, values, version):
    """값이 채워진 Instance AAS 한 벌을 만든다.

    version 은 (version, revision, patch) 세 자리다.
    AAS 표준의 버전 칸은 둘뿐이므로 앞의 두 자리를 administration 에 적고,
    세 자리 전체는 values 의 Metadata/Version 에 적는다.
    templateId 에는 이 Instance 가 생성된 Template 의 id 를 적는다.
    """
    registry = ConceptRegistry()
    ids = instance_ids(instance_name, submodel_name)
    administration = model.AdministrativeInformation(str(version[0]), str(version[1]),
                                                     template_id=template_id("sm", submodel_name))
    submodel = model.Submodel(
        ids["sm"], build_children(items, values, registry, as_template=False), id_short=submodel_name,
        description=model.MultiLanguageTextType({"ko": description[0], "en": description[1]}),
        administration=administration, semantic_id=global_reference(template_id("sm", submodel_name)),
        kind=model.ModellingKind.INSTANCE,
    )
    shell = model.AssetAdministrationShell(
        model.AssetInformation(model.AssetKind.INSTANCE, ids["asset"]), ids["aas"], id_short=instance_name,
        administration=model.AdministrativeInformation(str(version[0]), str(version[1])),
        submodel={submodel_reference(submodel.id)},
    )
    return [shell, submodel] + list(registry.concepts.values())


def write_aasx(objects, path, part_name):
    store = model.DictIdentifiableStore(objects)
    with aasx.AASXWriter(path) as writer:
        writer.write_all_aas_objects(f"/aasx/{part_name}/{part_name}.aas.xml", store, aasx.DictSupplementaryFileContainer())
