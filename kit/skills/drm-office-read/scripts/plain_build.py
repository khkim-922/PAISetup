"""앱에서 받은 것으로 감기지 않은 .docx · .xlsx 를 짓는다 — 엑셀의 수식 · 셈한 값 · 서식 · 병합 · 메모 · 숨김 · 이름 가운데 무엇을 싣고, 어떤 수식을 값으로만 두나가 여기서 정해지며, 그 파일에서 읽을 글을 짓는 것은
`plain_text` 가 한다. 바깥은 받은 일감 파일과 낼 파일뿐이고 앱 · 망에는 안 닿는다.

부르는 꼴::

    python -X utf8 plain_build.py docx <Flat OPC 파일> <낼 .docx> [<Flat OPC 파일> <낼 .docx> …] [--text <낼 .md> [--pages 2,3]
                                       [--tables 3,7] [--table-pages 1,1,4]]
    python -X utf8 plain_build.py xlsx <칸 JSON 파일> <낼 .xlsx> [--text <낼 .md>]
    python -X utf8 plain_build.py tables <놓인 .docx> [<놓인 .docx> …] --text <낼 .md> --tables 3,7 [--pages 2,3]
                                         [--table-pages 1,1,4 | --pages-from <앞서 지은 읽을 글>]

내는 것 — 낼 파일마다 하나(``<낼 파일>.part`` 에 다 쓴 뒤 이름을 바꾼다 — 반쯤 쓴 파일이 놓인 재료로 읽히지 않게). ``--text`` 를 주면 지은
파일에서 읽을 글(``plain_text.py``)도 그 자리에 짓는다 — 워드는 쪽 고름(``--pages`` — 낼 파일 차례대로 그 쪽 번호)이면 쪽마다 머리를 달고,
겉 표마다의 쪽(``--table-pages`` — 워드가 센 것 · 통째 판)을 표 목록에 싣고, 표 고름(``--tables``)이면 읽을 글 대신 고른 표의 글을 짓고,
표준 출력에 한 줄 JSON(``{"tables", …}``)을 낸다. ``tables`` 는 짓지 않고 앞서 놓인 평문 ``.docx`` 에서 고른 표의 글만 짓는다(앱이 안 든다) —
표의 쪽은 앞서 지은 읽을 글의 표 목록(``--pages-from`` — 없거나 못 읽으면 「?」)에서 잇는다.
엑셀은 칸 JSON 의 ``plan``(창 계획)으로 짓고 표준 출력에 한 줄 JSON(``{"sheets", "partial", "built"}``)을 낸다. 종료 값 0 지었다 · 1 못 지었다(까닭
한 줄을 오류 흐름 끝 줄에) · 2 부르는 꼴이 틀렸다. 앱에 닿는 일(COM · 클립보드)은 PowerShell 조각(``strip.ps1``)이 들고, 이 손은 바깥이
파일과 pandoc 뿐이다. 파이썬을 한 판에 한 번 띄우려고 글도 이 프로세스에서 짓는다. ``-I`` 없이 부른다 — 설치기가 사용자 자리(``--user``)에
깐 openpyxl 을 ``-I`` 는 버린다.

``docx`` — 되감기는 곁의 ``flat_opc.py`` 가 한다(씨앗 ``seeds/office/flat_opc.py`` 의 빌린 사본 — 고침은 씨앗에서 받는다). 이 손은 그
실패(``FlatOpcFailed``)를 ``BuildFailed`` 로 싸기만 한다.

``xlsx`` — 칸 JSON 의 꼴(``strip.ps1`` 의 ``Get-PlainSheet`` 가 짓는다)::

    {"sheets": [{"name", "state": "visible|hidden|veryHidden",
                 "blocks": [{"origin": [행, 열], "formulas": [[…]], "values": [[…]], "xml": Value(11) 글}],
                 "comments": [{"row", "col", "text", "author"}], "filter": A1 주소 | null}],
     "names": [{"name", "refers_to", "sheet": 시트 이름 | null}], "date1904": 날짜의 기준이 1904 인가, "plan": 창 계획(plain_text.py)}

덩이(``blocks``)는 시트에서 받은 창 하나다 — 큰 시트의 앞 행 · 고른 범위만 받는 판이 있어 A1 에서 안 시작할 수 있고, 덩이 안의 자리는 다
``origin`` 기준이다(``Value(11)`` 의 칸 자리는 받은 범위의 첫 칸 기준이다). 수식은 ``formulas`` 격자(``Range.Formula`` — 다른 시트를
가리키는 수식도 글자 그대로 온다)에서, 값은 ``values``(``Value2``)에서, 병합 · 숨긴 행과 열 · 칸 서식 · 배열 수식의 자리 · 수식 칸 값의
꼴은 ``xml``(``Range.Value(11)`` — SpreadsheetML 2003)에서 받는다. 그 덩이는 곁의 ``xl_xmlss.py`` 가 푼다(씨앗
``seeds/office/xl_xmlss.py`` 의 빌린 사본 — 내장 서식의 이름도 거기서 코드로 바뀐다). openpyxl 은 수식과 값을 함께 못 쓰므로, 지은 시트 XML 의
수식 칸 ``<v>`` 에 엑셀이 셈한 값을 끼운다. 파일에 못 싣는 수식(``file_formula``)은 그 칸에 값만 두고 수식 글을 맨 뒤 시트
「값만 실은 수식」에 적는다 — 그런 수식이 없으면 그 시트도 없다. 칸 · 메모의 글에 든 제어 글자(다른 프로그램에서 붙여 넣은 칸에 남는 세로 탭 따위)는 걷고 싣는다 —
XML 이 못 싣는 글자라, 안 걷으면 그 칸 하나에 통합 문서 전부를 못 짓는다.
"""
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import flat_opc                                   # 곁의 워드 Flat OPC 되감기 — 씨앗의 빌린 사본(같은 폴더라 이름으로 싣는다)
import xl_xmlss                                   # 곁의 엑셀 Value(11) 풀기 — 씨앗의 빌린 사본
import plain_text                                 # 곁의 글 짓는 손 — 스크립트 폴더가 sys.path 첫 자리다(-I 없이 부른다)

PART_SUFFIX = ".part"


class BuildFailed(Exception):
    """짓기가 진 까닭 한 줄 — 부르는 쪽이 실패 줄에 그대로 싣는다."""


def write_atomic(out: Path, data: bytes) -> None:
    """``<낼 파일>.part`` 에 다 쓴 뒤 이름을 바꾼다 — 부르는 쪽은 낼 파일이 있나로 지었나를 가른다."""
    part = out.with_name(out.name + PART_SUFFIX)
    part.write_bytes(data)
    os.replace(part, out)


# ── docx — 워드 Flat OPC 되감기(씨앗의 사본 ``flat_opc.py``) ──────────────────────────────────────────

def flat_opc_to_docx(xml):
    """Flat OPC 글자 → ``.docx``(zip) 바이트 — 곁의 ``flat_opc`` 가 되감고, 진 까닭은 ``BuildFailed`` 로 싸 그대로 넘긴다."""
    try:
        return flat_opc.flat_opc_to_docx(xml)
    except flat_opc.FlatOpcFailed as exc:
        raise BuildFailed(str(exc)) from None


def build_docx(src: Path, out: Path) -> None:
    write_atomic(out, flat_opc_to_docx(src.read_text(encoding="utf-8-sig")))


# ── xlsx — 엑셀 칸 JSON 짓기 ──────────────────────────────────────────────────────────────────────

MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
# XML 이 못 싣는 글자 — 엑셀 칸에는 들 수 있다
NO_XML_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
# 지은 시트 XML 의 수식 칸 — 값 자리가 빈 꼴(openpyxl 은 lxml 이 있으면 ``<v></v>`` · 없으면 ``<v />`` 로 쓴다).
# ⚠ 글자 묶음은 ``[^<]*`` 로 쓴다 — ``.*?`` 는 수만 행에서 되짚기로 몇십 분을 돈다
FORMULA_CELL = re.compile(r'<c r="([A-Z]+[0-9]+)"([^>]*)><f([^>]*)>([^<]*)</f><v ?(?:/>|></v>)</c>')
SHEET_STATES = ("visible", "hidden", "veryHidden")
# 수식 · 이름이 가리키는 시트 — 「'시트 이름'!」 · 「시트!」
SHEET_REF = re.compile(r"""(?:'((?:[^']|'')+)'|([^\s'!=(),:;+\-*/&^<>{}\[\]"]+))!""")
# 새 함수의 파일 꼴 머리 — 엑셀은 화면에 안 보이지만 파일에는 이 머리를 단다
NEW_FUNCTION_PREFIX = "_xlfn."
VALUE_ONLY_SHEET = "값만 실은 수식"           # 같은 이름의 시트가 이미 있으면 openpyxl 이 뒤에 숫자를 단다


def xml_safe(value):
    """글이면 XML 이 못 싣는 제어 글자를 걷은 글, 글이 아니면 그대로."""
    return NO_XML_CHARS.sub("", value) if isinstance(value, str) else value


def is_formula(text) -> bool:
    """``formulas`` 격자의 칸 하나가 수식인가 — ``=`` 로 시작하는 두 글자 넘는 글(값 칸은 그 값의 글이 온다)."""
    return isinstance(text, str) and len(text) > 1 and text.startswith("=")


def file_formula(text: str) -> str | None:
    """엑셀이 화면 꼴로 준 수식(``Range.Formula``)을 파일 꼴로 — 대괄호가 든 수식(표 참조 ``Table1[@Qty]`` · 다른 통합 문서 참조
    ``[B.xlsx]S!A1``)은 None 이다: 파일 꼴은 표 정의 · 바깥 연결 파트를 따로 들어, 글만 실으면 엑셀이 고칠 파일로 열고 다시 셈하면 값이
    깨진다 — 그 칸은 셈한 값만 싣는다. openpyxl 이 모르는 함수(2010 뒤의 새 함수 — XLOOKUP · CONCAT …)에는 파일 꼴의 머리 ``_xlfn.`` 을
    단다 — 안 달면 다시 셈할 때 「#NAME?」 이다. openpyxl 이 못 푸는 수식(넘친 범위 ``A1#`` 따위)도 None 이다 — 셈한 값만 싣는다."""
    if "[" in text:
        return None
    from openpyxl.formula.tokenizer import Tokenizer, TokenizerError
    from openpyxl.utils import FORMULAE

    try:
        tokens = Tokenizer(text)
    except TokenizerError:
        return None
    for item in tokens.items:
        if item.type == "FUNC" and item.subtype == "OPEN":
            start, colon, name = item.value[:-1].rpartition(":")      # 「A1:INDEX(」 는 한 덩이로 온다 — 함수 이름은 끝 조각이다
            if name.upper() not in FORMULAE and not name.startswith("_xl"):
                item.value = f"{start}{colon}{NEW_FUNCTION_PREFIX}{name}("
    return tokens.render()


def put_block(ws, block: dict) -> tuple[dict, dict, dict]:
    """칸 JSON 의 덩이 하나를 시트의 그 자리(``origin``)에 싣고 (수식 칸마다 엑셀이 셈한 값과 오류 칸인가 {칸 주소: (값, 오류 칸인가)}, 덩이의
    병합 · 숨김 · 배열 수식 자리, 값만 실은 수식 {(열, 행): 수식 글})을 낸다. 수식은 ``=`` 로 시작하는 ``formulas`` 칸이다. 배열 수식은 왼쪽 위 칸에 자리째 싣고, 그 자리의 나머지
    칸은 값만 싣는다(엑셀도 그렇다). 글 칸은 글로 못 박는다 — openpyxl 은 오류 이름을 닮은 글(``#N/A``)을 오류로 바꾸는데, Value(11) 가
    오류라 한 칸만 오류다."""
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.formula import ArrayFormula

    r0, c0 = block.get("origin") or (1, 1)
    shape = xl_xmlss.read_sheet_xml(block.get("xml") or "", (r0, c0))
    formulas, values = block.get("formulas") or [], block.get("values") or []
    array_rest = set()
    for top, ((r1, c1), (r2, c2)) in shape["arrays"].items():
        array_rest.update((r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1) if (r, c) != top)
    cached, value_only = {}, {}
    for i, row in enumerate(values):
        for k, value in enumerate(row):
            r, c = r0 + i, c0 + k
            value = xml_safe(value)
            shown = xml_safe(formulas[i][k]) if i < len(formulas) and k < len(formulas[i]) else None
            live = is_formula(shown) and (r, c) not in array_rest
            formula = file_formula(shown) if live else None
            if live and not formula:
                value_only[(c, r)] = shown
            error = (r, c) in shape["errors"]
            cell = ws.cell(row=r, column=c)
            if formula:
                if (r, c) in shape["arrays"]:
                    (r1, c1), (r2, c2) = shape["arrays"][(r, c)]
                    cell.value = ArrayFormula(f"{get_column_letter(c1)}{r1}:{get_column_letter(c2)}{r2}", formula)
                else:
                    cell.value = formula
                cached[cell.coordinate] = (value, error)
            elif value is not None:
                cell.value = value
                if isinstance(value, str) and not error:
                    cell.data_type = "s"
            if (r, c) in shape["formats"]:
                cell.number_format = shape["formats"][(r, c)]
    return cached, shape, value_only


def build_sheet(wb, sheet: dict):
    """칸 JSON 의 시트 하나를 짓는 걸음을 엮는다 — 덩이마다 싣기(``put_block``) → 칸 밖의 것 달기(``finish_sheet``). 내는 것: (시트, 그 시트의
    수식 칸마다 엑셀이 셈한 값과 오류 칸인가 — ``<v>`` 에 끼울 것, 값만 실은 수식)."""
    ws = wb.create_sheet(sheet["name"])
    cached, value_only, shapes = {}, {}, []
    for block in sheet.get("blocks") or []:
        got, shape, dropped = put_block(ws, block)
        cached.update(got)
        value_only.update(dropped)
        shapes.append(shape)
    finish_sheet(ws, sheet, shapes)
    return ws, cached, value_only


def list_value_only(wb, by_sheet: dict) -> None:
    """값만 실은 수식을 맨 뒤 시트에 적는다 — 그 칸은 사람이 친 수와 안 갈려, 어디가 무엇으로 셈한 값인지 여기서 본다. 수식은 글로 못 박는다
    (셈하는 수식으로 실으면 엑셀이 고칠 파일로 연다). 한 열에 잇달아 선 같은 수식은 한 줄로 묶는다 — 표의 열은 줄마다 같은 글이다."""
    from openpyxl.utils import get_column_letter

    runs = []                                     # [시트, 열, 첫 행, 끝 행, 수식 글]
    for name, cells in by_sheet.items():
        for (c, r), text in sorted(cells.items()):
            if runs and runs[-1][:2] == [name, c] and runs[-1][3] == r - 1 and runs[-1][4] == text:
                runs[-1][3] = r
            else:
                runs.append([name, c, r, r, text])
    if not runs:
        return
    ws = wb.create_sheet(VALUE_ONLY_SHEET)
    ws.append(["시트", "칸", "수식"])
    for row, (name, c, first, last, text) in enumerate(runs, 2):
        at = get_column_letter(c)
        for col, said in enumerate((name, f"{at}{first}" + (f":{at}{last}" if last > first else ""), text), 1):
            cell = ws.cell(row=row, column=col, value=said)
            cell.data_type = "s"


def lone_merges(merges) -> list[tuple]:
    """겹치지 않는 병합만 — 큰 것부터 받고 받은 것과 겹치는 것은 버린다. 겹치게 고른 범위의 덩이는 범위 첫 칸에서 잘린 병합을 낼 수 있고,
    겹친 병합이 든 파일은 엑셀이 고칠 파일로 연다."""
    kept = []
    for m in sorted(set(merges), key=lambda m: (-(m[2] - m[0] + 1) * (m[3] - m[1] + 1), m)):
        if not any(m[0] <= k[2] and k[0] <= m[2] and m[1] <= k[3] and k[1] <= m[3] for k in kept):
            kept.append(m)
    return kept


def finish_sheet(ws, sheet: dict, shapes: list[dict]) -> None:
    """시트에 칸 밖의 것을 단다 — 메모 · 병합(``lone_merges``) · 숨긴 행과 열(덩이들의 것을 모아) · 자동 필터 · 시트 숨김."""
    from openpyxl.comments import Comment
    from openpyxl.utils import get_column_letter

    for item in sheet.get("comments") or []:
        ws.cell(row=item["row"], column=item["col"]).comment = Comment(xml_safe(item.get("text") or ""), xml_safe(item.get("author") or ""))
    for r1, c1, r2, c2 in lone_merges(m for shape in shapes for m in shape["merges"]):
        ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
    for r in sorted(set().union(*(shape["hidden_rows"] for shape in shapes))):
        ws.row_dimensions[r].hidden = True
    for c in sorted(set().union(*(shape["hidden_cols"] for shape in shapes))):
        ws.column_dimensions[get_column_letter(c)].hidden = True
    if sheet.get("filter"):
        ws.auto_filter.ref = sheet["filter"]
    ws.sheet_state = sheet.get("state") if sheet.get("state") in SHEET_STATES else "visible"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _cached_v(value, error):
    """수식 칸의 셈한 값과 오류 칸인가 → (꼴 속성, ``<v>`` 글) — 수는 꼴 없이, 참거짓 ``b``, 오류 ``e``(Value(11) 가 오류라 할 때), 그 밖의 글 ``str``.
    값이 없으면 None(빈 ``<v>`` 를 둔다)."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "b", "1" if value else "0"
    if isinstance(value, (int, float)):
        return "", repr(value)
    return ("e" if error else "str"), _escape(str(value))


def _sheet_parts(src: zipfile.ZipFile) -> dict:
    """지은 통합 문서의 시트 파트 이름 → 시트 이름 — ``xl/workbook.xml`` 과 그 관계 파일로 찾는다."""
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(src.read("xl/_rels/workbook.xml.rels"))}
    parts = {}
    for sheet in ET.fromstring(src.read("xl/workbook.xml")).iter(f"{MAIN_NS}sheet"):
        target = rels[sheet.get(f"{REL_NS}id")].lstrip("/")
        parts[target if target.startswith("xl/") else "xl/" + target] = sheet.get("name")
    return parts


def put_cached_values(raw: bytes, cached_by_sheet: dict) -> bytes:
    """지은 통합 문서의 시트 XML 마다 수식 칸의 빈 ``<v>`` 에 엑셀이 셈한 값을 끼운다 — openpyxl 은 수식과 값을 함께 못 쓴다."""
    src = zipfile.ZipFile(io.BytesIO(raw))
    parts = _sheet_parts(src)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            cached = cached_by_sheet.get(parts.get(info.filename))
            if cached:
                def fill(m, cached=cached):
                    got = _cached_v(*cached.get(m.group(1), (None, False)))
                    if got is None:
                        return m.group(0)
                    kind, text = got
                    attrs = re.sub(r'\st="[^"]*"', "", m.group(2)) + (f' t="{kind}"' if kind else "")
                    return f'<c r="{m.group(1)}"{attrs}><f{m.group(3)}>{m.group(4)}</f><v>{text}</v></c>'
                data = FORMULA_CELL.sub(fill, data.decode("utf-8")).encode("utf-8")
            dst.writestr(info, data)
    return out.getvalue()


def keep_one_visible(wb) -> None:
    """보이는 시트가 하나도 없으면 첫 시트를 보이게 한다 — 통합 문서는 보이는 시트가 하나는 있어야 열린다(숨긴 시트만 골라 벗긴 판)."""
    if all(ws.sheet_state != "visible" for ws in wb.worksheets):
        wb.worksheets[0].sheet_state = "visible"


def add_names(wb, sheets: dict, names: list) -> None:
    """정의된 이름을 통합 문서 · 그 시트에 싣는다 — 안 벗긴 시트 · 다른 통합 문서를 가리키는 이름은 안 싣는다: 없는 시트를 가리키는 이름은
    엑셀이 고칠 파일로 연다."""
    from openpyxl.workbook.defined_name import DefinedName

    for item in names:
        holder = sheets.get(item.get("sheet")) if item.get("sheet") else wb
        ref = item["refers_to"].lstrip("=")
        pointed = {(quoted or bare).replace("''", "'") for quoted, bare in SHEET_REF.findall(ref)}
        if holder is not None and "[" not in ref and pointed <= set(sheets):
            holder.defined_names[item["name"]] = DefinedName(item["name"], attr_text=ref)


def read_work(src: Path) -> dict:
    """칸 JSON 일감 파일을 푼다."""
    return json.loads(src.read_text(encoding="utf-8-sig"))


def build_xlsx(shape: dict, out: Path, *, need_grid: bool = True) -> bool:
    """풀린 칸 JSON 으로 평문 통합 문서를 짓는다 — 칸 시트가 하나도 없으면(차트 시트만 고른 판) ``need_grid`` 면 ``BuildFailed``, 아니면 안
    짓는다(읽을 글 · 구조 한 장은 목차만으로 선다). 내는 것: 지었나."""
    try:
        from openpyxl import Workbook
        from openpyxl.utils.datetime import CALENDAR_MAC_1904
    except ImportError:
        raise BuildFailed("openpyxl 이 없다 — python -m pip install openpyxl") from None
    wb = Workbook()
    wb.remove(wb.active)
    if shape.get("date1904"):
        wb.epoch = CALENDAR_MAC_1904              # 날짜 칸은 일련번호로 온다 — 기준을 안 옮기면 네 해 하루 이르게 읽힌다
    cached_by_sheet, value_only, sheets = {}, {}, {}
    for sheet in shape.get("sheets") or []:
        ws, cached, dropped = build_sheet(wb, sheet)
        cached_by_sheet[ws.title], value_only[ws.title], sheets[ws.title] = cached, dropped, ws
    if not wb.worksheets:
        if not need_grid:
            return False
        raise BuildFailed("칸 시트가 하나도 없다 — 차트 시트뿐인 통합 문서는 그림으로 뜬다(capture_pages.ps1)")
    keep_one_visible(wb)
    add_names(wb, sheets, shape.get("names") or [])
    list_value_only(wb, value_only)
    buf = io.BytesIO()
    wb.save(buf)
    write_atomic(out, put_cached_values(buf.getvalue(), cached_by_sheet))
    return True


def write_word_text(md: Path, outs: list[Path], pages: list[int], tables: list[int], table_pages: list[int]) -> None:
    """워드 패키지들의 읽을 글을 쓰고 그 셈(``{"tables", …}``)을 표준 출력에 한 줄 JSON 으로 낸다 — 쪽 고름이면 낼 파일 차례대로 그 쪽
    번호의 머리를 단다. 표 고름(``tables``)이면 읽을 글 대신 고른 표의 글이다(``plain_text.picked_tables_text``)."""
    parts = list(zip(pages or [None] * len(outs), outs))
    if tables:
        text, summary = plain_text.picked_tables_text(parts, tables, plain_text.OUTLINE_HEAD, table_pages or None)
    else:
        text, summary = plain_text.word_text(parts, table_pages or None)
    write_atomic(md, text.encode("utf-8"))
    print(json.dumps(summary))


def write_sheet_text(md: Path, xlsx: Path, plan: dict, built: bool) -> None:
    """지은 통합 문서의 읽을 글을 쓰고 그 셈(``{"sheets", "partial", "built"}``)을 표준 출력에 한 줄 JSON 으로 낸다."""
    text, summary = plain_text.sheet_text(xlsx, plan)
    write_atomic(md, text.encode("utf-8"))
    print(json.dumps({**summary, "built": built}))


KINDS = ("docx", "xlsx", "tables")
USAGE = ("부르는 꼴: plain_build.py docx <들 것> <낼 것> [<들 것> <낼 것> …] [--text <낼 .md> [--pages 2,3] [--tables 3,7] "
         "[--table-pages 1,1,4]] · plain_build.py xlsx <들 것> <낼 것> [--text <낼 .md>] · "
         "plain_build.py tables <놓인 .docx> [<놓인 .docx> …] --text <낼 .md> --tables 3,7 [--pages 2,3] [--table-pages 1,1,4 | "
         "--pages-from <앞서 지은 읽을 글>]")
NUMBER_OPTIONS = ("--pages", "--tables", "--table-pages")


def take_numbers(rest: list, name: str) -> tuple[list[int], list]:
    """``rest`` 에서 「<이름> 1,2,3」 을 빼 번호 열과 남은 인자를 낸다 — 없으면 빈 열."""
    if name not in rest:
        return [], rest
    at = rest.index(name)
    return [int(p) for p in rest[at + 1].split(",") if p], rest[:at] + rest[at + 2:]


def parse_args(argv):
    """부르는 꼴을 푼다 → (갈래, [(들 것, 낼 것)] — ``tables`` 는 [(놓인 것, 놓인 것)], 글 파일 | None, {쪽 · 표 · 표 쪽 번호들},
    표 목록을 든 글 ``--pages-from`` | None). 파일은 안 읽는다. 틀리면 ``ValueError``."""
    kind, rest, md, listed = (argv[0] if argv else ""), list(argv[1:]), None, None
    if "--text" in rest:
        at = rest.index("--text")
        md, rest = Path(rest[at + 1]), rest[:at] + rest[at + 2:]
    if "--pages-from" in rest:
        at = rest.index("--pages-from")
        listed, rest = Path(rest[at + 1]), rest[:at] + rest[at + 2:]
    numbers = {}
    for name in NUMBER_OPTIONS:
        numbers[name], rest = take_numbers(rest, name)
    pages = numbers["--pages"]
    if kind == "tables":
        pairs = [(Path(p), Path(p)) for p in rest]
        bad = not pairs or md is None or not numbers["--tables"]
    else:
        pairs = [(Path(rest[i]), Path(rest[i + 1])) for i in range(0, len(rest) - 1, 2)]
        bad = not pairs or len(rest) % 2 or (kind == "xlsx" and (len(pairs) != 1 or any(numbers.values())))
    if kind not in KINDS or bad or (pages and len(pages) != len(pairs)) or (listed and kind != "tables"):
        raise ValueError(kind)
    return kind, pairs, md, numbers, listed


def listed_table_pages(listed: Path | None) -> list[int]:
    """표 쪽 번호(``--table-pages``)를 안 준 ``tables`` 판이 표 목록을 든 글(``--pages-from``)에서 잇는 표마다의 쪽 — 글이 없거나 못 읽으면 빈 것."""
    if listed is None:
        return []
    try:
        return plain_text.listed_pages(listed.read_text(encoding="utf-8-sig")) or []
    except (OSError, UnicodeDecodeError):
        return []


def main(argv) -> int:
    try:
        kind, pairs, md, numbers, listed = parse_args(argv)
        numbers["--table-pages"] = numbers["--table-pages"] or listed_table_pages(listed)
    except (ValueError, IndexError):
        print(USAGE, file=sys.stderr)
        return 2
    try:
        if kind in ("docx", "tables"):
            if kind == "docx":
                for src, out in pairs:
                    build_docx(src, out)
            if md is not None:
                write_word_text(md, [out for _, out in pairs], numbers["--pages"], numbers["--tables"], numbers["--table-pages"])
        else:
            (src, out), = pairs
            shape = read_work(src)
            built = build_xlsx(shape, out, need_grid=md is None)
            if md is not None:
                write_sheet_text(md, out, shape["plan"], built)
    except (BuildFailed, plain_text.TextFailed) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:                      # 짓기의 어느 걸음에서 진 것이든 까닭 한 줄로 — 부르는 쪽이 실패 줄에 싣는다
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
