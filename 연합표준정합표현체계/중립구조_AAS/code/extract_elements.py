"""큰 자료를 요소로 나누고 요소 목록을 만든다. 지금은 HTML 을 다룬다.

실행:  python extract_elements.py <HTML 파일> <출력 폴더>

하는 일
    HTML 을 형식에 따라 기계적으로 나눈다. 내용을 보고 고르거나 버리지 않는다.
        title  : 문서 제목
        text   : 화면에 보이는 글 (태그를 뺀 본문)
        style  : 모양 정의
        script : 프로그램 덩어리. 하나씩 따로 나눈다
    요소마다 파일 하나로 쓰고(E01_title.txt, E02_text.txt, E03_script.js ...), 요소 목록(elements.md)을 쓴다.
    목록에는 요소의 이름, 종류, 글자 수, 앞부분과 끝부분이 들어간다.

쓰임
    추출 프롬프트(make_prompt.py)는 LLM 이 큰 자료를 스스로 부분으로 나눠 살피고 골라 읽도록 지시한다.
    이 코드는 LLM 이 큰 파일을 직접 열어 나눌 수 없는 환경에서만 쓰는 보조 수단이다.
    그때는 요소 파일들과 요소 목록(elements.md)을 추출 프롬프트와 함께 준다.
어느 요소에 값이 있는지는 LLM 이 판단한다. 이 코드는 나누기만 한다.
"""
import sys
from html.parser import HTMLParser
from pathlib import Path

HEAD_LENGTH = 400
TAIL_LENGTH = 150
EXTENSIONS = {"title": "txt", "text": "txt", "style": "css", "script": "js"}
SEPARATE_TAGS = ("title", "style", "script")


class ElementSplitter(HTMLParser):
    """HTML 을 읽으며 title, style, script 는 하나씩 따로, 나머지 보이는 글은 text 하나로 모은다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []          # (종류, 내용, 속성 설명)
        self.visible_text = []
        self.open_tag = None
        self.open_note = ""
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        if tag in SEPARATE_TAGS:
            self.open_tag = tag
            self.open_note = " ".join(f"{name}={value}" for name, value in attrs if value)
            self.buffer = []

    def handle_endtag(self, tag):
        if tag == self.open_tag:
            self.elements.append((tag, "".join(self.buffer), self.open_note))
            self.open_tag = None

    def handle_data(self, data):
        if self.open_tag is not None:
            self.buffer.append(data)
        elif data.strip():
            self.visible_text.append(data.strip())


def one_line(text):
    return " ".join(text.split()).replace("|", "/")


def split_html(html_path, output_dir):
    splitter = ElementSplitter()
    splitter.feed(Path(html_path).read_text(encoding="utf-8", errors="replace"))
    elements = splitter.elements + [("text", "\n".join(splitter.visible_text), "")]
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for number, (kind, content, note) in enumerate(elements, start=1):
        name = f"E{number:02d}_{kind}.{EXTENSIONS[kind]}"
        (output / name).write_text(content, encoding="utf-8")
        tail = "" if len(content) <= HEAD_LENGTH else one_line(content[-TAIL_LENGTH:])
        rows.append(f"| `{name}` | {kind} | {len(content)} | {note} | {one_line(content[:HEAD_LENGTH])} | {tail} |")
    lines = [f"# 요소 목록: {Path(html_path).name}", "",
             "형식에 따라 기계적으로 나눈 것이다. 내용을 보고 고르거나 버리지 않았다.", "",
             "| 요소 | 종류 | 글자 수 | 속성 | 앞부분 | 끝부분 |", "|---|---|---|---|---|---|"] + rows
    (output / "elements.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    split_html(sys.argv[1], sys.argv[2])
