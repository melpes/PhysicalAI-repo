"""변경 이력을 관리하는 규칙.

Instance 의 이력은 세 가지로 추적한다.
    버전       : version.revision.patch. 어느 시점의 상태인지를 가리킨다
    변경 번호  : <Instance 이름>-C<네 자리 일련번호>. 어떤 변경이었는지를 가리킨다. 버전 하나를 만든 변경이 번호 하나를 갖는다
    변경 기록  : 변경 번호, 버전, 날짜, 주체의 종류와 이름, 이유, 바뀐 항목의 경로, 이전 값, 이후 값

찾지 못했다고 보고된 항목도 지우지 않는다. 보고된 버전(reported_in)을 남기고,
뒤의 버전에서 채워지면 채워진 버전(resolved_in)을 덧붙인다.
"""
import re


def change_id(unit_id, serial):
    return f"{unit_id}-C{serial:04d}"


def next_change_id(state):
    """이 Instance 의 다음 변경 번호를 돌려준다. 이미 쓴 번호의 개수 다음 번호다."""
    used = {entry["change_id"] for entry in state["change_log"]}
    return change_id(state["unit_id"], len(used) + 1)


def with_change_ids(state):
    """변경 번호가 없는 예전 채움 기록 파일에 번호를 붙인다. 버전이 같은 기록은 같은 변경으로 본다."""
    serials = {}
    for entry in state["change_log"]:
        serials.setdefault(entry["version"], len(serials) + 1)
        entry.setdefault("change_id", change_id(state["unit_id"], serials[entry["version"]]))
    return state


def plain_path(path):
    """경로에서 목록의 번호 표기([i], [0] 등)를 뺀다. 번호가 달라도 같은 항목을 가리키는지 비교하려는 것이다."""
    return re.sub(r"\[\w*\]", "", str(path))


def track_not_found(state, reported, version):
    """찾지 못했다고 보고된 항목의 이력을 잇는다.

    새로 보고된 항목에는 보고된 버전을 적어 더한다 (같은 경로와 같은 비고는 한 번만).
    지금 버전에서 값이 채워진 경로의 항목에는 채워진 버전을 적는다.
    """
    known = {(entry.get("path"), entry.get("note")) for entry in state["not_found"]}
    for entry in reported:
        if (entry.get("path"), entry.get("note")) not in known:
            state["not_found"].append(dict(entry, reported_in=version, resolved_in=None))
    filled_paths = [record["path"] for record in state["records"] if record.get("review") != "Rejected"]
    for entry in state["not_found"]:
        entry.setdefault("reported_in", None)
        entry.setdefault("resolved_in", None)
        if entry["resolved_in"] is None and any(plain_path(path).startswith(plain_path(entry.get("path")))
                                                for path in filled_paths):
            entry["resolved_in"] = version
