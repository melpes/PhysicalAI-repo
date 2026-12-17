"""2 차 추출의 기록을 이전 채움 기록에 더해, revise_instance.py 에 줄 수정 파일을 만든다.

실행:  python merge_records.py <이전 채움 기록 파일> <2 차 LLM 출력 JSON> <만들 파일>

이미 채워진 경로를 다시 채운 기록은 더하지 않고 not_merged 에 남긴다.
2 차 추출은 비어 있던 항목만 채우며, 앞 단계의 값을 바꾸는 것은 모델러가 검토에서 한다.
"""
import json
import sys


def main(previous_path, llm_output_path, merged_path):
    with open(previous_path, encoding="utf-8") as source:
        state = json.load(source)
    with open(llm_output_path, encoding="utf-8") as source:
        llm_output = json.load(source)
    filled = {record["path"] for record in state["records"]}
    added = [record for record in llm_output["records"] if record.get("path") not in filled]
    merged = {
        "records": state["records"] + added,
        "not_merged": [record for record in llm_output["records"] if record.get("path") in filled],
        "not_found": llm_output.get("not_found", []),
        "conflicts": llm_output.get("conflicts", []),
    }
    with open(merged_path, "w", encoding="utf-8") as output:
        json.dump(merged, output, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
