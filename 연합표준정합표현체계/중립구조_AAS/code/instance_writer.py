"""채움 기록 파일에서 Instance AASX 와 채움 보고서를 만든다.

채움 기록 파일(.records.json)은 Instance 한 버전의 내용 전부다.
    unit_id, category, version, created_date, modified_date
    change_log : 변경 이력. 버전이 바뀔 때마다 쌓이며 지우지 않는다 (change_history.py)
    records    : 받은 채움 기록
    not_found  : 추출에서 찾지 못했다고 보고된 항목. 보고된 버전과, 뒤에 채워졌으면 채워진 버전이 함께 남는다
Instance AASX 는 이 파일에서 언제든 같은 내용으로 다시 만들 수 있다.
"""
import datetime
import json
from collections import Counter
from pathlib import Path

from aas_builder import build_instance, write_aasx
from aas_structure import template_structure
from change_history import with_change_ids
from instance_records import ORIGINS, RULES, reasoning_text, required_but_empty, source_text, values_from_records

# 프롬프트의 좌표 규칙과 같다. 추출된 위치와 방향은 이 규약으로 적혀 있다.
AXIS_CONVENTION = {"UpAxis": "+Z", "FrontAxis": "+X", "Handedness": "Right"}
LIST_ENTRY_END = "]"


def as_date(text):
    return datetime.date.fromisoformat(text)


def metadata_values(state):
    log = [{"ChangeId": entry["change_id"], "ChangedVersion": entry["version"], "ChangedDate": as_date(entry["date"]),
            "ChangedBy": entry["changed_by"],
            "ChangedByName": entry.get("changed_by_name"), "Reason": entry.get("reason"),
            "ElementPath": entry.get("path"), "PreviousValue": entry.get("previous"), "NewValue": entry.get("new")}
           for entry in state["change_log"]]
    return {
        "CreatedDate": as_date(state["created_date"]),
        "ModifiedDate": None if state.get("modified_date") is None else as_date(state["modified_date"]),
        "Version": state["version"],
        "ChangeReason": state["change_log"][-1].get("reason"),
        "ChangeLog": log,
        "AxisConvention": AXIS_CONVENTION,   # 축 방향 규약이 없는 Template(Simulation)에서는 쓰이지 않는다
    }


def list_entry_counts(records):
    """목록마다 항목이 몇 개인지 센다. 구조가 얼마나 늘었는지를 보여준다."""
    entries = set()
    for record in records:
        steps = record["path"].split("/")
        for position, step in enumerate(steps):
            if step.endswith(LIST_ENTRY_END):
                entries.add("/".join(steps[:position + 1]))
    return Counter(entry[:entry.rindex("[")] + "[i]" for entry in entries)


def report_text(state, rejected, empty, mapped_checks):
    records = [r for r in state["records"] if r.get("review") != "Rejected"]
    not_found = [entry for entry in state["not_found"] if entry.get("resolved_in") is None]
    resolved = [entry for entry in state["not_found"] if entry.get("resolved_in") is not None]
    origins = Counter(record["origin"] for record in records)
    lines = [f"# 채움 보고서: {state['unit_id']} ({state['category']}) 버전 {state['version']}", "",
             "## 요약", "", "| 구분 | 개수 |", "|---|---|"]
    lines += [f"| {origin} | {origins.get(origin, 0)} |" for origin in ORIGINS]
    lines += [f"| 자료 간 불일치로 보고된 것 | {len(state.get('conflicts', []))} |"]
    lines += [f"| 찾지 못했다고 보고되어 지금도 비어 있는 항목 | {len(not_found)} |",
              f"| 찾지 못했다고 보고되었다가 뒤의 버전에서 채워진 항목 | {len(resolved)} |",
              f"| 필수인데 비어 있는 항목 | {len(empty)} |",
              f"| 거부된 기록 (구조에 없는 경로, 모양이 맞지 않는 값 등) | {len(rejected)} |", ""]
    rules = Counter(record["rule"] for record in records)
    lines += ["## 규칙별 개수", "", "| 규칙 | 뜻 | 개수 |", "|---|---|---|"]
    lines += [f"| {rule} | {meaning.split('.')[0]} | {rules.get(rule, 0)} |" for rule, meaning in RULES.items()] + [""]
    lines += ["## 대상에 대한 이해", "", "| 관점 | 파악한 내용 | 근거 |", "|---|---|---|"]
    lines += [f"| {entry.get('aspect')} | {entry.get('statement') or '(근거 자료에 없음)'} | "
              f"{source_text(entry.get('source')) or ''} |" for entry in state.get("understanding", [])] + [""]
    lines += ["## 늘어난 목록 항목", "", "| 목록 | 항목 수 |", "|---|---|"]
    lines += [f"| `{path}` | {count} |" for path, count in sorted(list_entry_counts(records).items())] + [""]
    for origin in ORIGINS:
        lines += [f"## {origin}", "", "| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |", "|---|---|---|---|---|---|---|"]
        for record in records:
            if record["origin"] == origin:
                lines.append(f"| `{record['path']}` | {json.dumps(record['value'], ensure_ascii=False)} | "
                             f"{record.get('unit') or ''} | {record['rule']} | "
                             f"{source_text(record.get('source')) or ''} | {reasoning_text(record) or ''} | "
                             f"{mapped_checks.get(record['path'], '')} |")
        lines.append("")
    lines += ["## 찾지 못했다고 보고된 항목", "", "| 경로 | 보고된 버전 | 채워진 버전 | 비고 |", "|---|---|---|---|"]
    lines += [f"| `{entry.get('path')}` | {entry.get('reported_in') or ''} | {entry.get('resolved_in') or '(비어 있음)'} | "
              f"{entry.get('note') or ''} |" for entry in resolved + not_found] + [""]
    lines += ["## 자료 간 불일치", "", "| 경로 | 내용 |", "|---|---|"]
    lines += [f"| `{entry.get('path')}` | {entry.get('note') or ''} |" for entry in state.get("conflicts", [])] + [""]
    lines += ["## 근거 자료에서 읽은 부분", "", "| 부분 | 읽음 | 이유 |", "|---|---|---|"]
    lines += [f"| {entry.get('part')} | {'예' if entry.get('read') else '아니오'} | {entry.get('reason') or ''} |"
              for entry in state.get("reading", [])] + [""]
    lines += ["## 필수인데 비어 있는 항목", ""] + [f"- `{path}`" for path in empty] + [""]
    lines += ["## 거부된 기록", "", "| 경로 | 이유 |", "|---|---|"]
    lines += [f"| `{entry['record'].get('path')}` | {entry['reason']} |" for entry in rejected] + [""]
    lines += ["## 변경 이력", "", "| 변경 번호 | 버전 | 날짜 | 주체 | 이름 | 이유 | 경로 | 이전 값 | 이후 값 |",
              "|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {e['change_id']} | {e['version']} | {e['date']} | {e['changed_by']} | {e.get('changed_by_name') or ''} | "
              f"{e.get('reason') or ''} | {e.get('path') or ''} | {e.get('previous') or ''} | {e.get('new') or ''} |"
              for e in state["change_log"]]
    return "\n".join(lines) + "\n"


def write_instance(state, rejected, mapped_checks, output_dir):
    """채움 기록 파일의 내용으로 Instance AASX, 채움 기록 파일, 채움 보고서를 쓴다.

    state 의 category 에는 Template 이름(Machine, Robot, Transport, Worker, Layout, Simulation)이 들어 있다.
    """
    with_change_ids(state)
    category = state["category"]
    items, description = template_structure(category)
    values, _accepted, _rejected = values_from_records(items, state["records"], extraction_only=False)
    empty = required_but_empty(items, values)
    values["Metadata"] = metadata_values(state)
    version = tuple(int(part) for part in state["version"].split("."))
    objects = build_instance(state["unit_id"], category, description, items, values, version)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stem = f"{state['unit_id']}_v{state['version']}"
    write_aasx(objects, output / f"{stem}.aasx", state["unit_id"])
    (output / f"{stem}.records.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / f"{stem}_report.md").write_text(report_text(state, rejected, empty, mapped_checks), encoding="utf-8")
