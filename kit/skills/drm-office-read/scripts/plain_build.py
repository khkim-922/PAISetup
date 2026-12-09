"""벗기는 손의 짓는 손 — 앱이 메모리로 내준 것(워드 Flat OPC · 엑셀 칸 JSON)을 공식 안내가 읽는 평문 패키지(.docx · .xlsx)로 짓는다.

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

``docx`` — 빌린 규격이다: 아뜰리에 ``app/office_com.py`` 의 ``flat_opc_to_docx`` · ``_zip_opc`` · ``_pkg_children`` · ``_ext_of`` · ``_write``
(커밋 ``676fb7caa9665d0c8e375378f0f5973797a9a8df``). 손으로 따라간다 — 그쪽이 고치면 ``references/SOURCES.md`` 「빌린 자리」의 해시와 함께
옮긴다.

``xlsx`` — 칸 JSON 의 꼴(``strip.ps1`` 의 ``Get-PlainSheet`` 가 짓는다)::

    {"sheets": [{"name", "state": "visible|hidden|veryHidden",
                 "blocks": [{"origin": [행, 열], "formulas": [[…]], "values": [[…]], "xml": Value(11) 글}],
                 "comments": [{"row", "col", "text", "author"}], "filter": A1 주소 | null}],
     "names": [{"name", "refers_to", "sheet": 시트 이름 | null}], "plan": 창 계획(plain_text.py)}

덩이(``blocks``)는 시트에서 받은 창 하나다 — 큰 시트의 앞 행 · 고른 범위만 받는 판이 있어 A1 에서 안 시작할 수 있고, 덩이 안의 자리는 다
``origin`` 기준이다(``Value(11)`` 의 칸 자리는 받은 범위의 첫 칸 기준이다). 수식은 ``formulas`` 격자(``Range.Formula`` — 다른 시트를
가리키는 수식도 글자 그대로 온다)에서, 값은 ``values``(``Value2``)에서, 병합 · 숨긴 행과 열 · 칸 서식 · 배열 수식의 자리 · 수식 칸 값의
꼴은 ``xml``(``Range.Value(11)`` — SpreadsheetML 2003)에서 받는다. 내장 서식의
이름(``Standard`` 따위)은 곁의 값 파일 ``xl_formats.json`` 의 표로 코드로 바꾼다. openpyxl 은 수식과 값을 함께 못 쓰므로, 지은 시트 XML 의
수식 칸 ``<v>`` 에 엑셀이 셈한 값을 끼운다.
"""
import base64
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.dom import minidom

import plain_text                                 # 곁의 글 짓는 손 — 스크립트 폴더가 sys.path 첫 자리다(-I 없이 부른다)

HERE = Path(__file__).resolve().parent
FORMATS_FILE = HERE / "xl_formats.json"
FORMATS_KEY = "named_format"
PART_SUFFIX = ".part"


class BuildFailed(Exception):
    """짓기가 진 까닭 한 줄 — 부르는 쪽이 실패 줄에 그대로 싣는다."""


def write_atomic(out: Path, data: bytes) -> None:
    """``<낼 파일>.part`` 에 다 쓴 뒤 이름을 바꾼다 — 부르는 쪽은 낼 파일이 있나로 지었나를 가른다."""
    part = out.with_name(out.name + PART_SUFFIX)
    part.write_bytes(data)
    os.replace(part, out)


# ── docx — 워드 Flat OPC 되감기(빌린 규격) ──────────────────────────────────────────────────────────

# Flat OPC — 워드가 ``Document.WordOpenXML`` 로 내는 한 장짜리 XML 패키지. 파트마다 이름과 콘텐츠 형식이 붙어 있고 본문은 XML 이면
# ``pkg:xmlData``, 이진이면 ``pkg:binaryData``(base64) 에 든다. zip 으로 되감는 데 필요한 것이 그 셋뿐이다
PKG_NS = "http://schemas.microsoft.com/office/2006/xmlPackage"
# OPC 의 ``[Content_Types].xml`` 이름공간 — Flat OPC 에는 그 파일이 없어 파트마다 붙은 형식으로 세운다
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
# 되감은 패키지가 워드 문서인가를 가르는 자리 — 규격이 정한 본문 파트 이름
MAIN_PART = "word/document.xml"
# zip 항목에 박는 고정 시각 — 같은 입력이 늘 같은 바이트를 낸다(Flat OPC 는 파트 시각을 안 싣는다)
ZIP_EPOCH = (2026, 1, 1, 0, 0, 0)


def _pkg_children(node, local):
    """``pkg:`` 이름공간의 바로 아래 자식만 — 깊이 훑으면 본문 속 같은 이름을 주울 수 있다."""
    return [n for n in node.childNodes
            if n.nodeType == n.ELEMENT_NODE and n.namespaceURI == PKG_NS and n.localName == local]


def _ext_of(name):
    """파트 이름의 확장자(소문자) — 없으면 빈 글자. ``[Content_Types].xml`` 의 Default 가 이걸로 선다."""
    tail = name.rsplit("/", 1)[-1]
    return tail.rsplit(".", 1)[-1].lower() if "." in tail else ""


def _write(z, name, data):
    """zip 항목 하나 — 시각은 ``ZIP_EPOCH`` 고정이라 산출이 입력에만 달린다."""
    info = zipfile.ZipInfo(name, date_time=ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, data)


def _zip_opc(parts):
    """(이름, 콘텐츠 형식, 바이트) 목록 → OPC zip 바이트 — 확장자마다 ``Default`` 하나(가장 많은 형식 · 같은 수면 먼저 나온 것), 그와
    다른 파트만 ``Override``. ``[Content_Types].xml`` 을 첫 항목으로 둔다."""
    counts = {}
    for name, ctype, _data in parts:
        ext = _ext_of(name)
        if ext:
            counts.setdefault(ext, {})
            counts[ext][ctype] = counts[ext].get(ctype, 0) + 1
    default = {ext: sorted(by.items(), key=lambda kv: -kv[1])[0][0] for ext, by in counts.items()}
    types = [XML_DECL, f'<Types xmlns="{CT_NS}">']
    types += [f'<Default Extension="{ext}" ContentType="{ct}"/>' for ext, ct in default.items()]
    types += [f'<Override PartName="/{name}" ContentType="{ctype}"/>'
              for name, ctype, _data in parts if default.get(_ext_of(name)) != ctype]
    types.append("</Types>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        _write(z, "[Content_Types].xml", "".join(types).encode("utf-8"))
        for name, _ctype, data in parts:
            _write(z, name, data)
    return buf.getvalue()


def flat_opc_to_docx(xml):
    """Flat OPC 글자 → ``.docx``(zip) 바이트. 꼴이 아니거나 본문 파트가 없으면 ``BuildFailed``.

    ⚠ ``minidom`` 이라야 한다 — 접두사를 글자 그대로 지킨다. ``ElementTree`` 는 접두사를 버리고 ``ns0:`` 로 다시 짓는데, OOXML 은 속성 값
    안에 접두사를 글자로 적는다(``mc:Ignorable="w14 wp14"``). 다시 지은 접두사 아래서 그 값들은 없는 이름공간을 가리킨다.
    """
    text = (xml or "").lstrip("\N{ZERO WIDTH NO-BREAK SPACE} \t\r\n")
    if not text.startswith("<"):
        raise BuildFailed("Flat OPC 가 아니다 — `<` 로 안 연다")
    try:
        dom = minidom.parseString(text.encode("utf-8"))
    except Exception as exc:
        raise BuildFailed(f"Flat OPC 를 못 읽었다: {exc}") from None
    pkg = dom.documentElement
    if pkg.namespaceURI != PKG_NS or pkg.localName != "package":
        raise BuildFailed(f"Flat OPC 가 아니다 — 뿌리가 {pkg.tagName!r} 이다")
    # 뿌리에만 적힌 이름공간 선언은 파트 뿌리로 옮겨 붙인다 — 없는 것만(안 쓰는 선언은 무해하다)
    inherited = [(a.name, a.value) for a in pkg.attributes.values() if a.name == "xmlns" or a.name.startswith("xmlns:")]
    parts = []
    for part in _pkg_children(pkg, "part"):
        name = part.getAttributeNS(PKG_NS, "name").lstrip("/")
        ctype = part.getAttributeNS(PKG_NS, "contentType")
        if not name:
            continue
        data = None
        for node in _pkg_children(part, "xmlData"):
            roots = [n for n in node.childNodes if n.nodeType == n.ELEMENT_NODE]
            if not roots:
                continue
            for qname, value in inherited:
                if not roots[0].hasAttribute(qname):
                    roots[0].setAttribute(qname, value)
            data = (XML_DECL + roots[0].toxml()).encode("utf-8")
        for node in _pkg_children(part, "binaryData"):
            data = base64.b64decode("".join(n.data for n in node.childNodes if n.nodeType in (n.TEXT_NODE, n.CDATA_SECTION_NODE)))
        if data is not None:
            parts.append((name, ctype, data))
    if not any(name == MAIN_PART for name, _c, _d in parts):
        raise BuildFailed(f"되감은 패키지에 `{MAIN_PART}` 이 없다 — 파트 {len(parts)}개")
    return _zip_opc(parts)


def build_docx(src: Path, out: Path) -> None:
    write_atomic(out, flat_opc_to_docx(src.read_text(encoding="utf-8-sig")))


# ── xlsx — 엑셀 칸 JSON 짓기 ──────────────────────────────────────────────────────────────────────

SS = "urn:schemas-microsoft-com:office:spreadsheet"
MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
# Value(11) 글에 칸 글의 제어 글자가 문자 참조(&#1; 따위)로 들 수 있다 — XML 1.0 이 못 받는 참조라 읽기 전에 걷는다(쓰는 것은 속성뿐이다)
BAD_CHAR_REF = re.compile(r"&#(?:x0*(?:[0-8bBcCeE]|1[0-9a-fA-F])|0*(?:[0-8]|1[124-9]|2[0-9]|3[01]));")
# 지은 시트 XML 의 수식 칸 — 값 자리가 빈 꼴. ⚠ 글자 묶음은 ``[^<]*`` 로 쓴다 — ``.*?`` 는 수만 행에서 되짚기로 몇십 분을 돈다
FORMULA_CELL = re.compile(r'<c r="([A-Z]+[0-9]+)"([^>]*)><f([^>]*)>([^<]*)</f><v></v></c>')
# 배열 수식 자리(R1C1 · 그 칸 기준)의 한 끝 — 「R」 · 「R[2]」 · 「R5」 와 같은 열 쪽
R1C1_END = re.compile(r"R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?")
SHEET_STATES = ("visible", "hidden", "veryHidden")
GENERAL = ("", "General")
# 수식 · 이름이 가리키는 시트 — 「'시트 이름'!」 · 「시트!」
SHEET_REF = re.compile(r"""(?:'((?:[^']|'')+)'|([^\s'!=(),:;+\-*/&^<>{}\[\]"]+))!""")
# 새 함수의 파일 꼴 머리 — 엑셀은 화면에 안 보이지만 파일에는 이 머리를 단다
NEW_FUNCTION_PREFIX = "_xlfn."


def load_named_formats() -> dict:
    """곁의 값 파일 ``xl_formats.json`` 의 이름 서식 표(Value(11) 가 내장 서식을 이름으로 적는 것 → 대표 코드). 못 읽거나 비면 ``BuildFailed``."""
    try:
        table = json.loads(FORMATS_FILE.read_text(encoding="utf-8"))[FORMATS_KEY]
    except (OSError, ValueError, KeyError) as exc:
        raise BuildFailed(f"이름 서식 표를 못 읽었다({FORMATS_FILE.name}): {exc}") from None
    if not table:
        raise BuildFailed(f"이름 서식 표가 비었다({FORMATS_FILE.name})")
    return table


def _ss(node, name, fallback=None):
    return node.get(f"{{{SS}}}{name}", fallback)


def _num(node, name, fallback):
    try:
        return int(_ss(node, name, fallback))
    except (TypeError, ValueError):
        return fallback


def _r1c1_end(text, row, col):
    """R1C1 끝 하나(그 칸 기준)를 (행, 열)로 — 빈 자리는 같은 행 · 열, 대괄호는 상대, 숫자는 절대다. 꼴이 아니면 None."""
    m = R1C1_END.fullmatch(text)
    if not m:
        return None

    def one(part, here):
        if not part:
            return here
        return here + int(part[1:-1]) if part.startswith("[") else int(part)
    return one(m.group(1), row), one(m.group(2), col)


def read_sheet_xml(xml: str, named: dict, origin=(1, 1)) -> dict:
    """Value(11) 글 하나 → 칸마다의 서식 · 값의 꼴 · 병합 · 배열 수식 자리와 숨긴 행 · 열. 자리는 시트의 (행, 열)이다 — 글 안의 자리는 받은
    범위의 첫 칸(``origin``) 기준이라 그만큼 민다. 행 · 칸의 자리는 ss:Index 가 건너뛴 빈 칸 · 행과 ss:Span 이 이은 빈 행을 세고 가로 병합이
    다음 칸을 민다. 칸에 스타일이 없으면 그 행의 것, 그것도 없으면 그 열의 것이다. 내장 서식의 이름은 ``named`` 로 코드로 바꾼다."""
    got = {"formats": {}, "types": {}, "merges": [], "arrays": {}, "hidden_rows": set(), "hidden_cols": set()}
    if not xml:
        return got
    dr, dc = origin[0] - 1, origin[1] - 1
    root = ET.fromstring(BAD_CHAR_REF.sub("", xml))
    styles = {}
    for style in root.iter(f"{{{SS}}}Style"):
        fmt = style.find(f"{{{SS}}}NumberFormat")
        code = _ss(fmt, "Format", "") if fmt is not None else ""
        styles[_ss(style, "ID")] = named.get(code, code)
    table = root.find(f".//{{{SS}}}Table")
    if table is None:
        return got
    col_style, col_at = {}, 0
    for column in table.findall(f"{{{SS}}}Column"):
        col_at = _num(column, "Index", col_at + 1)
        span = _num(column, "Span", 0)
        for k in range(col_at, col_at + span + 1):
            if _ss(column, "StyleID"):
                col_style[k] = _ss(column, "StyleID")
            if _ss(column, "Hidden") == "1":
                got["hidden_cols"].add(k + dc)
        col_at += span
    row_at, row_span = 0, 0
    for row in table.findall(f"{{{SS}}}Row"):
        row_at = _num(row, "Index", row_at + 1 + row_span)    # 앞 행의 Span 은 그만큼 같은 빈 행이 이어진 것이다
        row_span = _num(row, "Span", 0)
        if _ss(row, "Hidden") == "1":
            got["hidden_rows"].update(range(row_at + dr, row_at + row_span + 1 + dr))
        row_style, col = _ss(row, "StyleID"), 0
        for cell in row.findall(f"{{{SS}}}Cell"):
            col = _num(cell, "Index", col + 1)
            at = (row_at + dr, col + dc)
            code = styles.get(_ss(cell, "StyleID") or row_style or col_style.get(col), "")
            if code not in GENERAL:
                got["formats"][at] = code
            data = cell.find(f"{{{SS}}}Data")
            if data is not None:
                got["types"][at] = _ss(data, "Type", "")
            across, down = _num(cell, "MergeAcross", 0), _num(cell, "MergeDown", 0)
            if across or down:
                got["merges"].append((at[0], at[1], at[0] + down, at[1] + across))
            if _ss(cell, "ArrayRange"):
                ends = [_r1c1_end(t, *at) for t in _ss(cell, "ArrayRange").split(":")]
                if all(ends):
                    got["arrays"][at] = (ends[0], ends[-1])
            col += across
    return got


def is_formula(text) -> bool:
    """``formulas`` 격자의 칸 하나가 수식인가 — ``=`` 로 시작하는 두 글자 넘는 글(값 칸은 그 값의 글이 온다)."""
    return isinstance(text, str) and len(text) > 1 and text.startswith("=")


def file_formula(text: str) -> str | None:
    """엑셀이 화면 꼴로 준 수식(``Range.Formula``)을 파일 꼴로 — 대괄호가 든 수식(표 참조 ``Table1[@Qty]`` · 다른 통합 문서 참조
    ``[B.xlsx]S!A1``)은 None 이다: 파일 꼴은 표 정의 · 바깥 연결 파트를 따로 들어, 글만 실으면 엑셀이 고칠 파일로 열고 다시 셈하면 값이
    깨진다 — 그 칸은 셈한 값만 싣는다. openpyxl 이 모르는 함수(2010 뒤의 새 함수 — XLOOKUP · CONCAT …)에는 파일 꼴의 머리 ``_xlfn.`` 을
    단다 — 안 달면 다시 셈할 때 「#NAME?」 이다."""
    if "[" in text:
        return None
    from openpyxl.formula.tokenizer import Tokenizer
    from openpyxl.utils import FORMULAE

    tokens = Tokenizer(text)
    for item in tokens.items:
        if item.type == "FUNC" and item.subtype == "OPEN":
            name = item.value[:-1]
            if name.upper() not in FORMULAE and not name.startswith("_xl"):
                item.value = NEW_FUNCTION_PREFIX + item.value
    return tokens.render()


def put_block(ws, block: dict, named: dict) -> tuple[dict, dict]:
    """칸 JSON 의 덩이 하나를 시트의 그 자리(``origin``)에 싣고 (수식 칸마다 엑셀이 셈한 값과 그 꼴 {칸 주소: (값, Value(11) 의 꼴)}, 덩이의
    병합 · 숨김 · 배열 수식 자리)를 낸다. 수식은 ``=`` 로 시작하는 ``formulas`` 칸이다. 배열 수식은 왼쪽 위 칸에 자리째 싣고, 그 자리의 나머지
    칸은 값만 싣는다(엑셀도 그렇다). 글 칸은 글로 못 박는다 — openpyxl 은 오류 이름을 닮은 글(``#N/A``)을 오류로 바꾸는데, Value(11) 가
    오류라 한 칸만 오류다."""
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.formula import ArrayFormula

    r0, c0 = block.get("origin") or (1, 1)
    shape = read_sheet_xml(block.get("xml") or "", named, (r0, c0))
    formulas, values = block.get("formulas") or [], block.get("values") or []
    array_rest = set()
    for top, ((r1, c1), (r2, c2)) in shape["arrays"].items():
        array_rest.update((r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1) if (r, c) != top)
    cached = {}
    for i, row in enumerate(values):
        for k, value in enumerate(row):
            r, c = r0 + i, c0 + k
            shown = formulas[i][k] if i < len(formulas) and k < len(formulas[i]) else None
            formula = file_formula(shown) if is_formula(shown) and (r, c) not in array_rest else None
            kind = shape["types"].get((r, c), "")
            cell = ws.cell(row=r, column=c)
            if formula:
                if (r, c) in shape["arrays"]:
                    (r1, c1), (r2, c2) = shape["arrays"][(r, c)]
                    cell.value = ArrayFormula(f"{get_column_letter(c1)}{r1}:{get_column_letter(c2)}{r2}", formula)
                else:
                    cell.value = formula
                cached[cell.coordinate] = (value, kind)
            elif value is not None:
                cell.value = value
                if isinstance(value, str) and kind != "Error":
                    cell.data_type = "s"
            if (r, c) in shape["formats"]:
                cell.number_format = shape["formats"][(r, c)]
    return cached, shape


def build_sheet(wb, sheet: dict, named: dict):
    """칸 JSON 의 시트 하나를 짓는 걸음을 엮는다 — 덩이마다 싣기(``put_block``) → 칸 밖의 것 달기(``finish_sheet``). 내는 것: (시트, 그 시트의
    수식 칸마다 엑셀이 셈한 값과 그 꼴 — ``<v>`` 에 끼울 것)."""
    ws = wb.create_sheet(sheet["name"])
    cached, shapes = {}, []
    for block in sheet.get("blocks") or []:
        got, shape = put_block(ws, block, named)
        cached.update(got)
        shapes.append(shape)
    finish_sheet(ws, sheet, shapes)
    return ws, cached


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
        ws.cell(row=item["row"], column=item["col"]).comment = Comment(item.get("text") or "", item.get("author") or "")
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


def _cached_v(value, kind):
    """수식 칸의 셈한 값 → (꼴 속성, ``<v>`` 글) — 수는 꼴 없이, 참거짓 ``b``, 오류 ``e``(Value(11) 가 오류라 할 때), 그 밖의 글 ``str``.
    값이 없으면 None(빈 ``<v>`` 를 둔다)."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "b", "1" if value else "0"
    if isinstance(value, (int, float)):
        return "", repr(value)
    return ("e" if kind == "Error" else "str"), _escape(str(value))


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
                    got = _cached_v(*cached.get(m.group(1), (None, "")))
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
    except ImportError:
        raise BuildFailed("openpyxl 이 없다 — python -m pip install openpyxl") from None
    named = load_named_formats()
    wb = Workbook()
    wb.remove(wb.active)
    cached_by_sheet, sheets = {}, {}
    for sheet in shape.get("sheets") or []:
        ws, cached = build_sheet(wb, sheet, named)
        cached_by_sheet[ws.title], sheets[ws.title] = cached, ws
    if not wb.worksheets:
        if not need_grid:
            return False
        raise BuildFailed("칸 시트가 하나도 없다 — 차트 시트뿐인 통합 문서는 그림으로 뜬다(capture_pages.ps1)")
    keep_one_visible(wb)
    add_names(wb, sheets, shape.get("names") or [])
    buf = io.BytesIO()
    wb.save(buf)
    write_atomic(out, put_cached_values(buf.getvalue(), cached_by_sheet))
    return True


def write_word_text(md: Path, outs: list[Path], pages: list[int], tables: list[int], table_pages: list[int]) -> None:
    """워드 패키지들의 읽을 글을 쓰고 그 셈(``{"tables", …}``)을 표준 출력에 한 줄 JSON 으로 낸다 — 쪽 고름이면 낼 파일 차례대로 그 쪽
    번호의 머리를 단다. 표 고름(``tables``)이면 읽을 글 대신 고른 표의 글이다(``plain_text.picked_tables_text``)."""
    parts = list(zip(pages or [None] * len(outs), outs))
    if tables:
        text, summary = plain_text.picked_tables_text(parts, tables, plain_text.outline_head(), table_pages or None)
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
    """표 쪽 번호(``--table-pages``)를 안 준 ``tables`` 판이 표 목록을 든 글(``--pages-from``)에서 잇는 표마다의 쪽 — 글이 없으면 빈 것."""
    if listed is None or not listed.is_file():
        return []
    return plain_text.listed_pages(listed.read_text(encoding="utf-8-sig")) or []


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
