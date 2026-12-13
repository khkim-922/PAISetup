"""엑셀 XML 스프레드시트 풀기 — 엑셀이 `Range.Value(11)` 로 내는 XML 스프레드시트 2003 덩이 하나를 칸마다의 서식 코드 · 오류 글자 ·
병합 · 배열 수식 자리와 숨긴 행 · 열로 푼다. 판단이 없는 규격 풀이라 산출이 덩이에만 달린다. 앱 설정을 안 읽는다.
⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/xl_xmlss.py`(같은 저장소 · 같은 판)이고,
  고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

⚠ **진본은 claude-config `seeds/office/xl_xmlss.py` 한 자리다** — 풀기의 규격과 이름 서식 표는 거기서 자란다. 받는 쪽은 둘이다: 스킬
  drm-office-read `scripts/xl_xmlss.py`(같은 저장소의 빌린 사본 — 짓는 손 `plain_build.py` 가 싣는다) · 아뜰리에 `app/xl_xmlss.py`(잠긴
  엑셀의 눈 `xlsx_com` 이 싣는다). 둘 다 `borrowed_check` 가 낡음을 잰다. 곁의 서식 엔진 `xl_shown.py` 하나만 싣는다 — 받는 쪽 모듈을
  import 하면 한 벌이 두 자리에서 못 선다.

부르는 꼴::

    read_sheet_xml(덩이 글, origin=(행, 열)) -> {"formats": {(행, 열): 서식 코드},       # `General` 이 아닌 칸만
                                                 "errors": {(행, 열): 오류 글자},       # `#DIV/0!` 따위 — 오류 칸만
                                                 "merges": [(첫 행, 첫 열, 끝 행, 끝 열)],
                                                 "arrays": {(행, 열): ((첫 행, 첫 열), (끝 행, 끝 열))},   # 배열 수식의 왼쪽 위 칸
                                                 "hidden_rows": {행}, "hidden_cols": {열}}

덩이 안의 자리는 받은 범위의 첫 칸 기준이라 ``origin``(그 칸의 시트 자리)만큼 민다. 서식 코드는 openpyxl ``number_format`` 과 같은
글이다(`format_code`) — 서식 엔진(`xl_shown.shown`)이 그대로 받고, openpyxl 로 짓는 쪽은 칸에 그대로 건다.

부작용 — `read_sheet_xml` 은 서식 엔진의 덧칠(`xl_shown.teach_openpyxl`)을 부른다: 낸 코드를 openpyxl 칸에 걸면 저쪽이 영어판 내장 코드와
같은 코드를 맨 번호로 접어 적는데, 덧칠이 그 접기를 뜻이 같은 번호로만 좁힌다(안 좁히면 `#,##0_);(#,##0)` 칸이 한국어 내장 37 로 읽힌다). 덩이가
내장 서식을 이름으로 적었으면 `format_code` 도 부른다: 그 이름을 풀 openpyxl 내장 표가 한국어 판이라야 해서다. 덧칠은 openpyxl 모듈
상태(내장 서식 표 · 접는 표 · 날짜 판정)를 이 프로세스에서 바꾼다.

무는 검사 — claude-config `_check/skills/drm-office-read/check_strip.py` 「엑셀 짓기」 · 「엑셀 날짜 칸」 · 「엑셀 물려받은 서식」(엑셀이
낸 덩이 · 그 꼴로 지은 덩이가 입력이다 · 스킬 사본을 싣는다) · 아뜰리에 `_check/xlsx_com_check.py`(아뜰리에가 받은 사본을 싣는 날부터).
"""
import re
import xml.etree.ElementTree as ET

try:
    from . import xl_shown          # 꾸러미 안의 사본(아뜰리에 `app/`)
except ImportError:
    import xl_shown                 # 스크립트 폴더의 사본(drm — 그 폴더가 sys.path 첫 자리다)

SS = "urn:schemas-microsoft-com:office:spreadsheet"
# 칸 글의 제어 글자가 문자 참조(&#1; 따위)로 든다 — XML 1.0 이 못 받는 참조라 읽기 전에 걷는다(서식 · 자리는 속성에 산다)
BAD_CHAR_REF = re.compile(r"&#(?:x0*(?:[0-8bBcCeE]|1[0-9a-fA-F])|0*(?:[0-8]|1[124-9]|2[0-9]|3[01]));")
# 배열 수식 자리(R1C1 · 그 칸 기준)의 한 끝 — 「R」 · 「R[2]」 · 「R5」 와 같은 열 쪽
R1C1_END = re.compile(r"R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?")
GENERAL = "General"
# 칸 · 행 · 열 어디에도 스타일이 없는 칸의 스타일 — 통합 문서의 표준 스타일이고, 그것도 서식을 가질 수 있다
DEFAULT_STYLE = "Default"
# XML 스프레드시트가 **이름**으로 적는 내장 서식 → 내장 번호. 코드는 번호에서 openpyxl 내장 표로 푼다 — 이름을 코드로 옮겨 적지 않는다.
# 그 표는 서식 엔진이 한국어 판으로 덮은 뒤의 것이다(`Currency` 8 → `₩` · `xl_shown.teach_openpyxl`). 한국어 엑셀 16 에서 내장 0~58 을 한
# 칸씩 심어 `Value(11)` 이 적은 이름을 읽은 실측이다. `Short Date` 는 14 라 서식 엔진의 별명(`_FMT_LOCALE_DATE`)을 탄다 —
# 손으로 친 `yyyy/mm/dd` 도 엑셀이 같은 이름으로 접는데, 그 화면(`2026-08-26`)은 별명과 같다.
NAMED_BUILTIN = {"Fixed": 2, "Standard": 4, "Percent": 10, "Scientific": 11, "Short Date": 14,
                 "Medium Date": 15, "Medium Time": 18, "Long Time": 19, "Short Time": 20,
                 "General Date": 22, "Long Date": 31, "Currency": 8}
# 영문 달 · 요일 이름을 쓰는 서식에 XML 스프레드시트가 다는 머리 — `[ENG]mmm` · `[ENG]dddd`. 화면에 없는 표식이라 뗀다. 이 머리가
# **없는** `ddd` · `dddd` 는 한국어 요일 `aaa` · `aaaa` 가 바뀐 것이다(실측: `aaaa` → `dddd` · `[$-412]aaa` → `[$-412]ddd` ·
# `ddd` → `[ENG]ddd`). `format_code` 가 되돌린다.
ENG_HEAD = "[ENG]"


def format_code(code):
    """XML 스프레드시트의 서식 글 하나 → openpyxl ``number_format`` 과 같은 글. 서식이 없으면(``None`` · 빈 글) ``General``.

    `Value(11)` 은 저장된 코드를 이스케이프째 들되(`yyyy\\/mm\\/dd` · `[Red]` · `\\ ` 빈칸) 세 자리를 제 말로 적는다 — 내장 서식의
    이름(`NAMED_BUILTIN`), 영문 이름 서식의 `[ENG]` 머리, 한국어 요일 `aaa` 의 `ddd`. 그 셋만 되돌리고 나머지는 그대로다 — 서식 엔진이
    `\\x` 와 따옴표를 평문 길과 같은 자로 읽는다. 부작용 — 이름을 풀 때 `xl_shown.teach_openpyxl` 을 부른다(머리말 「부작용」).
    """
    if not code:
        return GENERAL
    if code in NAMED_BUILTIN:
        from openpyxl.styles.numbers import builtin_format_code

        xl_shown.teach_openpyxl()       # 번호를 풀 표가 한국어 판이라야 한다 — 거듭 불러도 한 번이다
        return builtin_format_code(NAMED_BUILTIN[code])
    if code.startswith(ENG_HEAD):
        return code[len(ENG_HEAD):]
    # 머리가 없는 `ddd` · `dddd` 는 `aaa` · `aaaa` 였다 — 따옴표 · 이스케이프 · 대괄호 밖의 셋 이상 이어진 `d` 만 바꾼다(`[Red]` 의 d 는
    # 하나고, `"dd"` 는 글자다).
    out, i, n = [], 0, len(code)
    while i < n:
        ch = code[i]
        if ch == '"' or ch == "[":
            close = '"' if ch == '"' else "]"
            j = code.find(close, i + 1)
            j = n - 1 if j < 0 else j
            out.append(code[i:j + 1])
            i = j + 1
        elif ch == "\\" and i + 1 < n:
            out.append(code[i:i + 2])
            i += 2
        elif ch in "dD":
            j = i
            while j < n and code[j] in "dD":
                j += 1
            out.append("a" * (j - i) if j - i >= 3 else code[i:j])
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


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


def _style_codes(root):
    """덩이의 스타일 표 → {스타일 ID: 서식 코드(`format_code` 를 거친 것)}.

    `NumberFormat` 이 없는 스타일은 `ss:Parent` 가 가리키는 부모의 서식을 물려받는다 — 조상을 따라 올라가 처음 만난 `NumberFormat` 이다.
    `NumberFormat` 이 있으면 `ss:Format` 이 없어도(서식 없음) 제 것이다. 부모가 없거나 덩이에 없는 ID 이거나 고리를 돌면 서식 없음이다.
    """
    own, parent = {}, {}
    for style in root.iter(f"{{{SS}}}Style"):
        sid, fmt = _ss(style, "ID"), style.find(f"{{{SS}}}NumberFormat")
        if fmt is not None:
            own[sid] = _ss(fmt, "Format")
        parent[sid] = _ss(style, "Parent")
    codes = {}
    for sid in parent:
        at, seen = sid, set()
        while at is not None and at not in own and at not in seen:
            seen.add(at)
            at = parent.get(at)
        codes[sid] = format_code(own.get(at))
    return codes


def _columns(table):
    """표의 열 머리 → ({열: 스타일 ID}, {숨긴 열}) — 자리는 덩이 안의 것이다. `ss:Index` 가 건너뛴 열과 `ss:Span` 이 이은 열을 센다."""
    col_style, hidden, col_at = {}, set(), 0
    for column in table.findall(f"{{{SS}}}Column"):
        col_at = _num(column, "Index", col_at + 1)
        span = _num(column, "Span", 0)
        for k in range(col_at, col_at + span + 1):
            if _ss(column, "StyleID"):
                col_style[k] = _ss(column, "StyleID")
            if _ss(column, "Hidden") == "1":
                hidden.add(k)
        col_at += span
    return col_style, hidden


def _put_cell(got, cell, at, code):
    """칸 하나(시트 자리 ``at`` · 고른 서식 코드 ``code``)의 서식 · 오류 글자 · 병합 · 배열 수식 자리를 ``got`` 에 싣는다. 내는 것: 가로 병합
    칸 수(`ss:MergeAcross` — 다음 칸을 그만큼 민다)."""
    if code != GENERAL:
        got["formats"][at] = code
    data = cell.find(f"{{{SS}}}Data")
    if data is not None and _ss(data, "Type") == "Error":
        got["errors"][at] = data.text or ""
    across, down = _num(cell, "MergeAcross", 0), _num(cell, "MergeDown", 0)
    if across or down:
        got["merges"].append((at[0], at[1], at[0] + down, at[1] + across))
    if _ss(cell, "ArrayRange"):
        ends = [_r1c1_end(t, *at) for t in _ss(cell, "ArrayRange").split(":")]
        if all(ends):
            got["arrays"][at] = (ends[0], ends[-1])
    return across


def read_sheet_xml(xml, origin=(1, 1)):
    """`Value(11)` 덩이 하나 → 칸마다의 서식 코드 · 오류 글자 · 병합 · 배열 수식 자리와 숨긴 행 · 열(꼴은 머리말 「부르는 꼴」).

    자리는 시트의 (행, 열)이다 — 덩이 안의 자리는 받은 범위의 첫 칸(``origin``) 기준이라 그만큼 민다. 행 · 칸의 자리는 `ss:Index` 가
    건너뛴 빈 칸 · 행과 앞 행의 `ss:Span` 이 이은 빈 행을 세고, 가로 병합이 다음 칸을 민다. 칸에 스타일이 없으면 그 행의 것, 그것도 없으면
    그 열의 것, 그것도 없으면 표준 스타일(`DEFAULT_STYLE`)이다 — 열 통째로 건 날짜 서식이 시리얼 수로 새지 않는다. 오류 칸의 글자는
    여기만 든다 — `Value2` 는 정수 코드뿐이다.
    """
    got = {"formats": {}, "errors": {}, "merges": [], "arrays": {}, "hidden_rows": set(), "hidden_cols": set()}
    if not xml:
        return got
    xl_shown.teach_openpyxl()           # 낸 코드가 openpyxl 칸에 걸리기 전에 — 머리말 「부작용」 · 거듭 불러도 한 번이다
    dr, dc = origin[0] - 1, origin[1] - 1
    root = ET.fromstring(BAD_CHAR_REF.sub("", xml))
    styles = _style_codes(root)
    table = root.find(f".//{{{SS}}}Table")
    if table is None:
        return got
    col_style, hidden_cols = _columns(table)
    got["hidden_cols"] = {k + dc for k in hidden_cols}
    row_at, row_span = 0, 0
    for row in table.findall(f"{{{SS}}}Row"):
        row_at = _num(row, "Index", row_at + 1 + row_span)    # 앞 행의 Span 은 그만큼 같은 빈 행이 이어진 것이다
        row_span = _num(row, "Span", 0)
        if _ss(row, "Hidden") == "1":
            got["hidden_rows"].update(range(row_at + dr, row_at + row_span + 1 + dr))
        row_style, col = _ss(row, "StyleID"), 0
        for cell in row.findall(f"{{{SS}}}Cell"):
            col = _num(cell, "Index", col + 1)
            code = styles.get(_ss(cell, "StyleID") or row_style or col_style.get(col) or DEFAULT_STYLE, GENERAL)
            col += _put_cell(got, cell, (row_at + dr, col + dc), code)
    return got
