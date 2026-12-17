"""채움 기록을 다루는 공통 코드. 유닛, Layout, Simulation 어느 Template 에나 같이 쓴다.

채움 기록은 값 하나를 한 줄로 적은 것이다. LLM 은 AAS 를 직접 만들지 않고 채움 기록만 낸다.
이 코드가 기록을 Template 의 구조와 대조한 뒤 Instance 에 넣을 값으로 바꾼다.

기록 하나의 모양
    path      : 항목의 경로. 묶음은 이름, 목록의 항목은 이름과 번호로 적는다 (예: DriveUnits[0]/OperatingRanges[1]/BasicRange)
    value     : 값. 모양은 항목의 종류에 따라 다르다 (아래 VALUE_KINDS)
    unit      : 값의 단위. 근거 문서의 단위 그대로
    rule      : 값을 채울 때 쓴 규칙의 이름 (RULES). 이름의 첫 글자가 출처 구분을 정한다
    origin    : Mapped, Inferred, Assumed 중 하나. rule 의 첫 글자(M, I, A)와 맞아야 한다
    source    : 근거. document (문서 이름), page (쪽 번호), element (table, text, figure, code 중 하나),
                locator (그 요소를 찾을 수 있는 표 제목, 행과 열의 머리글, 문장, 그림 이름, 코드의 줄)
    reasoning : 계산하거나 판단하거나 가정한 과정. Inferred 와 Assumed 에서 필수
    alternatives : 버린 후보와 버린 이유. 규칙 I4 에서 필수
    check     : 다른 값과 맞춰 본 검산의 내용과 결과. 할 수 있을 때만 적는다
    review    : 모델러의 검토 상태. Proposed, Accepted, Modified, Rejected. 없으면 Proposed

구조를 지키는 방법
    삭제 금지 : Instance 는 Template 의 항목 정의에서 만들어지므로 항목이 사라질 수 없다
    변경 금지 : Template 에 없는 경로의 기록은 받지 않고 거부 목록에 남긴다
    확장 허용 : 목록의 항목을 늘리는 것만 받는다 (번호는 0 부터 빠짐없이 이어져야 한다)
"""
import re

from aas_builder import Provenance, Sourced
from aas_structure import COMPONENT_NAMES, pose, shape

VECTOR_NAMES = [COMPONENT_NAMES[c] for c in "xyz"]
COLOR_NAMES = [COMPONENT_NAMES[c] for c in "rgba"]
ORIENTATION_NAMES = {"Quaternion": [COMPONENT_NAMES[c] for c in "wxyz"], "RollPitchYaw": VECTOR_NAMES}
ORIGINS = ("Mapped", "Inferred", "Assumed")
# 값을 채울 때 쓰는 규칙. 이름의 첫 글자가 출처 구분이다 (M 은 Mapped, I 는 Inferred, A 는 Assumed).
RULES = {
    "M1": "표 대응. 표의 행과 열의 머리글이 항목의 뜻과 일치하는 칸의 값을 옮긴다. 값을 바꾸거나 반올림하지 않는다",
    "M2": "문장 대응. 이름과 값이 짝지어 적힌 문장이나 목록에서 이름이 항목의 뜻과 일치하는 값을 옮긴다. 값을 바꾸지 않는다",
    "M3": "조건 선택. 여러 대상이나 조건의 값이 나란히 있을 때 대상에 해당하는 행이나 열의 값을 옮긴다. 고른 행과 열을 적는다",
    "I1": "산술. 근거 자료에 적힌 값만으로 합, 차, 곱, 나눗셈을 한다. 쓴 값과 식을 적는다. 근거 자료에 없는 값을 식에 넣지 않는다",
    "I2": "좌표 변환. 근거 자료에 적힌 치수와 좌표를 원점과 축 방향 규약에 맞춘 위치나 방향으로 바꾼다. "
          "쓴 치수와 그것이 가리키는 구간을 적는다. 치수가 적혀 있지 않은 길이를 그림에서 어림하지 않는다",
    "I3": "해석. 근거 자료의 서술(대상의 종류, 기능, 구성, 용도)이 뜻하는 바에 따라 항목의 값을 정한다. "
          "항목의 뜻풀이가 값의 목록을 정해 두었으면 그 가운데서 고른다. 전제가 된 서술과 값에 이른 과정을 적는다. "
          "서술에 없는 성질을 덧붙이지 않는다",
    "I4": "후보 선택. 항목의 뜻에 맞을 수 있는 값이 근거 자료에 여럿 적혀 있을 때 가장 맞는 하나를 고른다. "
          "버린 후보와 이유를 모두 적는다",
    "I5": "구조 분해. 대상의 기능과 구성에 대한 서술을 바탕으로 목록의 항목을 몇 개로 어떻게 나눌지 정한다. "
          "나눈 기준과 근거가 된 서술을 적는다. 근거 자료에 서술이 없는 기능이나 부분을 만들지 않는다",
    "A1": "이름 부여. 근거 자료에 없는 이름을 정한다. 이름(글자 값)에만 쓰고 숫자에는 쓰지 않는다",
    "A2": "기본값. 근거 자료에 없어, 이 지시나 항목의 뜻풀이가 정한 규약의 기본값을 쓴다. 어느 규약의 기본값인지 적는다",
    "A3": "일반 지식. 근거 자료 밖의 지식으로 채운다. 글자 값에만 쓴다. 숫자는 일반 지식으로 채우지 않고 not_found 에 적는다",
}
# 숫자 값에 쓸 수 없는 규칙. 근거 없는 숫자가 구조 안으로 들어오지 않게 한다.
TEXT_ONLY_RULES = ("A1", "A3")
ORIGIN_OF_RULE = {"M": "Mapped", "I": "Inferred", "A": "Assumed"}
SOURCE_ELEMENTS = ("table", "text", "figure", "code")
REVIEWS = ("Proposed", "Accepted", "Modified", "Rejected")
# 항목의 종류마다 기록의 value 를 적는 모양 (프롬프트에 그대로 들어간다)
VALUE_KINDS = {
    "text": "글자",
    "number": "숫자 하나",
    "integer": "정수 하나",
    "range": '{"min": 숫자 또는 null, "max": 숫자 또는 null}. 한쪽만 있으면 없는 쪽이 null',
    "vector": "[x, y, z] 숫자 셋",
    "color": "[red, green, blue, alpha] 0 에서 1 사이 숫자 넷",
    "orientation": '{"type": "Quaternion", "values": [w, x, y, z]} 또는 {"type": "RollPitchYaw", "values": [x, y, z]}. '
                   "RollPitchYaw 는 고정된 x, y, z 축 둘레로 x, y, z 순서로 돌린 각도(도)",
}
# 자료에서 추출할 대상이 아닌 항목. Metadata 는 코드가 적고, EffectiveRange 는 생성 시 기본 범위와 같으며
# 환경과의 상호작용으로만 바뀐다. Visual(메시)은 CAD 변환 단계에서 붙는다.
# OperatingRange 의 Unit 은 범위 기록의 unit 에서 코드가 옮겨 적는다. RuntimeStatus 는 실행 중에 기록된다.
NOT_EXTRACTED = ("Metadata", "EffectiveRange", "Visual", "Unit", "RuntimeStatus")
TOKEN_PATTERN = re.compile(r"^([A-Za-z]+)(?:\[(\d+)\])?$")


def value_kind(item):
    """항목이 값을 담는 자리이면 그 종류를 돌려준다. 하위 항목을 담는 묶음이나 목록이면 None 이다."""
    if item.kind == "PROP":
        return {str: "text", float: "number", int: "integer"}.get(item.value_type)
    if item.kind == "RANGE":
        return "range"
    if item.kind != "SMC":
        return None
    names = [child.id_short for child in item.children]
    if names == VECTOR_NAMES:
        return "vector"
    if names == COLOR_NAMES:
        return "color"
    if item.id_short == "Orientation":
        return "orientation"
    return None


def is_container(item):
    return item.kind in ("SMC", "SML") and value_kind(item) is None and not item.reserved


def resolve(items, path):
    """경로를 Template 의 구조에서 따라가 (항목, 토막 목록) 을 돌려준다. 구조에 없는 경로이면 ValueError 를 낸다.

    토막은 (이름, 번호) 이고 목록이 아닌 항목의 번호는 None 이다.
    """
    tokens = []
    item = None
    for text in path.split("/"):
        match = TOKEN_PATTERN.match(text)
        if match is None:
            raise ValueError(f"'{text}' is not a valid path step")
        name, index = match.group(1), match.group(2)
        item = next((candidate for candidate in items if candidate.id_short == name), None)
        if item is None:
            raise ValueError(f"'{name}' is not in the template")
        if (item.kind == "SML") != (index is not None):
            raise ValueError(f"'{name}' {'needs' if item.kind == 'SML' else 'must not have'} an entry number")
        tokens.append((name, None if index is None else int(index)))
        items = item.children
    if value_kind(item) is None:
        raise ValueError(f"'{path}' is not a place for a value")
    return item, tokens


def numbers_of(value):
    """기록의 value 에 들어 있는 숫자를 모두 꺼낸다."""
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [value]
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return [number for part in value for number in numbers_of(part)]
    return []


def check_value(kind, value):
    """value 의 모양이 항목의 종류와 맞는지 본다. 맞지 않으면 ValueError 를 낸다."""
    lengths = {"vector": 3, "color": 4}
    if kind == "text" and not isinstance(value, str):
        raise ValueError("value must be text")
    if kind in ("number", "integer") and (isinstance(value, bool) or not isinstance(value, (int, float))):
        raise ValueError("value must be a number")
    if kind == "range" and not (isinstance(value, dict) and set(value) == {"min", "max"}
                                and len(numbers_of(value)) >= 1):
        raise ValueError('value must be {"min": ..., "max": ...} with at least one number')
    if kind in lengths and not (isinstance(value, list) and len(numbers_of(value)) == len(value) == lengths[kind]):
        raise ValueError(f"value must be a list of {lengths[kind]} numbers")
    if kind == "orientation":
        names = ORIENTATION_NAMES.get(value.get("type")) if isinstance(value, dict) else None
        if names is None or len(numbers_of(value.get("values"))) != len(names):
            raise ValueError("value must give type (Quaternion or RollPitchYaw) and the matching number of values")


def check_record(items, record, allowed_origins=ORIGINS, extraction_only=True):
    """기록 하나를 검사한다. 문제가 없으면 (항목, 토막 목록) 을 돌려주고, 있으면 ValueError 를 낸다."""
    item, tokens = resolve(items, record["path"])
    if extraction_only and any(name in NOT_EXTRACTED for name, _ in tokens):
        raise ValueError("this element is not filled by extraction")
    check_value(value_kind(item), record["value"])
    if record.get("origin") not in allowed_origins:
        raise ValueError(f"origin must be one of {', '.join(allowed_origins)}")
    if record.get("rule") not in RULES:
        raise ValueError(f"rule must be one of {', '.join(RULES)}")
    if ORIGIN_OF_RULE[record["rule"][0]] != record["origin"]:
        raise ValueError(f"rule {record['rule']} does not belong to origin {record['origin']}")
    if record["origin"] in ("Mapped", "Inferred") and not (record.get("source") or {}).get("document"):
        raise ValueError(f"a {record['origin']} value needs a source document")
    if record["rule"] in TEXT_ONLY_RULES and value_kind(item) != "text":
        raise ValueError(f"rule {record['rule']} fills names and text only, not numbers")
    if record["rule"] == "I4" and not record.get("alternatives"):
        raise ValueError("rule I4 needs the alternatives that were not chosen")
    if record["origin"] in ("Inferred", "Assumed") and not record.get("reasoning"):
        raise ValueError(f"an {record['origin']} value needs reasoning")
    if record.get("review", "Proposed") not in REVIEWS:
        raise ValueError(f"review must be one of {', '.join(REVIEWS)}")
    return item, tokens


def source_text(source):
    """근거를 한 줄로 적는다."""
    if not source:
        return None
    parts = [source.get("document")]
    if source.get("page") is not None:
        parts.append(f"p.{source['page']}")
    parts += [source.get("element"), source.get("locator")]
    return ", ".join(part for part in parts if part)


def reasoning_text(record):
    """추론 과정, 버린 후보, 검산을 한 줄로 적는다."""
    parts = [record.get("reasoning")]
    if record.get("alternatives"):
        parts.append(f"Alternatives: {record['alternatives']}")
    if record.get("check"):
        parts.append(f"Check: {record['check']}")
    return " | ".join(part for part in parts if part) or None


def built_value(item, record):
    """기록의 값을 Instance 에 넣을 모양으로 바꾸고 근거 표기를 붙인다."""
    kind = value_kind(item)
    value = record["value"]
    unit = record.get("unit")
    if kind == "range":
        value, unit = tuple(None if bound is None else float(bound) for bound in (value["min"], value["max"])), None
    elif kind == "vector":
        value = dict(zip(VECTOR_NAMES, map(float, value)))
    elif kind == "color":
        value = dict(zip(COLOR_NAMES, map(float, value)))
    elif kind == "orientation":
        value = dict(zip(ORIENTATION_NAMES[value["type"]], map(float, value["values"])), OrientationType=value["type"])
    elif kind == "number":
        value = float(value)
    elif kind == "integer":
        value = int(value)
    return Sourced(value, Provenance(record["origin"], source_text(record.get("source")), unit,
                                     reasoning_text(record), record.get("review", "Proposed"), record["rule"]))


def place(values, tokens, value):
    """값을 토막 목록이 가리키는 자리에 넣는다. 지나가는 묶음과 목록 항목은 없으면 만든다."""
    holder = values
    for position, (name, index) in enumerate(tokens):
        last = position == len(tokens) - 1
        if index is None:
            if last:
                holder[name] = value
            else:
                holder = holder.setdefault(name, {})
        else:
            entries = holder.setdefault(name, [])
            while len(entries) <= index:
                entries.append({})
            holder = entries[index]


def entries_of(tokens):
    """토막 목록이 지나가는 목록 항목을 (목록의 경로, 번호) 로 돌려준다."""
    found, path = [], ""
    for name, index in tokens:
        path = f"{path}/{name}" if path else name
        if index is not None:
            found.append((path, index))
            path += f"[{index}]"
    return found


def first_gaps(checked):
    """목록마다 번호가 처음 비는 자리를 찾는다. 0, 1, 3 이 있으면 2 다."""
    numbers = {}
    for _record, _item, tokens in checked:
        for list_path, index in entries_of(tokens):
            numbers.setdefault(list_path, set()).add(index)
    return {list_path: next(n for n in range(len(used) + 1) if n not in used) for list_path, used in numbers.items()}


def values_from_records(items, records, extraction_only=True):
    """기록 목록을 Instance 에 넣을 값으로 바꾼다. (값, 받은 기록, 거부한 기록과 이유) 를 돌려준다.

    거부하는 경우
        경로가 Template 에 없거나, 값의 모양이나 출처 표기가 맞지 않는다
        같은 경로의 기록이 이미 있다
        목록의 번호가 건너뛰었다 (0, 1 다음에 3 이 오면 3 번 항목의 기록을 모두 거부한다)
    검토 상태가 Rejected 인 기록은 받은 기록에 남기되 Instance 에는 넣지 않는다.
    """
    checked, rejected, seen = [], [], set()
    for record in records:
        try:
            if record.get("path") in seen:
                raise ValueError("another record already fills this path")
            item, tokens = check_record(items, record, extraction_only=extraction_only)
        except (ValueError, KeyError) as problem:
            rejected.append({"record": record, "reason": str(problem)})
            continue
        seen.add(record["path"])
        checked.append((record, item, tokens))

    gaps = first_gaps(checked)
    values, accepted = {}, []
    for record, item, tokens in checked:
        if any(index > gaps[list_path] for list_path, index in entries_of(tokens)):
            rejected.append({"record": record, "reason": "entry numbers must run from 0 without gaps"})
            continue
        accepted.append(record)
        if record.get("review") == "Rejected":
            continue
        place(values, tokens, built_value(item, record))
        if item.id_short in ("BasicRange", "EffectiveRange") and record.get("unit"):
            place(values, tokens[:-1] + [("Unit", None)], record["unit"])
    return values, accepted, rejected


def required_but_empty(items, values, path=""):
    """채워진 묶음 안에서 필수인데 비어 있는 항목의 경로를 찾는다. 추출 대상이 아닌 항목은 보지 않는다."""
    empty = []
    for item in items:
        if item.id_short in NOT_EXTRACTED or item.kind in ("REF", "REFS", "FILE", "OPER") or item.reserved:
            continue
        item_path = f"{path}/{item.id_short}" if path else item.id_short
        value = values.get(item.id_short) if isinstance(values, dict) else None
        if value is None:
            if item.cardinality in ("One", "OneToMany"):
                empty.append(item_path)
        elif item.kind == "SML":
            for index, entry in enumerate(value):
                empty += required_but_empty(item.children, entry, f"{item_path}[{index}]")
        elif is_container(item):
            empty += required_but_empty(item.children, value, item_path)
    return empty
