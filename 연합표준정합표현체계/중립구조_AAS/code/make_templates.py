"""Template AASX 와 구조표를 만든다. 값은 넣지 않는다.

실행:  python make_templates.py <기존 Resource.aasx 경로> <출력 폴더>

만드는 파일
    Resource.aasx       : AAS 하나(Resource) 아래에 풀과 유닛 Template 네 종 (Machine, Robot, Transport, Worker)
    Machine.aasx, Robot.aasx, Transport.aasx, Worker.aasx
                        : Resource.aasx 에서 유닛 Template 을 하나씩 꺼낸 것. 내용과 id 는 Resource.aasx 안의 것과 같다.
                          대상 한 대의 값을 채울 때는 그 카테고리의 파일 하나만 보면 된다
    Layout.aasx         : 공간 구조 Template
    Simulation.aasx     : 시뮬레이션 Template
    Template_구조표.md  : 항목의 경로, 종류, 필수 여부, 기준 단위, 뜻. 추출 프롬프트가 읽는 내용과 같다
"""
import sys
from pathlib import Path

from basyx.aas import model

from aas_builder import QUALIFIER_TERMS, build_template, submodel_reference, template_id, write_aasx
from aas_structure import TEMPLATE_VERSIONS, UNIT_SUBMODELS, pose, shape, template_structure, unit_structure
from resource_template import build_resource_template

KIND_NAMES = {"SMC": "묶음", "SML": "목록", "PROP": "값", "RANGE": "범위", "REF": "참조", "REFS": "참조 목록", "FILE": "파일",
              "OPER": "연산"}
CARDINALITY_NAMES = {"One": "필수", "ZeroToOne": "선택", "OneToMany": "하나 이상", "ZeroToMany": "없거나 여러 개"}
SHARED_GROUPS = ("Shape", "Pose")


def table_rows(items, parent_path, expand_shared=False):
    """항목을 위에서 아래로 훑어 표의 줄을 만든다. 목록 항목 하나는 [] 로 적는다.

    Shape 와 Pose 는 여러 곳에서 같은 구성으로 쓰이므로 하위 항목을 공통 묶음 표에 한 번만 적는다.
    """
    rows = []
    for item in items:
        path = f"{parent_path}/{item.id_short}" if parent_path else item.id_short
        rows.append(f"| `{path}` | {KIND_NAMES[item.kind]} | {CARDINALITY_NAMES[item.cardinality]} | "
                    f"{item.unit or ''} | {item.definition_ko} |")
        if item.id_short in SHARED_GROUPS and not expand_shared:
            continue
        child_path = f"{path}/{item.element_name}[]" if item.kind == "SML" else path
        rows += table_rows(item.children, child_path, expand_shared)
    return rows


def structure_table(structures):
    lines = ["# Template 구조표", "",
             "Template AASX 와 같은 정의(aas_structure.py)에서 만든 표다. 기준 단위는 중립 파이썬 모델이 환산해 쓰는 단위이며, "
             "Instance 의 값은 근거 문서의 단위 그대로 적고 Unit 한정자로 그 단위를 밝힌다.", ""]
    for name, items in structures.items():
        version, revision = TEMPLATE_VERSIONS[name]
        lines += [f"## {name} ({version}/{revision})", "", "| 경로 | 종류 | 필수 여부 | 기준 단위 | 뜻 |", "|---|---|---|---|---|"]
        lines += table_rows(items, "") + [""]
    lines += ["## 공통 묶음 (Shape, Pose)", "", "| 경로 | 종류 | 필수 여부 | 기준 단위 | 뜻 |", "|---|---|---|---|---|"]
    lines += table_rows([shape(), pose()], "", expand_shared=True) + [""]
    lines += ["## 값에 붙는 한정자", "", "| 이름 | 뜻 |", "|---|---|"]
    lines += [f"| `{term}` | {definition_ko} |" for term, (definition_ko, _) in QUALIFIER_TERMS.items()]
    return "\n".join(lines) + "\n"


def single_unit_template(objects):
    """유닛 Template 한 벌을 Resource AAS 아래에 그 Submodel 하나만 둔 모양으로 바꾼다.

    유닛은 Resource 의 일부이므로 따로 꺼낸 파일에서도 AAS 는 Resource 다.
    """
    contents = [o for o in objects if not isinstance(o, model.AssetAdministrationShell)]
    submodel = next(o for o in contents if isinstance(o, model.Submodel))
    shell = model.AssetAdministrationShell(
        model.AssetInformation(model.AssetKind.TYPE, template_id("asset", "Resource")), template_id("aas", "Resource"),
        id_short="Resource", administration=model.AdministrativeInformation(*TEMPLATE_VERSIONS["Resource"]),
        submodel={submodel_reference(submodel.id)},
    )
    return [shell] + contents


def main(source_pool_path, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    structures = {name: unit_structure(name) for name in UNIT_SUBMODELS}
    unit_templates = []
    for name, description in UNIT_SUBMODELS.items():
        unit_template = build_template(name, description, structures[name])
        write_aasx(single_unit_template(unit_template), output / f"{name}.aasx", name)
        unit_templates += unit_template
    build_resource_template(source_pool_path, output / "Resource.aasx", unit_templates)
    for name in ("Layout", "Simulation"):
        structures[name], description = template_structure(name)
        write_aasx(build_template(name, description, structures[name]), output / f"{name}.aasx", name)
    (output / "Template_구조표.md").write_text(structure_table(structures), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
