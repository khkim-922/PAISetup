"""보고서 파일(.mtzb — 엑셀 바이너리 통합 문서) 하나를 읽는다 — 데이터셋의 SQL · 연결, 조건 이름이 가리키는 셀, 그 셀에 저장된 값. 망에 닿지 않는다.

부르는 꼴::

    book = read_book(raw)    # {"code", "name", "datasets": [...], "names": {"VS_단위": "'P1'!$C$11", …}}
    cells = read_cells(raw)  # {"P1": {"C11": "원", "R8": "P1100", …}} — 수식 셀은 그 결과 값(저장된 값)
    saved = saved_values(cells, book["names"], ["VS_단위", …])   # 조건 이름 → 저장된 값(글자)
    combos = choices(cells, book["names"])                       # 범위 이름 → 그 칸들의 값(콤보의 선택지)

데이터셋 · SQL 은 통합 문서 안의 ``customXml/item1.xml``(클라이언트의 MatrixBook) 이, 조건의 값은 화면이 채우는 조건 시트의 셀이 든다 — 그
셀의 이름이 ``xl/workbook.bin`` 의 정의된 이름(``VS_…``)이고 값은 시트 바이너리(BIFF12)에 산다. 셀 값은 보고서를 마지막에 저장한 때의 것이다
— 날짜처럼 오늘에 기대는 수식은 낡은 값이라 손이 제 값으로 덮어 쓴다.
"""

from __future__ import annotations

import io
import re
import struct
import xml.etree.ElementTree as ET
import zipfile

BOOK_XML = "customXml/item1.xml"


class BadBook(Exception):
    """보고서 파일이 꼴이 아니다 — 통합 문서가 아니거나 MatrixBook 이 없다."""


def _zip(raw: bytes) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise BadBook(f"보고서 파일이 통합 문서가 아니다: {raw[:60]!r}") from exc


def read_book(raw: bytes) -> dict:
    """보고서의 뼈 — 코드 · 이름 · 데이터셋(이름 · 연결 코드 · 연결 이름 · SQL · 열 수) · 조건 이름 → 셀 자리."""
    z = _zip(raw)
    try:
        root = ET.fromstring(z.read(BOOK_XML))
        workbook = z.read("xl/workbook.bin")
    except (KeyError, ET.ParseError) as exc:
        raise BadBook(f"보고서 파일에 MatrixBook({BOOK_XML}) · 통합 문서 몸통이 없다") from exc
    datasets = [{"name": d.get("Name"), "code": d.get("Code"), "connection": d.get("ConnectionCode"),
                 "connection_name": d.get("ConnectionName"), "columns": int(d.get("ColumnCount") or 0),
                 "sql": (d.findtext("SourceSQL") or "").strip()} for d in root.iter("DataSet")]
    return {"code": root.get("Code"), "name": root.get("Name"), "datasets": datasets, "names": defined_names(workbook)}


# ── BIFF12 — 통합 문서 · 시트 바이너리의 레코드 ─────────────────────────────
def _records(data: bytes):
    """BIFF12 레코드 (형, 몸통) — 형과 길이는 7 비트씩 이은 가변 길이 수다."""
    at = 0
    while at < len(data):
        kind = data[at]; at += 1
        if kind & 0x80:
            kind = (kind & 0x7F) | ((data[at] & 0x7F) << 7); at += 1
        size, shift = 0, 0
        for _ in range(4):
            b = data[at]; at += 1
            size |= (b & 0x7F) << shift; shift += 7
            if not b & 0x80:
                break
        yield kind, data[at:at + size]
        at += size


def _wide(body: bytes, at: int) -> tuple[str, int]:
    """BIFF12 글자(4 바이트 글자 수 + UTF-16LE) — (글, 다음 자리)."""
    n = struct.unpack_from("<I", body, at)[0]
    return body[at + 4:at + 4 + 2 * n].decode("utf-16-le"), at + 4 + 2 * n


SHEET_REF = re.compile(r"^'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?$")
BRT_NAME, BRT_EXTERN_SHEET, BRT_BUNDLE_SHEET = 0x27, 0x16A, 0x9C
WORKBOOK_SCOPE = 0xFFFFFFFF          # BrtName 의 itab — 통합 문서 전체에 선 이름. 다른 값은 시트 하나에만 선 이름이다
PTG_REF3D, PTG_AREA3D = (0x3A, 0x5A, 0x7A), (0x3B, 0x5B, 0x7B)
REF3D_SIZE, AREA3D_SIZE = 9, 15      # 셀 하나 · 범위 하나만 든 수식의 길이 — 더 길면 그 뒤에 셈이 붙은 수식이다


def defined_names(workbook_bin: bytes) -> dict:
    """정의된 이름 → ``'시트'!$열$행`` 글자. 통합 문서 전체에 선 이름 가운데 수식이 셀 하나 · 범위 하나뿐인 것(PtgRef3d · PtgArea3d)만 읽고,
    그 밖의 이름(시트에만 선 것 · 다른 통합 문서 · 셈이 붙은 수식)은 뺀다."""
    sheets, xti, names = [], [], {}
    for kind, body in _records(workbook_bin):
        if kind == BRT_BUNDLE_SHEET:
            sheets.append(_sheet_name(body))
        elif kind == BRT_EXTERN_SHEET:
            n = struct.unpack_from("<I", body, 0)[0]
            xti = [struct.unpack_from("<Iii", body, 4 + 12 * i) for i in range(n)]
        elif kind == BRT_NAME and struct.unpack_from("<I", body, 5)[0] == WORKBOOK_SCOPE:
            name, at = _wide(body, 9)
            size = struct.unpack_from("<I", body, at)[0]
            ref = _ref_of(body[at + 4:at + 4 + size], sheets, xti)
            if ref:
                names[name] = ref
    return names


def _sheet_name(body: bytes) -> str:
    """BrtBundleSh 몸통의 시트 이름 — 상태(4) · 시트 번호(4) · 관계 id(글자) 뒤에 온다."""
    _, at = _wide(body, 8)
    return _wide(body, at)[0]


def _col(n: int) -> str:
    out = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def _ref_of(rgce: bytes, sheets: list, xti: list) -> str | None:
    """이름 수식 하나 → ``'시트'!$C$11`` · ``'시트'!$O$8:$O$22`` — 셀 · 범위 하나가 아니면 None."""
    if not rgce:
        return None
    if rgce[0] in PTG_REF3D and len(rgce) == REF3D_SIZE:
        ixti, row, col = struct.unpack_from("<HIH", rgce, 1)
        sheet = _xti_sheet(ixti, sheets, xti)
        return sheet and f"'{sheet}'!${_col(col & 0x3FFF)}${row + 1}"
    if rgce[0] in PTG_AREA3D and len(rgce) == AREA3D_SIZE:
        ixti, r1, r2, c1, c2 = struct.unpack_from("<HIIHH", rgce, 1)
        sheet = _xti_sheet(ixti, sheets, xti)
        return sheet and f"'{sheet}'!${_col(c1 & 0x3FFF)}${r1 + 1}:${_col(c2 & 0x3FFF)}${r2 + 1}"
    return None


def _xti_sheet(ixti: int, sheets: list, xti: list) -> str | None:
    """외부 시트 표의 한 줄 → 이 통합 문서의 시트 이름 — 다른 통합 문서를 가리키면 None."""
    if ixti >= len(xti):
        return None
    book, first, _ = xti[ixti]
    return sheets[first] if book == 0 and 0 <= first < len(sheets) else None


# ── 셀 값 ───────────────────────────────────────────────────────────────
BRT_ROW_HDR, BRT_SST_ITEM = 0x00, 0x13
CELL_TEXT_SST, CELL_NUM_RK, CELL_NUM_REAL, CELL_TEXT_INLINE = 0x07, 0x02, 0x05, 0x06   # BrtCellIsst · BrtCellRk · BrtCellReal · BrtCellSt
FMLA_TEXT, FMLA_NUM, FMLA_BOOL, FMLA_ERROR = 0x08, 0x09, 0x0A, 0x0B                    # BrtFmlaString · Num · Bool · Error
REL_ID = re.compile(r'Id="([^"]+)"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Id="([^"]+)"')


def read_cells(raw: bytes) -> dict:
    """시트 이름 → {셀 자리(``C11``) → 값} — 글자는 str, 수는 float(정수면 int). 수식 셀은 저장된 결과 값이다."""
    z = _zip(raw)
    try:
        wb = z.read("xl/workbook.bin")
        rel_text = z.read("xl/_rels/workbook.bin.rels").decode("utf-8")
    except KeyError as exc:
        raise BadBook("보고서 파일에 통합 문서 몸통 · 관계 표가 없다") from exc
    rels = {}
    for m in REL_ID.finditer(rel_text):
        rid, target = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        rels[rid] = "xl/" + target.lstrip("/").removeprefix("xl/")
    shared = _shared(z.read("xl/sharedStrings.bin")) if "xl/sharedStrings.bin" in z.namelist() else []
    out = {}
    for kind, body in _records(wb):
        if kind == BRT_BUNDLE_SHEET:
            rid, at = _wide(body, 8)
            out[_wide(body, at)[0]] = _sheet_cells(z.read(rels[rid]), shared) if rels.get(rid) in z.namelist() else {}
    return out


def saved_values(cells: dict, names: dict, wanted: list) -> dict:
    """조건 이름마다 보고서 조건 셀에 저장된 값 — 셀 하나를 가리키는 이름만, 글자로. 범위 이름(콤보의 선택지)은 조건 값이 아니다."""
    out = {}
    for name in wanted:
        ref = names.get(name)
        value = cell_of(cells, ref) if ref else None
        if value is not None and not isinstance(value, list):
            out[name] = str(value)
    return out


def choices(cells: dict, names: dict) -> dict:
    """범위를 가리키는 이름마다 그 칸들의 값 목록 — 콤보의 선택지다. 셀 하나를 가리키는 이름(조건 값)은 ``saved_values`` 가 든다."""
    out = {}
    for name, ref in names.items():
        value = cell_of(cells, ref)
        if isinstance(value, list):
            out[name] = value
    return out


def _shared(data: bytes) -> list:
    """공유 문자열 표 — BrtSSTItem 마다 서식 깃발(1) 뒤의 글자."""
    return [_wide(body, 1)[0] for kind, body in _records(data) if kind == BRT_SST_ITEM]


def _rk(v: int) -> float:
    """RK 수 — 아래 두 비트가 「100 으로 나눴나」 · 「정수인가」다."""
    num = float(v >> 2) if v & 2 else struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    if v & 2 and v & 0x80000000:
        num = float((v >> 2) - (1 << 30))
    return num / 100 if v & 1 else num


def _plain(n: float):
    return int(n) if float(n).is_integer() else n


def _sheet_cells(data: bytes, shared: list) -> dict:
    """시트 하나의 셀 값 — 행 머리(BrtRowHdr)가 행을, 셀 레코드의 첫 4 바이트가 열을 준다."""
    cells, row = {}, 0
    for kind, body in _records(data):
        if kind == BRT_ROW_HDR:
            row = struct.unpack_from("<I", body, 0)[0]
            continue
        if len(body) < 8:
            continue
        at = f"{_col(struct.unpack_from('<I', body, 0)[0])}{row + 1}"
        if kind == CELL_TEXT_SST:
            i = struct.unpack_from("<I", body, 8)[0]
            cells[at] = shared[i] if i < len(shared) else ""
        elif kind == CELL_NUM_RK:
            cells[at] = _plain(_rk(struct.unpack_from("<I", body, 8)[0]))
        elif kind in (CELL_NUM_REAL, FMLA_NUM):
            cells[at] = _plain(struct.unpack_from("<d", body, 8)[0])
        elif kind in (CELL_TEXT_INLINE, FMLA_TEXT):
            cells[at] = _wide(body, 8)[0]
        elif kind == FMLA_BOOL:
            cells[at] = bool(body[8])
    return cells


def cell_of(cells: dict, ref: str):
    """``'P1'!$C$11`` 꼴의 자리 하나의 값 — 범위면 그 칸들의 값 목록(빈 칸은 뺀다). 시트나 셀이 없으면 None."""
    m = SHEET_REF.match(ref)
    if not m:
        return None
    sheet = cells.get(m.group(1), {})
    if not m.group(4):
        return sheet.get(f"{m.group(2)}{m.group(3)}")
    values = []
    for r in range(int(m.group(3)), int(m.group(5)) + 1):
        for c in _cols(m.group(2), m.group(4)):
            v = sheet.get(f"{c}{r}")
            if v not in (None, ""):
                values.append(v)
    return values


def _cols(a: str, b: str) -> list:
    num = lambda s: sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(s))) - 1
    return [_col(i) for i in range(num(a), num(b) + 1)]
