"""수정된 채움 기록으로 Instance 의 다음 버전을 만들고 변경 이력을 남긴다.

실행:  python revise_instance.py <이전 채움 기록 파일> <수정한 기록 JSON> <주체 종류> <주체 이름> <이유> <출력 폴더>
  예:  python revise_instance.py instances/Robot_01_v1.0.0.records.json revised.json Modeller "홍길동" "Reviewed against the specification" instances

수정한 기록 JSON 은 이전 채움 기록 파일을 복사해 records 를 고친 것이다.
    값을 고친다         : value, unit 을 바꾼다
    반영하지 않는다     : review 를 Rejected 로 적는다 (기록은 남고 Instance 에서는 빠진다)
    그대로 반영한다     : review 를 Accepted 로 적는다
    항목을 더한다       : 기록을 더한다
주체 종류는 Extraction(추가 자료에서의 추출), Modeller(모델러의 검토), Interaction(환경과의 상호작용) 중 하나다.

변경 이력은 이 코드가 이전 기록과 수정한 기록을 비교해 적는다. 사람이 적지 않는다.
한 번의 실행이 변경 번호 하나(<Instance 이름>-C<일련번호>)를 갖고, 그때 바뀐 값들은 모두 그 번호로 묶인다.
버전은 목록 항목이 늘었으면 revision 을 올리고(구조 확장), 값만 바뀌었으면 patch 를 올린다.
"""
import datetime
import json
import sys

from aas_structure import template_structure
from change_history import next_change_id, track_not_found, with_change_ids
from instance_records import values_from_records
from instance_writer import list_entry_counts, write_instance

ACTORS = ("Extraction", "Modeller", "Interaction")


def shown(record):
    """기록의 값을 변경 이력에 적을 글자로 바꾼다. Instance 에 들어가지 않는 기록이면 None 이다."""
    if record is None or record.get("review") == "Rejected":
        return None
    text = json.dumps(record["value"], ensure_ascii=False)
    return text if not record.get("unit") else f"{text} {record['unit']}"


def next_version(version, structure_extended):
    major, revision, patch = [int(part) for part in version.split(".")]
    return f"{major}.{revision + 1}.0" if structure_extended else f"{major}.{revision}.{patch + 1}"


def main(previous_path, revised_path, changed_by, changed_by_name, reason, output_dir):
    if changed_by not in ACTORS:
        raise ValueError(f"the actor must be one of {', '.join(ACTORS)}")
    with open(previous_path, encoding="utf-8") as source:
        state = with_change_ids(json.load(source))
    with open(revised_path, encoding="utf-8") as source:
        revised_file = json.load(source)
    revised = revised_file["records"]
    _values, accepted, rejected = values_from_records(template_structure(state["category"])[0], revised,
                                                      extraction_only=False)

    before = {record["path"]: record for record in state["records"]}
    after = {record["path"]: record for record in accepted}
    changes = []
    for path in list(before) + [path for path in after if path not in before]:
        previous, new = shown(before.get(path)), shown(after.get(path))
        if previous == new:
            continue
        changes.append((path, previous, new))
        if changed_by == "Modeller" and previous is not None and new is not None:
            after[path]["review"] = "Modified"
    if not changes:
        raise ValueError("the revised records do not change the instance")

    extended = list_entry_counts(accepted) != list_entry_counts(state["records"])
    today = datetime.date.today().isoformat()
    state["version"] = next_version(state["version"], extended)
    state["modified_date"] = today
    state["records"] = accepted
    state["conflicts"] = state.get("conflicts", []) + revised_file.get("conflicts", [])
    track_not_found(state, revised_file.get("not_found", []), state["version"])
    number = next_change_id(state)
    state["change_log"] += [{"change_id": number, "version": state["version"], "date": today, "changed_by": changed_by,
                             "changed_by_name": changed_by_name, "reason": reason, "path": path,
                             "previous": previous, "new": new} for path, previous, new in changes]
    write_instance(state, rejected, {}, output_dir)


if __name__ == "__main__":
    main(*sys.argv[1:7])
