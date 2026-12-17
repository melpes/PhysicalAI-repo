"""추출 프롬프트를 만든다.

실행:  python make_prompt.py <Template 이름> <대상 이름> <만들 파일 경로> [<이전 채움 기록 파일>]
  Template 이름은 Resource, Layout, Simulation 중 하나다.
      Resource 는 Machine, Robot, Transport, Worker 를 한 프롬프트로 다룬다. 어느 카테고리인지는 LLM 이 근거 자료를 보고 정한다.
      카테고리에 따라 있는 항목은 구조에 [해당: ...] 으로 표시된다.
  대상 이름을 "" 로 주면 대상을 프롬프트에 적지 않는다. 실행할 때 대상을 따로 알려 준다.
  1 차 (기술 사양서 등)   : python make_prompt.py Resource "" prompt_Resource.md
  2 차 (도면, 3D 형상 등) : python make_prompt.py Resource "" prompt_2.md Robot_01_v1.0.0.records.json
  공간                    : python make_prompt.py Layout "" prompt_Layout.md
프롬프트와 같은 폴더에 출력 형식의 JSON 스키마(records_schema.json)도 함께 쓴다.

프롬프트의 구성
    1. 하는 일, 순서, 지킬 것 : 대상과 무관하다 (TASK). 읽기, 이해, 채우기, 점검의 순서로 하게 한다
    2. 값을 채우는 규칙   : 이름 붙은 규칙 목록 (instance_records.RULES)
    3. 채울 구조          : Template 의 정의(aas_structure.py)에서 자동으로 만든다. 예시 값은 넣지 않는다
    4. 출력 형식          : 칸의 이름과 뜻. 같은 내용의 JSON 스키마를 따로 쓰므로, 스키마를 받는 LLM 에는 그것을 준다
    5. 대상               : Template 이름과 대상 이름. 2 차에서는 이미 채워진 항목이 더해진다
대상이 로봇이든 운송수단이든 공간이든 1, 2, 4 는 글자 하나 바뀌지 않는다. 특정 대상에 맞춘 안내는 넣지 않는다.
필수 여부는 LLM 에 알려 주지 않는다. 없는 값을 채우게 하는 압력이 되기 때문이며, 비어 있는 필수 항목은 코드가 보고한다.
"""
import json
import sys
from pathlib import Path

from aas_structure import UNIT_SUBMODELS, template_structure, unit_structure
from instance_records import (NOT_EXTRACTED, ORIGINS, RULES, SOURCE_ELEMENTS, VALUE_KINDS, is_container, pose, shape,
                              value_kind)

SHARED_GROUPS = {"Shape": shape, "Pose": pose}
QUANTITIES = {"m": "길이", "kg": "질량", "V": "전압", "A": "전류", "Hz": "주파수", "kW": "전력", "kWh": "에너지", "h": "시간"}
TASK = """# 하는 일

첨부된 근거 자료를 읽고 대상이 무엇이며 어떻게 작동하는지 이해한 다음, 아래 "채울 구조"의 항목을 채우는 채움 기록을 만든다.

- 근거 자료의 낱말이 항목의 이름과 달라도 같은 것을 뜻하면 그 항목의 값이다. 낱말이 아니라 뜻으로 맞춘다.
- 근거 자료에 그대로 적혀 있지 않아도, 적힌 내용에서 "값을 채우는 규칙"에 따라 이끌어낼 수 있으면 채운다.
- 채운 값마다 어디서 어떻게 왔는지를 남긴다. 사람이 그 기록을 따라가 검토한다.

# 순서

1. 읽기. 근거 자료를 한 번에 다 읽을 수 없으면 먼저 어떤 부분으로 이루어져 있는지 살피고, 대상에 대한 내용이 있을 부분을 골라 빠짐없이 읽는다.
   문서나 화면을 만들기 위한 일반 도구인 부분은 읽지 않아도 된다. 읽은 부분과 읽지 않은 부분을 이유와 함께 reading 에 적는다.
2. 이해. 대상에 대해 다음 여섯 가지를 근거 자료에서 파악해 understanding 에 적는다. 근거 자료에 없으면 없다고 적는다.
   종류(무엇인가), 기능(무슨 일을 하는가), 움직임(무엇이 어떻게 움직이는가), 객체(무엇을 다루는가), 환경(어디에 어떻게 놓이는가), 공정(어떤 작업에 쓰이는가)
3. 채우기. 2 에서 이해한 것을 바탕으로 "채울 구조"의 항목을 하나씩 살펴, 찾은 값과 규칙에 따라 이끌어낸 값을 빠짐없이 records 에 적는다.
4. 점검. 채우지 못한 항목은 not_found 에, 서로 맞지 않는 값은 conflicts 에 적는다.

# 지킬 것

구조
1. "채울 구조"에 있는 경로에만 값을 적는다. 경로의 이름을 바꾸거나 새로 만들지 않는다. 구조에 자리가 없는 정보는 records 에 적지 않는다.
2. 경로의 [i] 는 목록이다. 항목이 여럿이면 [0], [1], [2] 로 번호를 0 부터 빠짐없이 늘려 같은 구성을 반복한다. 구조를 늘리는 방법은 이것뿐이다.

값
3. 대상의 값만 적는다. 근거 자료가 여러 대상이나 조건을 함께 다루면 대상에 해당하는 것을 골라 읽는다.
4. 숫자와 단위는 근거 자료에 적힌 그대로 적는다. 단위를 바꾸어 계산하지 않는다.
5. 같은 물리량이 조건에 따라 여러 값이면 조건마다 목록 항목을 나누고, 근거 자료가 기본으로 삼는 조건을 먼저 적는다.
6. 위치와 방향은 위쪽이 +Z 인 오른손 좌표계로 적는다. 앞쪽이 있는 대상은 앞쪽을 +X 로 둔다. 근거 자료의 좌표계가 이와 다르면 바꾸어 적는다.
7. 같은 묶음의 다른 항목을 찾지 못했다는 이유로 찾은 값을 빼지 않는다.

추론
8. 추론은 "값을 채우는 규칙"의 표가 허용하는 범위 안에서 한다. 그 범위 안에서 이끌어낼 수 있는 값은 채우고, 범위를 벗어나야 채울 수 있는 항목은 not_found 에 적는다.
9. 추론한 값에는 전제가 된 근거 자료의 내용과, 거기서 값에 이른 과정을 reasoning 에 적는다. 과정을 적을 수 없는 값은 채우지 않는다.
10. 여러 후보 가운데 하나를 골랐으면 버린 후보와 이유를 alternatives 에 적는다.
11. 다른 값으로 맞춰 볼 수 있는 값은 맞춰 보고 그 내용과 결과를 check 에 적는다.
12. 근거 자료 안에서 같은 값이 서로 다르게 적혀 있거나 맞춰 본 결과가 맞지 않으면, 하나를 고르지 않고 conflicts 에 양쪽을 모두 적는다.
13. 어느 규칙인지 애매하면 표에서 더 아래에 있는 규칙으로 적는다.

기록
14. source 에는 문서 이름, 쪽 번호, 요소의 종류(table, text, figure, code), 그 요소를 찾을 수 있는 표시를 적는다.
    table 은 표의 제목과 행·열의 머리글, text 는 그 문장, figure 는 그림의 제목이나 번호와 그림 안의 표기,
    code 는 값이 적힌 프로그램이나 설정의 줄을 적는다. 쪽이 없는 자료는 쪽 번호를 null 로 둔다.
15. reasoning, alternatives, check, note, statement 는 한국어로 적는다. 값은 근거 자료의 표기 그대로 둔다.
"""
ASPECTS = ("종류", "기능", "움직임", "객체", "환경", "공정")


def quantity_of(item):
    """항목의 기준 단위로 물리량의 이름을 찾는다. 성분으로 나뉜 묶음은 성분의 단위를 본다."""
    units = [item.unit] + [child.unit for child in item.children]
    return next((QUANTITIES[unit] for unit in units if unit in QUANTITIES), "")


def structure_entries(items, parent_path="", depth=0):
    """추출 대상 항목을 (경로, 한 줄) 의 목록으로 적는다. 경로는 위에서부터 이름을 / 로 이은 것이다.

    Shape 와 Pose 는 이름만 적고 구성은 따로 한 번 적는다.
    """
    entries = []
    for item in items:
        if item.id_short in NOT_EXTRACTED or item.reserved or item.kind in ("REF", "REFS", "FILE", "OPER"):
            continue
        indent = "  " * depth
        name = item.id_short + ("[i]" if item.kind == "SML" else "")
        path = f"{parent_path}/{name}" if parent_path else name
        if item.id_short in SHARED_GROUPS and depth > 0:
            entries.append((path, f"{indent}- {name} (공통 묶음 {item.id_short})"))
        elif value_kind(item) is not None:
            kind = ", ".join(part for part in (value_kind(item), quantity_of(item)) if part)
            entries.append((path, f"{indent}- {name} ({kind}): {item.definition_ko}"))
        elif is_container(item):
            entries.append((path, f"{indent}- {name}: {item.definition_ko}"))
            entries += structure_entries(item.children, path, depth + 1)
    return entries


def structure_lines(items, depth=0):
    return [line for _path, line in structure_entries(items, "", depth)]


def resource_structure_lines():
    """네 카테고리의 유닛 구조를 하나로 합쳐 적는다.

    네 카테고리는 Level 1 이 같고 일부 항목만 다르다. 모든 카테고리에 있는 항목은 그대로 적고,
    일부 카테고리에만 있는 항목은 줄 끝에 [해당: 카테고리] 를 붙인다. 그 아래 항목에는 되풀이하지 않는다.
    새 항목은 같은 묶음의 마지막 항목 뒤에 끼워 넣어 구조의 순서를 지킨다.
    """
    merged = []          # [경로, 한 줄, 그 항목이 있는 카테고리 목록]
    for category in UNIT_SUBMODELS:
        for path, line in structure_entries(unit_structure(category)):
            known = next((entry for entry in merged if entry[0] == path), None)
            if known is not None:
                known[2].append(category)
                continue
            parent = path.rsplit("/", 1)[0] if "/" in path else None
            position = len(merged)
            if parent is not None:
                inside = [index for index, entry in enumerate(merged) if entry[0] == parent or entry[0].startswith(parent + "/")]
                position = inside[-1] + 1
            merged.insert(position, [path, line, [category]])
    found_in = {path: categories for path, _line, categories in merged}
    lines = []
    for path, line, categories in merged:
        # 위 묶음과 해당 카테고리가 같으면 표시를 되풀이하지 않는다. 위 묶음이 없으면 전체 카테고리와 비교한다.
        above = found_in[path.rsplit("/", 1)[0]] if "/" in path else list(UNIT_SUBMODELS)
        lines.append(line if categories == above else f"{line} [해당: {', '.join(categories)}]")
    return lines


def output_schema():
    text_or_null = {"type": ["string", "null"]}
    note = {"type": "object", "required": ["path", "note"],
            "properties": {"path": {"type": "string"}, "note": {"type": "string"}}}
    record = {
        "type": "object",
        "required": ["path", "value", "unit", "rule", "origin", "source", "reasoning", "alternatives", "check"],
        "properties": {
            "path": {"type": "string", "description": "채울 구조의 경로. [i] 는 실제 번호로 바꾼다"},
            "value": {"description": "항목의 종류에 맞는 값"},
            "unit": dict(text_or_null, description="근거 자료의 단위. 단위가 없는 값이면 null"),
            "rule": {"enum": list(RULES)},
            "origin": {"enum": list(ORIGINS), "description": "rule 의 첫 글자가 M 이면 Mapped, I 이면 Inferred, A 이면 Assumed"},
            "source": {"type": ["object", "null"], "description": "Mapped 와 Inferred 에서 필수",
                       "properties": {"document": {"type": "string"}, "page": {"type": ["integer", "null"]},
                                      "element": {"enum": list(SOURCE_ELEMENTS)}, "locator": {"type": "string"}}},
            "reasoning": dict(text_or_null, description="Inferred 와 Assumed 에서 필수. 어떤 값으로 무엇을 했는지"),
            "alternatives": dict(text_or_null, description="규칙 I4 에서 필수. 버린 후보와 이유"),
            "check": dict(text_or_null, description="맞춰 본 내용과 결과"),
        },
    }
    part = {"type": "object", "required": ["part", "read", "reason"],
            "properties": {"part": {"type": "string"}, "read": {"type": "boolean"}, "reason": {"type": "string"}}}
    aspect = {"type": "object", "required": ["aspect", "statement", "source"],
              "properties": {"aspect": {"enum": list(ASPECTS)}, "statement": text_or_null,
                             "source": record["properties"]["source"]}}
    return {"type": "object", "required": ["reading", "understanding", "records", "not_found", "conflicts"],
            "properties": {"reading": {"type": "array", "items": part},
                           "understanding": {"type": "array", "items": aspect},
                           "records": {"type": "array", "items": record},
                           "not_found": {"type": "array", "items": note},
                           "conflicts": {"type": "array", "items": note}}}


def filled_lines(records_path):
    """2 차 추출에서 이미 채워진 항목을 적는다. 이 항목들은 다시 채우지 않는다."""
    with open(records_path, encoding="utf-8") as source:
        state = json.load(source)
    lines = ["", "# 이미 채워진 항목", "",
             "아래 항목은 앞 단계에서 채워졌다. 다시 적지 않는다. 목록의 번호와 이름은 아래의 것을 그대로 이어 쓴다.",
             "이번 근거 자료의 값이 아래 값과 다르면 고쳐 적지 않고 conflicts 에 적는다.", ""]
    for record in state["records"]:
        if record.get("review") != "Rejected":
            unit = f" {record['unit']}" if record.get("unit") else ""
            lines.append(f"- `{record['path']}` = {json.dumps(record['value'], ensure_ascii=False)}{unit}")
    return lines


OUTPUT_FIELDS = """# 출력 형식

설명 없이 JSON 하나만 낸다. 최상위에 reading, understanding, records, not_found, conflicts 다섯 목록을 둔다.

reading 의 항목 하나
- part : 근거 자료의 부분 (파일 이름과 그 안의 위치)
- read : 읽었으면 true, 읽지 않았으면 false
- reason : 읽거나 읽지 않은 이유

understanding 의 항목 하나 (여섯 가지 각각 하나씩)
- aspect : 종류, 기능, 움직임, 객체, 환경, 공정 가운데 하나
- statement : 파악한 내용. 근거 자료에 없으면 null
- source : {document, page, element, locator}. statement 가 null 이면 null

records 의 기록 하나
- path : 채울 구조의 경로. 이름을 / 로 잇고 [i] 는 실제 번호로 바꾼다
- value : 항목의 종류에 맞는 값
- unit : 근거 자료의 단위. 단위가 없는 값이면 null
- rule : 값을 채우는 규칙의 이름
- origin : rule 의 첫 글자가 M 이면 Mapped, I 이면 Inferred, A 이면 Assumed
- source : {document, page, element, locator}. Mapped 와 Inferred 에서 필수, 없으면 null
- reasoning : 어떤 값으로 무엇을 했는지. Inferred 와 Assumed 에서 필수, 없으면 null
- alternatives : 버린 후보와 이유. 규칙 I4 에서 필수, 없으면 null
- check : 맞춰 본 내용과 결과. 없으면 null

not_found 와 conflicts 의 항목 하나
- path : 항목의 경로
- note : not_found 는 어떤 자료가 있으면 채울 수 있는지, conflicts 는 서로 다른 값과 각각의 위치
"""


def make_prompt(template_name, target_name, records_path=None):
    lines = [TASK, "# 값을 채우는 규칙", "", "값은 아래 규칙 가운데 하나로만 채운다. 규칙마다 허용되는 범위가 적혀 있다.", "",
             "| 규칙 | 출처 구분 | 하는 일과 허용 범위 |", "|---|---|---|"]
    lines += [f"| {rule} | {ORIGINS['MIA'.index(rule[0])]} | {meaning} |" for rule, meaning in RULES.items()]
    lines += ["", "# 채울 구조", "", "항목마다 이름 (값의 종류, 물리량): 뜻 순서로 적었다. 값의 종류가 없는 줄은 하위 항목을 담는 묶음이나 목록이다.", ""]
    if template_name == "Resource":
        lines += ["[해당: ...] 이 붙은 항목과 그 아래 항목은 그 카테고리의 대상에만 있다. 카테고리는 Identification/ResourceCategory 의 뜻풀이로 정한다.", ""]
        lines += resource_structure_lines()
    else:
        lines += structure_lines(template_structure(template_name)[0])
    for name, group in SHARED_GROUPS.items():
        lines += ["", f"공통 묶음 {name}"] + structure_lines(group().children, 1)
    lines += ["", "값의 종류에 따라 value 를 적는 모양"] + [f"- {kind} : {text}" for kind, text in VALUE_KINDS.items()]
    target = target_name or "이 지시와 함께 따로 알려 준다. 근거 자료가 여러 대상이나 조건을 다루면 알려 준 대상만 채운다"
    lines += ["", OUTPUT_FIELDS, "# 대상", "", f"- 채울 구조: {template_name}", f"- 대상: {target}",
              "- 근거 자료: 이 지시와 함께 첨부된 파일"]
    if records_path is not None:
        lines += filled_lines(records_path)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    prompt_path = Path(sys.argv[3])
    prompt_path.write_text(make_prompt(*sys.argv[1:3], *sys.argv[4:5]), encoding="utf-8")
    (prompt_path.parent / "records_schema.json").write_text(json.dumps(output_schema(), ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
