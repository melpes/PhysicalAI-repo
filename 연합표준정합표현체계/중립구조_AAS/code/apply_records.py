"""LLM 이 낸 채움 기록으로 Instance 의 첫 버전(1.0.0)을 만든다.

실행:  python apply_records.py <Template 이름> <Instance 이름> <LLM 출력 JSON> <LLM 모델 이름> <출력 폴더> [<근거 PDF>]
  예:  python apply_records.py Resource Robot_01 llm_output.json "모델 이름" instances spec.pdf
       python apply_records.py Layout Layout_02 llm_output.json "모델 이름" instances
  Template 이름이 Resource 이면 LLM 이 적은 Identification/ResourceCategory 로 카테고리(Machine, Robot, Transport, Worker)를 정해
  그 카테고리의 Template 으로 Instance 를 만든다. 그 카테고리에 없는 항목의 기록은 거부된다.

하는 일
    1. 기록마다 경로가 Template 에 있는지, 값의 모양과 출처 표기가 맞는지 검사한다. 맞지 않는 기록은 거부한다.
    2. 근거 PDF 를 주면, Mapped 로 적힌 숫자가 적힌 쪽의 본문에 실제로 있는지 대조한다.
       그림 속의 숫자는 본문 글자로 읽히지 않으므로 "본문에 없음"으로 나온다. 이 값은 사람이 그림을 보고 확인한다.
    3. Instance AASX, 채움 기록 파일(.records.json), 채움 보고서(_report.md)를 쓴다.
"""
import datetime
import json
import re
import sys

from aas_structure import UNIT_SUBMODELS, template_structure
from change_history import change_id, track_not_found
from instance_records import numbers_of, values_from_records
from instance_writer import write_instance

NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")
CATEGORY_PATH = "Identification/ResourceCategory"


def numbers_on_pages(pdf_path):
    """PDF 의 쪽마다 본문에 적힌 숫자를 모은다. 천 단위 쉼표(1,922)는 없애고 읽는다."""
    from pypdf import PdfReader
    pages = {}
    for number, page in enumerate(PdfReader(pdf_path).pages, start=1):
        text = re.sub(r"(?<=\d),(?=\d{3})", "", page.extract_text())
        pages[number] = {float(found) for found in NUMBER_PATTERN.findall(text)}
    return pages


def check_mapped(records, pdf_path):
    """Mapped 기록의 숫자가 적힌 쪽의 본문에 있는지 본다. 부호는 본문에서 따로 적히는 일이 많아 크기만 비교한다."""
    pages = numbers_on_pages(pdf_path)
    checks = {}
    for record in records:
        numbers = numbers_of(record["value"])
        page = (record.get("source") or {}).get("page")
        if record["origin"] != "Mapped" or not numbers:
            continue
        if page not in pages:
            checks[record["path"]] = "쪽 번호 없음"
        elif all(abs(number) in pages[page] for number in numbers):
            checks[record["path"]] = "본문에 있음"
        else:
            checks[record["path"]] = "본문에 없음"
    return checks


def category_of(records):
    """채움 기록에서 LLM 이 정한 카테고리를 읽는다. 네 카테고리 가운데 하나가 아니면 ValueError 를 낸다."""
    stated = [record.get("value") for record in records if record.get("path") == CATEGORY_PATH]
    if not stated or stated[0] not in UNIT_SUBMODELS:
        raise ValueError(f"{CATEGORY_PATH} must be one of {', '.join(UNIT_SUBMODELS)}, got {stated}")
    return stated[0]


def main(category, unit_id, llm_output_path, model_name, output_dir, pdf_path=None):
    with open(llm_output_path, encoding="utf-8") as source:
        llm_output = json.load(source)
    if category == "Resource":
        category = category_of(llm_output["records"])
    _values, accepted, rejected = values_from_records(template_structure(category)[0], llm_output["records"])
    today = datetime.date.today().isoformat()
    state = {
        "unit_id": unit_id,
        "category": category,
        "version": "1.0.0",
        "created_date": today,
        "modified_date": None,
        "change_log": [{"change_id": change_id(unit_id, 1), "version": "1.0.0", "date": today,
                        "changed_by": "Extraction", "changed_by_name": model_name,
                        "reason": f"Generated from the {category} template by extraction"}],
        "records": accepted,
        "not_found": [],
        "conflicts": llm_output.get("conflicts", []),
        "reading": llm_output.get("reading", []),
        "understanding": llm_output.get("understanding", []),
    }
    track_not_found(state, llm_output.get("not_found", []), state["version"])
    mapped_checks = {} if pdf_path is None else check_mapped(accepted, pdf_path)
    write_instance(state, rejected, mapped_checks, output_dir)


if __name__ == "__main__":
    main(*sys.argv[1:7])
