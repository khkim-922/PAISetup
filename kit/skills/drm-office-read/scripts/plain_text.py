"""벗기는 손의 글 짓기 — 벗긴 평문 파일에서 부르는 쪽이 받는 읽을 글(``.md``)을 짓는다.

코드를 못 돌리는 부르는 쪽(사람 없는 아침 보고 · 문서함 ``read`` · DRM 길잡이)은 감긴 문서의 글을 이 손을 거쳐서만 받는다 — 그 글을
평문 파일 곁에서 함께 낸다. 워드 · PDF 는 공식 안내의 명령(``pandoc -t markdown``) 그대로(겉 표만 꼬리표로 · 받은 표는 ``-t json`` 의
칸으로 지은 파이프 표), 엑셀은 openpyxl 로 읽어 칸에 저장된 서식으로
되살린 표 줄이다 — 날값을 그대로 내는 파서는 ``87.5%`` 를 ``0.875`` 로, ``1.2345E-05`` 를 ``0.000012`` 로 바꾼다.

부르는 꼴 — 짓는 손(``plain_build.py``)이 지은 뒤 같은 프로세스에서 부른다(파이썬을 한 판에 한 번 띄운다)::

    word_text([(쪽 번호 | None, 벗긴 .docx), …], 겉 표마다의 쪽 | None) -> (글, {"tables": 겉 표 수, "inline": 표를 글 끝에 다 실었나})
    picked_tables_text([(쪽 번호 | None, 벗긴 .docx), …], [표 번호, …], 목차 머리, 겉 표마다의 쪽 | None) -> (글, {"tables", "picked"})
    sheet_text(벗긴 .xlsx, 창 계획) -> (글, {"sheets": 시트 수, "partial": 다 못 읽은 수})

워드 · PDF 의 표는 본문에서 꼬리표 한 줄이 되고 글 앞에 표 목록이 선다 — 표는 번호로 골라 받는다(아래 「워드 · PDF 의 표」).

창 계획(``strip.ps1`` 의 시트 창 짓기가 칸 JSON 의 ``plan`` 에 싣는다)::

    {"mode": "Text" | "Outline", "max_cells": 칸 한도, "outline_rows": 구조 한 장의 앞 행 수,
     "sheets": [{"name", "grid", "rows", "cols", "address", "hidden", "whole": 창 | null}],
     "slices": [{"sheet": 시트 이름, …창}]}      # 창 = {"row0", "col0", "rows", "cols", "take", "range"}

창의 ``rows`` 는 그 창이 시트에서 차지하는 행 수, ``take`` 는 받은 행 수다 — ``take`` 가 ``rows`` 보다 작으면 앞 행만 받은 것이다.
못 지으면 ``TextFailed``(까닭 한 줄 — 부르는 쪽이 실패 줄에 싣는다).
"""
from __future__ import annotations

import datetime
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANSWER_FILE = HERE / "answer.json"
# 본문 조각의 머리 · 칸 안 줄 나눔 — PowerShell 이 짓는 덱 · 판독 글과 같은 표기다
PART_HEAD = "### "
CELL_BREAK = "<br>"
PANDOC_ARGS = ("-t", "markdown")
# 말
PANDOC_MISSING = "pandoc 이 없다 — 워드 · PDF 의 글은 pandoc 이 짓는다. 설치를 다시 돌린다(설치기가 뒤에서 깐다)"
PANDOC_FAILED = "pandoc 이 글을 못 지었다({0}): {1}"
SHEETS_HEAD = "{0} — 시트 {1} 장 (범위는 값 · 수식이 든 칸까지다 — 서식만 든 빈 칸은 안 센다)"
SHEETS_TABLE = ("| # | 시트 | 범위 | 행 × 열 | 읽은 것 |", "|---|---|---|---|---|")
STATE_WORD = {"Chart": "차트 시트", "Empty": "비었다", "NotPicked": "안 고름", "Whole": "다 읽음"}
PART_WORD = "앞 {0} 행만"
RANGED_WORD = "범위 {0}"
SHEET_HIDDEN_TAG = " (숨김)"
SHEET_HEAD = "시트: {0}"
SLICE_WHERE = " · 범위 {0}"
PART_NOTE = " (앞 {0} 행 · 전체 {1} 행)"
REPEAT_NOTE = "(위 줄과 같은 줄이 {0} 줄 더 있다)"
# 숨김 · 메모 — 코드를 못 돌리는 쪽이 필터 걸린 시트의 합에 숨은 행을 더하지 않고, 칸 메모를 답할 수 있게 글에 싣는다
HIDDEN_ROW_TAG = " (숨긴 행)"
HIDDEN_COLS_LINE = "숨긴 열 — {0}"
HIDDEN_COL_WORD = "{0}(표의 {1} 째 칸)"
NOTE_LINE = "메모 — {0}: {1}"
PARTIAL_NOTE = ("다 못 읽은 시트가 {0} 장이다 — 한 부름의 칸 한도({1})를 넘었다. 넘친 시트의 뒤는 그 자리만 -Range \"<시트>!<A1 주소>\""
                "(위 범위 안에서)로 받고, 셈할 값은 -Plain 의 평문 .xlsx 를 xlsx 안내로 읽는다(칸 한도 없이 다 온다 · 이 부름은 앞 행만 "
                "받아 평문 파일을 안 놓았다). 고르기 전에 이 목차와 앞 행으로 무엇이 필요한가부터 정한다")
OUTLINE_NOTE = ("값은 칸 시트마다 앞 {0} 행까지만 실었다 — 다음 부름: 시트 통째는 -Sheets \"<시트>\", 시트 안은 "
                "-Range \"<시트>!<A1 주소>\"(위 범위 안에서 · 여럿은 / 로 잇는다). 그 부름 곁에 놓이는 평문 .xlsx 를 셈에 쓴다")


class TextFailed(Exception):
    """글 짓기가 진 까닭 한 줄."""


def outline_head() -> str:
    """글 맨 위 목차의 머리 — 곁의 값 파일 ``answer.json`` 의 ``outline_head``(문서함 · 놓인 재료가 이 머리로 낡았나를 가른다)."""
    try:
        return json.loads(ANSWER_FILE.read_text(encoding="utf-8"))["outline_head"]
    except (OSError, ValueError, KeyError) as exc:
        raise TextFailed(f"목차 머리를 못 읽었다({ANSWER_FILE.name}): {exc}") from None


# ── 워드 · PDF — 공식 안내의 명령 그대로 ──────────────────────────────────────────────────────────

def pandoc_text(docx: Path) -> str:
    """벗긴 ``.docx`` 하나의 pandoc 마크다운 — pandoc 이 없거나 지면 ``TextFailed``."""
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise TextFailed(PANDOC_MISSING)
    done = subprocess.run([pandoc, *PANDOC_ARGS, str(docx)], capture_output=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        last = next((line for line in reversed(done.stderr.splitlines()) if line.strip()), f"종료 {done.returncode}")
        raise TextFailed(PANDOC_FAILED.format(docx.name, last))
    return done.stdout


def pandoc_json(docx: Path) -> dict:
    """벗긴 ``.docx`` 하나의 pandoc 문서 나무(``-t json``) — 표의 칸 · 병합을 pandoc 이 읽은 그대로 받는다."""
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise TextFailed(PANDOC_MISSING)
    done = subprocess.run([pandoc, "-t", "json", str(docx)], capture_output=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        last = next((line for line in reversed(done.stderr.splitlines()) if line.strip()), f"종료 {done.returncode}")
        raise TextFailed(PANDOC_FAILED.format(docx.name, last))
    return json.loads(done.stdout)


# ── 워드 · PDF 의 표 — 표 목록 · 꼬리표 본문 · 골라 받기 ──────────────────────────────────────────────────
# 큰 보고서의 표를 pandoc 마크다운에 그대로 두면 칸 너비를 맞춘 격자 표의 빈칸 · 테두리가 글의 대부분이 된다(회사 175 쪽 PDF — 71.1 만 자 가운데
# 표를 뺀 글은 16.4 만 자). 그래서 첫 판은 본문의 겉 표(다른 표 · 글상자 안이 아닌 표 — 워드의 ``Document.Tables`` 와 같은 모음)를 꼬리표 한
# 줄로 바꾸고 표 목록을 앞에 세우며, 표는 번호로 골라 놓인 평문 ``.docx`` 에서 받는다(앱을 안 띄운다).

W_URI = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DOC_PART = "word/document.xml"
# pandoc 에 넘기기 전 표 자리에 두는 낱말 — 글에 안 나올 꼴(영문 대문자 · 숫자만이라 pandoc 이 안 바꿔 적는다). 짓고 나서 꼬리표로 바꾼다
TABLE_TOKEN = "QZDRMTABLE{0:05d}QZ"
TOKEN_RE = re.compile(r"QZDRMTABLE(\d{5})QZ")
LEAD_CHARS = 40                     # 표 목록의 앞 글 — 바로 앞 문단의 첫 낱말들을 이만큼까지
# 표를 다 합친 글이 이만큼 이하면 글 끝 「## 표」 절에 표를 다 싣는다 — 작은 문서는 한 판에 끝나고, 꼬리표만 보고 표를 건너뛰지 않는다
TABLES_INLINE_CHARS = 12000
MERGED_LEFT = "←"                   # 왼쪽 칸과 합친 칸(가로 병합이 덮은 자리)
MERGED_UP = "↑"                     # 위 칸과 합친 칸(세로 병합이 덮은 자리)
# 말
TABLE_LIST_HEAD = "## 표 목록 — 표 {0} 개 · 본문의 표 자리는 「[표 N · 쪽 P · 행 × 열]」 한 줄이다"
TABLE_LIST_ALL = " · 표는 글 끝 「## 표」 절에 다 실었다"
TABLE_LIST_PICK = (" · 표는 이 글에 안 실었다 — 같은 부름에 -Tables \"N\"(여럿은 \"N,M\")을 더해 받는다(앞서 놓인 평문에서 받아 "
                   "앱을 안 띄운다 · 문서함은 그 손의 표 고름)")
TABLE_LIST_COLS = ("| 표 | 쪽 | 앞 글 | 행 × 열 |", "|---|---|---|---|")
TABLE_LIST_ROW = "| {0} | {1} | {2} | {3} × {4} |"
TABLE_LIST_FAILED = "(표 목록을 못 지었다 — {0}. 표는 본문에 그대로 둔다)"
TABLE_TAG = "[표 {0} · 쪽 {1} · {2} × {3}]"
TABLES_SECTION = "## 표"
TABLE_HEAD = "### 표 {0} · 쪽 {1} · {2} × {3}{4}"
TABLE_LEAD_TAIL = " · 앞 글 「{0}」"
FIRST_ROW_WORD = "(첫 행) "
PAGE_UNKNOWN = "?"
MERGE_NOTE = f"({MERGED_LEFT} 는 왼쪽 칸과, {MERGED_UP} 는 위 칸과 합친 칸이다 · 칸 안 줄 나눔은 {CELL_BREAK})"
EMPTY_TABLE = "(빈 표 — pandoc 이 칸을 못 읽었다)"
PICK_HEAD = "{0} — 고른 표 {1} · 표 {2} 개 가운데"
NO_SUCH_TABLE = "표 {0} 가 없다 — 이 문서{1}의 표는 {2}"
NO_TABLES_WORD = "없다"
PAGES_SCOPE = "(고른 쪽 {0})"


def _w(local: str) -> str:
    return f"{{{W_URI}}}{local}"


SKIP_TEXT = {_w("txbxContent"), _w("delText"), _w("instrText"), _w("delInstrText"),
             "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"}


def run_text(node) -> str:
    """요소 안의 글 — ``w:t`` 를 차례로 잇고 탭 · 줄 나눔은 빈칸으로. 글상자 · 지운 글 · 필드 명령 · 갈음 판(``mc:Fallback``)은 건넌다."""
    if node.tag in SKIP_TEXT:
        return ""
    if node.tag == _w("t"):
        return node.text or ""
    if node.tag in (_w("tab"), _w("br"), _w("cr")):
        return " "
    return "".join(run_text(child) for child in node)


def squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def table_rows(tbl) -> list:
    """표의 행 — 그 표에 바로 든 ``w:tr``(내용 컨트롤 · 사용자 XML 감싸개 안 포함 · 안의 표는 안 센다)."""
    rows = []
    for child in tbl:
        if child.tag == _w("tr"):
            rows.append(child)
        elif child.tag not in (_w("tbl"), _w("tblPr"), _w("tblGrid")):
            rows.extend(table_rows(child))
    return rows


def row_cells(tr) -> list:
    cells = []
    for child in tr:
        if child.tag == _w("tc"):
            cells.append(child)
        elif child.tag not in (_w("trPr"), _w("tblPrEx")):
            cells.extend(row_cells(child))
    return cells


def table_shape(tbl) -> tuple[int, int, str, int]:
    """겉 표 하나의 (행 수, 열 수, 첫 행의 글, 표 글의 어림 크기). 열은 표 격자(``w:tblGrid``)의 칸 수 — 없으면 행마다 합친 칸을 센 가장
    큰 값. 어림 크기는 칸 글 길이 · 칸마다 구분자 몫을 더한 것이다(글 끝에 다 실을까를 가른다)."""
    rows = table_rows(tbl)
    grid = tbl.find(_w("tblGrid"))
    grid_cols = len(grid.findall(_w("gridCol"))) if grid is not None else 0
    size = widest = 0
    for tr in rows:
        span_sum = 0
        for tc in row_cells(tr):
            span = tc.find(f"{_w('tcPr')}/{_w('gridSpan')}")
            span_sum += int(span.get(_w("val"), "1")) if span is not None else 1
            size += len(squeeze(run_text(tc))) + 3
        widest = max(widest, span_sum)
    cols = grid_cols or widest
    first = " · ".join(t for t in (squeeze(run_text(tc)) for tc in row_cells(rows[0])) if t) if rows else ""
    return len(rows), cols, first, size


def body_tables(body) -> list[tuple[object, str]]:
    """본문의 겉 표마다 (표 요소, 바로 앞 문단의 글) — 문서 차례. 겉 표는 다른 표 · 글상자 안이 아닌 표다(내용 컨트롤 · 사용자 XML ·
    고친 흔적 감싸개 안은 든다). 앞 문단은 앞 표 뒤의 마지막 글 있는 문단이다 — 표가 잇달면 비어 첫 행이 대신 선다."""
    found, last = [], [""]

    def walk(node):
        for child in node:
            if child.tag == _w("p"):
                text = squeeze(run_text(child))
                if text:
                    last[0] = text
            elif child.tag == _w("tbl"):
                found.append((child, last[0]))
                last[0] = ""
            elif child.tag not in SKIP_TEXT and child.tag != _w("sectPr"):
                walk(child)
    walk(body)
    return found


def table_spans(xml: str, prefix: str) -> list[tuple[int, int]]:
    """``document.xml`` 글에서 겉 표마다 (시작, 끝) 자리 — 표 · 글상자의 깊이를 세어 깊이 0 의 ``<w:tbl>`` 부터 짝 ``</w:tbl>`` 까지. 바이트를
    그대로 두고 그 자리만 바꿔 끼우려고 나무가 아니라 글에서 찾는다(되짓기는 접두사를 바꾼다 — 짓는 손 머리말)."""
    tag = re.compile(rf"<(/?){re.escape(prefix)}:(tbl|txbxContent)(?=[\s/>])[^>]*?(/?)>")
    spans, tbl, box, start = [], 0, 0, 0
    for m in tag.finditer(xml):
        closing, name, empty = m.group(1), m.group(2), m.group(3)
        if empty:
            continue
        if name == "txbxContent":
            box += -1 if closing else 1
            continue
        if not closing:
            if tbl == 0 and box == 0:
                start = m.start()
            tbl += 1
        else:
            tbl -= 1
            if tbl == 0 and box == 0:
                spans.append((start, m.end()))
    return spans


def word_prefix(xml: str) -> str:
    m = re.search(rf'xmlns:([\w.-]+)="{re.escape(W_URI)}"', xml)
    if not m:
        raise TextFailed(f"본문 파트에 워드 이름공간이 없다({DOC_PART})")
    return m.group(1)


def lead_words(text: str) -> str:
    """앞 글 칸 — 첫 낱말들을 ``LEAD_CHARS`` 자까지(넘으면 낱말 끝에서 자르고 「…」)."""
    if len(text) <= LEAD_CHARS:
        return text
    cut = text[:LEAD_CHARS]
    at = cut.rfind(" ")
    return (cut[:at] if at > LEAD_CHARS // 2 else cut).rstrip() + "…"


def cell_escape(text: str) -> str:
    return text.replace("|", "\\|")


class WordPart:
    """벗긴 워드 패키지 하나 — 본문 글과 그 겉 표들. ``page`` 는 쪽 고름의 쪽(통째면 None), ``table_pages`` 는 워드가 센 겉 표마다의 쪽."""

    def __init__(self, page: int | None, docx: Path, table_pages: list[int] | None = None):
        import xml.etree.ElementTree as ET
        import zipfile

        self.page, self.docx = page, docx
        with zipfile.ZipFile(docx) as z:
            self.xml = z.read(DOC_PART).decode("utf-8")
        self.prefix = word_prefix(self.xml)
        self.spans = table_spans(self.xml, self.prefix)
        body = ET.fromstring(self.xml.encode("utf-8")).find(_w("body"))
        found = body_tables(body) if body is not None else []
        if len(found) != len(self.spans):
            raise TextFailed(f"겉 표의 수가 갈린다 — 나무 {len(found)} · 글 {len(self.spans)}")
        self.tables = []
        for k, (tbl, lead) in enumerate(found):
            rows, cols, first, size = table_shape(tbl)
            self.tables.append({"rows": rows, "cols": cols, "lead": lead or (FIRST_ROW_WORD + first if first else ""),
                                "size": size, "page": self.table_page(k, table_pages)})

    def table_page(self, k: int, table_pages: list[int] | None):
        if self.page is not None:
            return self.page
        if table_pages and len(table_pages) == len(self.spans):
            return table_pages[k]
        return PAGE_UNKNOWN

    def token_para(self, n: int) -> str:
        p = self.prefix
        return f"<{p}:p><{p}:r><{p}:t>{TABLE_TOKEN.format(n)}</{p}:t></{p}:r></{p}:p>"

    def write_variant(self, xml: str, out: Path) -> None:
        """본문 파트만 바꾼 패키지 사본을 쓴다 — 나머지 파트(번호 · 스타일 · 관계 · 그림)는 바이트째 옮긴다."""
        import zipfile

        with zipfile.ZipFile(self.docx) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
            for info in src.infolist():
                dst.writestr(info, xml.encode("utf-8") if info.filename == DOC_PART else src.read(info.filename))

    def tagged_markdown(self, first_number: int, work: Path) -> str:
        """겉 표마다 그 자리에 낱말 문단을 둔 사본의 pandoc 글 — 낱말은 표 번호(``first_number`` 부터)다."""
        pieces, at = [], 0
        for k, (s, e) in enumerate(self.spans):
            pieces += [self.xml[at:s], self.token_para(first_number + k)]
            at = e
        pieces.append(self.xml[at:])
        variant = work / f"{self.docx.stem}.tagged.docx"
        self.write_variant("".join(pieces), variant)
        return pandoc_text(variant)

    def picked_tree(self, picked: list[tuple[int, int]], work: Path) -> dict:
        """고른 겉 표(번호, 이 패키지 안의 차례)만 본문에 둔 사본의 pandoc 나무 — 표마다 앞에 그 번호의 낱말 문단을 둔다."""
        m = re.search(rf"<{re.escape(self.prefix)}:body(?=[\s>])[^>]*>", self.xml)
        end = self.xml.rfind(f"</{self.prefix}:body>")
        inner = "".join(self.token_para(n) + self.xml[self.spans[k][0]:self.spans[k][1]] for n, k in picked)
        variant = work / f"{self.docx.stem}.picked.docx"
        self.write_variant(self.xml[:m.end()] + inner + self.xml[end:], variant)
        return pandoc_json(variant)


# ── pandoc 나무의 표 → 파이프 표 ──

def inline_text(items) -> str:
    out = []
    for item in items:
        kind, content = item.get("t"), item.get("c")
        if kind == "Str":
            out.append(content)
        elif kind in ("Space", "SoftBreak"):
            out.append(" ")
        elif kind == "LineBreak":
            out.append(CELL_BREAK)
        elif kind in ("Code", "Math", "RawInline"):
            out.append(content[1])
        elif kind in ("Emph", "Strong", "Underline", "Strikeout", "Superscript", "Subscript", "SmallCaps"):
            out.append(inline_text(content))
        elif kind == "Quoted":
            mark = '"' if content[0].get("t") == "DoubleQuote" else "'"
            out.append(mark + inline_text(content[1]) + mark)
        elif kind in ("Span", "Link", "Cite"):
            out.append(inline_text(content[1] if kind != "Cite" else content[1]))
        # Image · Note 은 칸 값이 아니다 — 그림은 그림 뜨기의 몫, 각주는 본문 글이 싣는다
    return "".join(out)


def block_lines(blocks) -> list[str]:
    """칸 안 문단들을 줄마다 — 안의 표는 행마다 「칸 / 칸」, 글머리는 「- 」를 붙인다."""
    lines = []
    for block in blocks:
        kind, content = block.get("t"), block.get("c")
        if kind in ("Para", "Plain"):
            lines.append(inline_text(content))
        elif kind == "Header":
            lines.append(inline_text(content[2]))
        elif kind == "LineBlock":
            lines += [inline_text(line) for line in content]
        elif kind == "CodeBlock":
            lines += content[1].splitlines()
        elif kind in ("BulletList", "OrderedList"):
            items = content if kind == "BulletList" else content[1]
            lines += ["- " + " ".join(block_lines(item)) for item in items]
        elif kind == "BlockQuote":
            lines += block_lines(content)
        elif kind == "Div":
            lines += block_lines(content[1])
        elif kind == "Table":
            lines += [" / ".join(row) for row in table_grid(content)[0]]
    return [line.strip() for line in lines if line.strip()]


def table_grid(table) -> tuple[list[list[str]], bool]:
    """pandoc 나무의 표 하나 → (칸 글의 격자, 합친 칸이 있나). 합친 칸은 왼쪽 위 칸에 값을 두고 덮인 자리를 ``MERGED_LEFT``(같은 행) ·
    ``MERGED_UP``(아래 행)로 채운다 — 값이 한 번만 나와 합을 두 번 세지 않고, 덮인 자리가 어느 칸의 것인가가 남는다."""
    _attr, _caption, specs, head, bodies, foot = table
    rows = list(head[1])
    for body in bodies:
        rows += body[2] + body[3]
    rows += foot[1]
    width = len(specs)
    grid: list[list[str | None]] = []
    merged = False
    for r, row in enumerate(rows):
        while len(grid) <= r:
            grid.append([None] * width)
        c = 0
        for cell in row[1]:
            _cattr, _align, rowspan, colspan, blocks = cell
            while c < width and grid[r][c] is not None:
                c += 1
            if c >= width:
                break
            grid[r][c] = cell_escape(CELL_BREAK.join(block_lines(blocks)))
            for dr in range(rowspan):
                while len(grid) <= r + dr:
                    grid.append([None] * width)
                for dc in range(colspan):
                    if (dr or dc) and c + dc < width:
                        grid[r + dr][c + dc] = MERGED_LEFT if dr == 0 else MERGED_UP
                        merged = True
            c += colspan
    return [[cell if cell is not None else "" for cell in row] for row in grid], merged


def pipe_lines(grid: list[list[str]]) -> list[str]:
    if not grid:
        return [EMPTY_TABLE]
    width = len(grid[0])
    lines = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * width]
    return lines + ["| " + " | ".join(row) + " |" for row in grid[1:]]


def tables_in_tree(tree: dict) -> dict[int, dict]:
    """고른 사본의 나무에서 번호 낱말 문단마다 그 뒤 첫 표 — {번호: pandoc 표}. 낱말 뒤에 표가 없으면(pandoc 이 빈 표를 버렸다) 안 든다."""
    found, current = {}, None
    for block in tree.get("blocks", []):
        if block.get("t") in ("Para", "Plain"):
            m = TOKEN_RE.fullmatch(inline_text(block["c"]).strip())
            if m:
                current = int(m.group(1))
                continue
        if block.get("t") == "Table" and current is not None:
            found[current] = block["c"]
            current = None
    return found


# ── 엮기 ──

def number_tables(parts: list[WordPart]) -> list[tuple[int, WordPart, int]]:
    """부름의 겉 표 모두에 번호를 단다 — (번호, 패키지, 패키지 안의 차례). 번호는 패키지 차례(쪽 고름이면 고른 쪽 차례)로 1 부터 잇는다."""
    out, n = [], 0
    for part in parts:
        for k in range(len(part.tables)):
            n += 1
            out.append((n, part, k))
    return out


def table_head(n: int, facts: dict, with_lead: bool) -> str:
    lead = TABLE_LEAD_TAIL.format(facts["lead"]) if with_lead and facts["lead"] else ""
    return TABLE_HEAD.format(n, facts["page"], facts["rows"], facts["cols"], lead)


def render_tables(numbered: list[tuple[int, WordPart, int]], work: Path, with_lead: bool) -> list[str]:
    """번호 붙은 겉 표들을 「### 표 N · …」 머리와 파이프 표로 — 패키지마다 고른 표만 든 사본을 pandoc 나무로 한 번 읽는다."""
    trees = {}
    for part in {id(p): p for _, p, _ in numbered}.values():
        trees[id(part)] = tables_in_tree(part.picked_tree([(n, k) for n, p, k in numbered if p is part], work))
    lines, merged = [], False
    for n, part, k in numbered:
        table = trees[id(part)].get(n)
        grid, has_merge = table_grid(table) if table is not None else ([], False)
        merged = merged or has_merge
        lines += ["", table_head(n, part.tables[k], with_lead), ""] + pipe_lines(grid)
    return ([MERGE_NOTE] if merged else []) + lines


def list_lines(numbered, staged_note: str) -> list[str]:
    lines = [TABLE_LIST_HEAD.format(len(numbered)) + staged_note, *TABLE_LIST_COLS]
    for n, part, k in numbered:
        facts = part.tables[k]
        lines.append(TABLE_LIST_ROW.format(n, facts["page"], cell_escape(lead_words(facts["lead"])), facts["rows"], facts["cols"]))
    return lines


# 표 목록 한 줄의 꼴을 되읽는 틀 — 쓰는 꼴(TABLE_LIST_ROW)에서 짓는다: 번호 · 쪽(숫자나 「?」) · 앞 글 · 행 · 열
LIST_ROW = re.compile("^" + re.escape(TABLE_LIST_ROW).replace(r"\{0\}", r"(\d+)").replace(r"\{1\}", r"(\d+|\?)")
                      .replace(r"\{2\}", ".*").replace(r"\{3\}", r"\d+").replace(r"\{4\}", r"\d+") + "$")


def listed_pages(text: str) -> list[int] | None:
    """앞서 지은 읽을 글의 「## 표 목록」 에서 겉 표마다의 쪽 — 놓인 평문만으로 표를 받는 판이 그 쪽을 잇는다(평문 패키지는 쪽을 안 싣는다).
    목록이 없거나 쪽이 「?」 이거나 번호가 1 부터 안 이으면 None."""
    pages, inside = [], False
    for line in text.splitlines():
        if line.startswith(TABLE_LIST_HEAD.split("{")[0]):
            inside = True
            continue
        if inside:
            m = LIST_ROW.match(line)
            if m:
                if int(m.group(1)) != len(pages) + 1 or m.group(2) == PAGE_UNKNOWN:
                    return None
                pages.append(int(m.group(2)))
            elif line not in TABLE_LIST_COLS:
                break
    return pages or None


def tag_line(n: int, facts: dict) -> str:
    return TABLE_TAG.format(n, facts["page"], facts["rows"], facts["cols"])


def plain_word_text(parts: list[tuple[int | None, Path]]) -> str:
    """표를 안 가른 글 — 쪽 고름이면 쪽마다 「### 쪽 N」 머리와 그 쪽 패키지의 pandoc 글, 아니면 패키지 하나의 글."""
    out = []
    for page, docx in parts:
        if page is not None:
            out.append(f"{PART_HEAD}쪽 {page}\n")
        out.append(pandoc_text(docx).rstrip("\n") + "\n")
    return "".join(out)


def load_parts(parts: list[tuple[int | None, Path]], table_pages: list[int] | None = None) -> list[WordPart]:
    return [WordPart(page, docx, table_pages if page is None else None) for page, docx in parts]


def word_text(parts: list[tuple[int | None, Path]], table_pages: list[int] | None = None) -> tuple[str, dict]:
    """벗긴 워드 패키지들의 읽을 글과 셈 ``{"tables": 겉 표 수, "inline": 표를 글 끝에 다 실었나}``.

    겉 표가 없으면 pandoc 글 그대로다. 있으면 「## 표 목록」(표마다 번호 · 쪽 · 앞 글 · 행 × 열) → 본문(표 자리는 꼬리표 한 줄 · 쪽 고름이면
    쪽마다 「### 쪽 N」) → 표를 다 합친 어림 크기가 ``TABLES_INLINE_CHARS`` 이하면 「## 표」 절에 표를 다 싣는다. ``table_pages`` 는 통째 판에서
    워드가 센 겉 표마다의 쪽이다 — 수가 안 맞거나 없으면 쪽 칸이 ``PAGE_UNKNOWN`` 이다. 표를 가르는 걸음 어디서든 지면(겉 표를 두 길이 다르게
    센 판 · 표 자리 낱말이 pandoc 글에서 빠진 판 · 패키지 꼴이 낯선 판) 표를 안 가른 글에 그 까닭 한 줄을 단다 — 읽기 자체는 선다."""
    try:
        return staged_text(parts, table_pages)
    except Exception as exc:                  # 표 가르기는 덧붙인 걸음이다 — 그 걸음이 진 것으로 읽기를 잃지 않는다
        if isinstance(exc, TextFailed) and str(exc) == PANDOC_MISSING:
            raise
        why = str(exc) if isinstance(exc, TextFailed) else f"{type(exc).__name__}: {exc}"
        return TABLE_LIST_FAILED.format(why) + "\n\n" + plain_word_text(parts), {"tables": 0, "inline": False}


def staged_text(parts: list[tuple[int | None, Path]], table_pages: list[int] | None = None) -> tuple[str, dict]:
    """``word_text`` 의 표를 가른 글 — 지면 던진다(까닭은 ``word_text`` 가 글에 단다)."""
    import tempfile

    loaded = load_parts(parts, table_pages)
    numbered = number_tables(loaded)
    if not numbered:
        return plain_word_text(parts), {"tables": 0, "inline": False}
    inline = sum(part.tables[k]["size"] for _, part, k in numbered) <= TABLES_INLINE_CHARS
    work = Path(tempfile.mkdtemp(prefix="drm-tables-"))
    try:
        out = list_lines(numbered, TABLE_LIST_ALL if inline else TABLE_LIST_PICK) + [""]
        facts = {n: part.tables[k] for n, part, k in numbered}
        first = 1
        for part in loaded:
            if part.page is not None:
                out.append(f"{PART_HEAD}쪽 {part.page}")
            md = part.tagged_markdown(first, work)
            missing = [n for n in range(first, first + len(part.tables)) if TABLE_TOKEN.format(n) not in md]
            if missing:
                raise TextFailed(f"표 자리 낱말을 pandoc 글에서 못 찾았다 — 표 {missing[:5]}")
            out.append(TOKEN_RE.sub(lambda m: tag_line(int(m.group(1)), facts[int(m.group(1))]), md).rstrip("\n"))
            first += len(part.tables)
        if inline:
            out += ["", TABLES_SECTION] + render_tables(numbered, work, with_lead=False)
        return "\n".join(out) + "\n", {"tables": len(numbered), "inline": inline}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def picked_tables_text(parts: list[tuple[int | None, Path]], picks: list[int], head: str,
                       table_pages: list[int] | None = None) -> tuple[str, dict]:
    """고른 표의 글 — 「## 목차 — 고른 표 …」 한 줄 · 빈 줄 → (합친 칸이 있으면 그 표기 줄) → 표마다 「### 표 N · 쪽 · 행 × 열 · 앞 글」과
    파이프 표. 번호는 읽을 글의 표 목록과 같은 차례다(같은 패키지 · 같은 쪽 고름). 없는 번호면 ``TextFailed``(있는 번호의 범위를 댄다)."""
    import tempfile

    loaded = load_parts(parts, table_pages)
    numbered = number_tables(loaded)
    by_number = {n: (n, part, k) for n, part, k in numbered}
    pages = [p for p, _ in parts if p is not None]
    scope = PAGES_SCOPE.format(", ".join(map(str, pages))) if pages else ""
    for n in picks:
        if n not in by_number:
            have = f"1–{len(numbered)}" if numbered else NO_TABLES_WORD
            raise TextFailed(NO_SUCH_TABLE.format(n, scope, have))
    work = Path(tempfile.mkdtemp(prefix="drm-tables-"))
    try:
        lines = [PICK_HEAD.format(head, ", ".join(map(str, picks)), len(numbered)) + (f" {scope}" if scope else ""), ""]
        lines += render_tables([by_number[n] for n in picks], work, with_lead=True)
        return "\n".join(lines).replace("\n\n\n", "\n\n") + "\n", {"tables": len(numbered), "picked": picks}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ── 엑셀 — 칸에 저장된 서식으로 되살린 표 줄 ──────────────────────────────────────────────────────

def format_kind(fmt: str) -> tuple[str, int]:
    """칸의 서식 코드 하나 → (갈래, 소수 자리). 갈래는 Date · DateTime · Time · Percent · Thousands · Fixed · Raw — 수 칸은 시각 · 백분율 ·
    천 단위 · 고정 소수만 되살리고 나머지는 날값이다. 따옴표 글 · 역빗금 뒤 글자 · ``[$-412]`` 꼴은 서식의 뜻이 아니라 걷고 본다.
    빌린 규격 — mail-secretary ``secretary/office_read.ps1`` 의 ``Format-Cell``(9f9cf9b)."""
    f = re.sub(r"\[[^\]]*\]", "", re.sub(r"\\.", "", re.sub(r'"[^"]*"', "", fmt or ""))).lower()
    if re.search("[yd]", f):
        kind = "DateTime" if "h" in f else "Date"
    elif "h" in f and ":" in f:
        kind = "Time"
    elif "%" in f:
        kind = "Percent"
    elif "#,##0" in f:
        kind = "Thousands"
    elif re.fullmatch(r"0\.0+", f):
        kind = "Fixed"
    else:
        kind = "Raw"
    places = re.search(r"\.(0+)", f)
    return kind, len(places.group(1)) if places else 0


def round_trip(value: float) -> str:
    """수의 날값 글 — 되돌려 읽으면 같은 수가 되는 가장 짧은 꼴(지수는 ``1.2345E-05`` 꼴). 정수 값은 소수점 없이."""
    if float(value).is_integer() and abs(value) < 1e15:
        return str(int(value))
    text = repr(float(value))
    if "e" in text:
        mantissa, exp = text.split("e")
        return f"{mantissa}E{int(exp):+03d}"
    return text


def date_text(value: datetime.datetime, kind: str) -> str:
    """날짜 칸의 글 — 갈래가 Date 면 날짜만, DateTime 이면 날짜와 시각, 그 밖은 시각이 0 이면 날짜만."""
    if kind == "Date" or (kind != "DateTime" and value.time() == datetime.time()):
        return value.strftime("%Y-%m-%d")
    return value.strftime("%Y-%m-%d %H:%M")


def temporal_text(value, kind: str) -> str | None:
    """날짜 · 시각 칸(openpyxl 이 날짜 서식의 칸을 날짜 · 시각으로 준다)의 글 — 시각 갈래면 시:분, 그 밖은 ``date_text``. 날짜 · 시각이
    아니면 None."""
    if isinstance(value, datetime.datetime):
        return value.strftime("%H:%M") if kind == "Time" else date_text(value, kind)
    if isinstance(value, datetime.time):
        return value.strftime("%H:%M")
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d")
    return None


NUMBER_SHAPES = {
    "Time": lambda v, n: (datetime.datetime(1899, 12, 30) + datetime.timedelta(days=v)).strftime("%H:%M"),
    "Percent": lambda v, n: f"{v * 100:.{n}f}%",
    "Thousands": lambda v, n: f"{v:,.{n}f}",
    "Fixed": lambda v, n: f"{v:.{n}f}",
}


def cell_text(value, fmt: str) -> str:
    """칸 하나를 사람이 읽는 글로 — 빈 칸은 빈 글, 날짜 칸은 날짜 글(``temporal_text``), 수는 그 칸 서식의 갈래(``format_kind``)의 시각 ·
    백분율 · 천 단위 · 고정 소수로(``NUMBER_SHAPES`` — 그 밖은 날값 ``round_trip``), 그 밖은 그대로(글 안 줄 나눔만 ``CELL_BREAK`` — 안
    바꾸면 표 줄 하나가 두 줄로 갈려 뒤 칸이 다음 행으로 읽힌다). 오류 칸은 오류 이름 글로 온다."""
    if value is None:
        return ""
    kind, places = format_kind(fmt)
    shown = temporal_text(value, kind)
    if shown is not None:
        return shown
    if isinstance(value, datetime.timedelta):
        value = value.total_seconds() / 86400
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return re.sub(r"\r\n|\r|\n", CELL_BREAK, str(value))
    return NUMBER_SHAPES.get(kind, lambda v, n: round_trip(v))(value, places)


def sheet_state(sheet: dict, slices: list[dict]) -> str:
    """시트 하나가 이 부름에서 어떻게 읽혔나 — Chart · Empty · Part(앞 행만) · Whole · Ranged(범위 조각만) · NotPicked."""
    if not sheet["grid"]:
        return "Chart"
    if not sheet["rows"]:
        return "Empty"
    whole = sheet.get("whole")
    if whole:
        return "Part" if whole["take"] < whole["rows"] else "Whole"
    return "Ranged" if slices else "NotPicked"


def slice_word(window: dict) -> str:
    """목차의 읽은 것 칸에 싣는 범위 조각 하나 — 받은 자리의 주소, 앞 행만 받았으면 「주소 앞 N 행만」."""
    if window["take"] < window["rows"]:
        return f"{window['range']} {PART_WORD.format(window['take'])}"
    return window["range"]


def state_word(sheet: dict, slices: list[dict]) -> str:
    """목차의 읽은 것 칸 — 앞 행만이면 그 행 수, 범위 조각만이면 그 조각들, 그 밖은 상태의 낱말."""
    state = sheet_state(sheet, slices)
    if state == "Part":
        return PART_WORD.format(sheet["whole"]["take"])
    if state == "Ranged":
        return RANGED_WORD.format(", ".join(slice_word(w) for w in slices))
    return STATE_WORD[state]


def outline_lines(plan: dict, head: str) -> list[str]:
    """「## 목차」 표 — 번호 · 시트(숨긴 시트는 꼬리) · 범위 · 행 × 열 · 읽은 것."""
    sheets, slices = plan["sheets"], plan.get("slices") or []
    lines = [SHEETS_HEAD.format(head, len(sheets)), *SHEETS_TABLE]
    for i, sheet in enumerate(sheets, start=1):
        word = state_word(sheet, [w for w in slices if w["sheet"] == sheet["name"]])
        label = sheet["name"].replace("|", "\\|") + (SHEET_HIDDEN_TAG if sheet["hidden"] else "")
        lines.append(f"| {i} | {label} | {sheet['address']} | {sheet['rows']} × {sheet['cols']} | {word} |")
    return lines


def read_order(plan: dict) -> list[tuple[str, dict]]:
    """받을 창의 차례 — 통째로 받은 시트(시트 차례) 뒤 범위 조각(고른 차례), (시트 이름, 창)마다."""
    wholes = [(s["name"], s["whole"]) for s in plan["sheets"] if s["grid"] and s.get("whole")]
    return wholes + [(w["sheet"], w) for w in plan.get("slices") or []]


def partial_count(plan: dict, windows: list[tuple[str, dict]]) -> int:
    """앞 행만 받은 창의 수 — 구조 한 장은 앞 행만 받는 것이 그 부름의 꼴이라 0 이다."""
    if plan["mode"] == "Outline":
        return 0
    return sum(1 for _, w in windows if w["take"] < w["rows"])


def lead_lines(plan: dict, partial: int) -> list[str]:
    """목차 밑 안내 — 구조 한 장이면 앞 행의 안내, 다 못 읽은 창이 있으면 그 안내, 아니면 없다."""
    if plan["mode"] == "Outline":
        return ["", OUTLINE_NOTE.format(plan["outline_rows"])]
    if partial:
        return ["", PARTIAL_NOTE.format(partial, plan["max_cells"])]
    return []


def window_head(name: str, window: dict) -> list[str]:
    """창 하나의 머리 「### 시트: 이름」 — 조각이면 「 · 범위 주소」, 앞 행만이면 그 수와 전체 행 수를 단다."""
    where = SLICE_WHERE.format(window["range"]) if window["range"] else ""
    note = PART_NOTE.format(window["take"], window["rows"]) if window["take"] < window["rows"] else ""
    return ["", PART_HEAD + SHEET_HEAD.format(name) + where + note]


def hidden_cols_lines(ws, window: dict) -> list[str]:
    """창 안의 숨긴 열을 이르는 한 줄 — 열 글자와 표의 몇 째 칸인가. 없으면 없다."""
    from openpyxl.utils import get_column_letter

    c0 = window["col0"]
    hidden = [(get_column_letter(c), c - c0 + 1) for c in range(c0, c0 + window["cols"])
              if ws.column_dimensions[get_column_letter(c)].hidden]
    return [HIDDEN_COLS_LINE.format(" · ".join(HIDDEN_COL_WORD.format(*col) for col in hidden))] if hidden else []


def row_lines(ws, window: dict) -> list[str]:
    """창의 받은 행마다 칸을 그 칸 서식으로 쓴 표 줄(숨긴 행은 꼬리표) — 잇단 같은 줄은 한 줄과 그 수로 접는다. 수식을 시트 끝까지 끌어 둔
    열은 빈 자료 줄마다 같은 값을 내, 접지 않으면 그 꼬리가 글의 대부분이 된다."""
    r0, c0 = window["row0"], window["col0"]
    lines, prev, repeat = [], None, 0
    for r in range(r0, r0 + window["take"]):
        cells = [cell_text(cell.value, cell.number_format) for cell in (ws.cell(row=r, column=c) for c in range(c0, c0 + window["cols"]))]
        row = "| " + " | ".join(cells) + " |" + (HIDDEN_ROW_TAG if ws.row_dimensions[r].hidden else "")
        if row == prev:
            repeat += 1
            continue
        if repeat:
            lines.append(REPEAT_NOTE.format(repeat))
            repeat = 0
        lines.append(row)
        prev = row
    return lines + ([REPEAT_NOTE.format(repeat)] if repeat else [])


def note_lines(ws, window: dict) -> list[str]:
    """창의 받은 행 안 칸 메모마다 한 줄 「메모 — 칸: 글」."""
    r0, c0 = window["row0"], window["col0"]
    cells = (ws.cell(row=r, column=c) for r in range(r0, r0 + window["take"]) for c in range(c0, c0 + window["cols"]))
    return [NOTE_LINE.format(cell.coordinate, re.sub(r"\r\n|\r|\n", CELL_BREAK, cell.comment.text.strip())) for cell in cells if cell.comment is not None]


def window_lines(ws, name: str, window: dict) -> list[str]:
    """창 하나의 글 — 머리 · 숨긴 열 줄 · 표 줄 · 메모 줄의 차례로 잇는다."""
    return window_head(name, window) + hidden_cols_lines(ws, window) + row_lines(ws, window) + note_lines(ws, window)


def sheet_text(xlsx: Path, plan: dict) -> tuple[str, dict]:
    """벗긴 통합 문서의 읽을 글을 엮는다 — 「## 목차」 표 → 목차 밑 안내 → 받을 차례(read_order)대로 창마다의 글. 내는 것: (글,
    {"sheets", "partial"})."""
    from openpyxl import load_workbook

    windows = [(name, w) for name, w in read_order(plan) if w["take"]]
    partial = partial_count(plan, read_order(plan))
    lines = outline_lines(plan, outline_head()) + lead_lines(plan, partial)
    if windows:
        wb = load_workbook(xlsx, data_only=True)
        for name, window in windows:
            lines += window_lines(wb[name], name, window)
    return "\n".join(lines) + "\n", {"sheets": len(plan["sheets"]), "partial": partial}
