"""벗기는 손의 글 짓기 — 벗긴 평문 파일에서 부르는 쪽이 받는 읽을 글(``.md``)을 짓는다.

코드를 못 돌리는 부르는 쪽(사람 없는 아침 보고 · 문서함 ``read`` · DRM 길잡이)은 감긴 문서의 글을 이 손을 거쳐서만 받는다 — 그 글을
평문 파일 곁에서 함께 낸다. 워드 · PDF 는 공식 안내의 명령(``pandoc -t markdown``) 그대로, 엑셀은 openpyxl 로 읽어 칸에 저장된 서식으로
되살린 표 줄이다 — 날값을 그대로 내는 파서는 ``87.5%`` 를 ``0.875`` 로, ``1.2345E-05`` 를 ``0.000012`` 로 바꾼다.

부르는 꼴 — 짓는 손(``plain_build.py``)이 지은 뒤 같은 프로세스에서 부른다(파이썬을 한 판에 한 번 띄운다)::

    word_text([(쪽 번호 | None, 벗긴 .docx), …]) -> 글
    sheet_text(벗긴 .xlsx, 창 계획) -> (글, {"sheets": 시트 수, "partial": 다 못 읽은 수})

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


def word_text(parts: list[tuple[int | None, Path]]) -> str:
    """벗긴 워드 패키지들의 글 — 쪽 고름이면 쪽마다 「### 쪽 N」 머리와 그 쪽 패키지의 글, 아니면 패키지 하나의 글."""
    out = []
    for page, docx in parts:
        if page is not None:
            out.append(f"{PART_HEAD}쪽 {page}\n")
        out.append(pandoc_text(docx).rstrip("\n") + "\n")
    return "".join(out)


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
