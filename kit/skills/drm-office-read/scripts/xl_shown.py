"""엑셀 서식 엔진 — 칸의 값과 서식 코드에서 사람이 엑셀 화면에서 본 글자를 짓고(`shown`), openpyxl 이 칸 값의 갈래(날짜인가)를
화면과 같게 가르도록 그 내장 서식 표와 날짜 판정을 덧칠한다(`teach_openpyxl`). 판단이 없는 규격 풀이라 산출이 값과 서식에만 달린다.
앱 설정을 안 읽는다.
⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/xl_shown.py`(같은 저장소 · 같은 판)이고,
  고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

⚠ **진본은 claude-config `seeds/office/xl_shown.py` 한 자리다** — 화면 규칙과 덧칠은 거기서 자란다. 받는 쪽은 둘이다: 스킬
  drm-office-read `scripts/xl_shown.py`(같은 저장소의 빌린 사본 — 글 짓는 손 `plain_text.py` 와 풀기 손 `xl_xmlss.py` 가 싣는다) ·
  아뜰리에 `app/xl_shown.py`(평문 읽개 `doctext` 와 잠긴 엑셀의 눈 `xlsx_com` 이 싣는다). 둘 다 `borrowed_check` 가 낡음을 잰다.
  받는 쪽 모듈을 import 하지 않는다 — 하면 한 벌이 두 자리에서 못 선다.

부르는 꼴::

    teach_openpyxl()               # openpyxl 로 통합 문서를 열거나 칸에 서식을 걸기 전에 — 연 뒤에 심으면 값이 이미 수로 굳어 있고,
                                   # 건 뒤에 심으면 그 칸은 이미 맨 번호로 접혀 있다. 거듭 불러도 한 번이다
    shown(값, 서식 코드) -> 글자    # 값은 openpyxl 이 칸에 내는 갈래(수 · 글 · 참거짓 · datetime · date · time · timedelta · None)

`teach_openpyxl` 은 저쪽 모듈 상태를 바꾼다 — 내장 서식 표(`BUILTIN_FORMATS`)의 한중일 · 한국어 로케일 번호, 코드를 번호로 접는 표
(`BUILTIN_FORMATS_REVERSE`)에서 뜻이 바뀐 번호로 접는 줄, 날짜 판정(`stylesheet.is_date_format`). 사내 엑셀이 한국어라는 전제가 그 표
(`_XL_BUILTIN_KO` · `_XL_BUILTIN_CJK`)에 산다. 윈도우 지역 설정을 따르는 서식(`[$-F800]` · `[$-F400]`)도 그 전제로 한국어 윈도우의 긴
날짜 · 긴 시각을 그린다(`_DT_SYSTEM`).

⚠ 바깥 라이브러리로 갈아 끼우려면 먼저 잰다 — 파이썬 읽개들은 서식을 버리고 날값만 내거나(markitdown · docling · unstructured ·
xlsx2csv) 서식을 글자로만 주고(openpyxl), 맞게 그리는 SheetJS 는 노드 프로세스와 손으로 따라가는 갱신을 들인다.

화면 규칙은 명세가 아니라 진짜 엑셀 16.0(한국어)의 화면 글자(`Range.Text`)를 잰 것이다. 잰 표본은 이 몸이 난 아뜰리에 저장소의
`_check/pack_check.py` 가, 까닭은 그 저장소의 결정 기록이 든다.

무는 검사 — claude-config `_check/skills/drm-office-read/check_strip.py` 「엑셀 읽을 글」 · 「엑셀 날짜 칸」(스킬 사본을 싣는다) ·
아뜰리에 `_check/pack_check.py` §13 의 서식 판정(아뜰리에 사본을 싣는다).
"""
import datetime
import decimal
import fractions
import operator
import re


# ── 절 — 값이 타는 자리를 고른다 ──────────────────────────────────────────────

def _sections(fmt):
    """엑셀 서식 `fmt` 의 절 목록 — `양수;음수;0;텍스트` 를 가른다.

    ⚠ 따옴표 안과 대괄호 안의 `;` 는 구분자가 아니다 — 통짜 `fmt.split(";")` 로 가르면 사람이 넣은
    글자(`0"a;b"`)가 절 경계로 읽혀 엉뚱한 절을 탄다.
    """
    out, cur, quoted, bracket = [], [], False, False
    for ch in fmt or "":
        if ch == '"' and not bracket:
            quoted = not quoted
        elif ch == "[" and not quoted:
            bracket = True
        elif ch == "]" and not quoted:
            bracket = False
        elif ch == ";" and not quoted and not bracket:
            out.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    out.append("".join(cur))
    return out


#: 절 앞에 붙는 조건 — `[>100]` 꼴. 색(`[빨강]`) · 통화 로케일(`[$₩-412]`) · 경과 시간(`[h]`) · 숫자 표기(`[DBNum1]`)도
#  대괄호를 써, 비교 연산자와 수를 둘 다 문다.
_FMT_CONDITION = re.compile(r"\[(<=|>=|<>|[<>=])\s*(-?\d+(?:\.\d+)?)\]")
#: 작성자가 글자로 적은 것 — 이스케이프(`\[`)와 따옴표 안. 코드를 찾기 전에 걷는다.
_FMT_NOT_CODE = re.compile(r'\\.|"[^"]*"')
#: 조건 연산자 — 엑셀이 받는 것 전부다.
_FMT_COMPARE = {">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le,
                "=": operator.eq, "<>": operator.ne}
#: 어느 절도 안 걸릴 때 — else 절이 없는 서식(`[>100]"A";[>50]"B"`)이다. 엑셀 화면은 칸을 `#` 으로 채우지만 그것은 칸 너비가
#  정하는 화면 정렬이라 원시값을 낸다.
_FMT_NO_MATCH = "General"


def _condition(sec):
    """절 `sec` 에 붙은 조건 `(연산자, 문턱)` — 없으면 None."""
    m = _FMT_CONDITION.search(_FMT_NOT_CODE.sub("", sec))
    return (m.group(1), float(m.group(2))) if m else None


def _cond_signed(op, num):
    """제 조건(`op` · `num`)이 있는 절이 부호를 그리나 — bool.

    조건이 문법으로 음수만 문다고 말할 때만 안 그린다 — 그 절이 곧 음수 몫이라 부호가 절에 들어 있다. `>` · `>=` · `<>` 나
    문턱이 0 이상인 `<=` · `=` 는 양수도 물어 부호를 그린다(`[<=0]"Z";#,##0` 의 −50 은 `-Z`).
    """
    return not ((op in ("<", "<=", "=") and num < 0) or (op == "<" and num == 0))


def _else_signed(first, lanes):
    """조건 없는 마지막 절(else)이 부호를 그리나 — bool. 첫 절의 조건 `first` 와 숫자 절 수 `lanes` 가 정한다.

    두 절이면 `[>100]…;…` 의 else 는 부호를 그리고 `[<-100]…;…` 의 else 는 안 그린다. 문턱이 0 인 `[>0]` · `[>=0]` 은 기본 양수
    절과 같은 말이라 엑셀이 조건 없는 두 절 서식으로 읽어 안 그린다(`[>0]#,##0;#,##0` 의 −50 은 `50`).
    """
    if lanes >= 3:
        return True
    op, num = first
    return op == "=" or (op in (">", ">=") and num > 0)


def _conditional_section(value, lanes, conds):
    """조건이 든 서식에서 수 `value` 가 타는 절과 그 절이 부호를 그리나 — (절, bool). `conds` 는 절마다의 조건이고 앞에서부터 숫자 절 `lanes` 와 짝이다.

    부호가 아니라 조건이 고른다 — 부호로 고르면 `[>100]#,##0,"K";#,##0` 의 50 이 첫 절을 타 1/1000 로 줄어든다. 차례로 훑는다:

    - 조건이 붙은 절은 그 조건이 참일 때만 탄다
    - 조건 없는 마지막 절은 else 다 — 안 걸린 것을 다 받는다(`[>100]"큼";"작음"` 의 50 · 0 · −50 은 `작음`)
    - 조건 없는 앞 절은 제자리의 부호 몫을 든다(`[>100]"A";"B";"C"` 의 −50 은 `B`, 50 과 0 은 `C`)
    - 아무 데도 안 걸리면 `_FMT_NO_MATCH`
    """
    for i, (sec, cond) in enumerate(zip(lanes, conds)):
        if cond is not None:
            op, num = cond
            if _FMT_COMPARE[op](value, num):
                return sec, _cond_signed(op, num)
        elif i == len(lanes) - 1:
            return sec, _else_signed(conds[0], len(lanes))
        elif i == 0 and (value > 0 if len(lanes) >= 3 else value >= 0):
            return sec, True
        elif i == 1 and value < 0:
            return sec, False                    # 음수 몫의 절이라 부호를 절이 든다
    return _FMT_NO_MATCH, True


def _section_for(value, secs):
    """값 `value` 가 타는 절과 그 절이 부호를 그리나 — (절, bool). `secs` 는 `_sections` 의 목록.

    조건이 없으면 엑셀 규약대로다: 절 하나면 전부, 둘이면 양수 · 0/음수, 셋 이상이면 양수/음수/0. 넷째 절은 글자 몫이라 수가 안 탄다.

    ⚠ 날짜 · 시각은 엑셀 안에서 시리얼 수라 첫 절을 탄다 — 넷째 절로 보내면 네 절 서식의 날짜가 통째로 그 글자로 바뀐다.
    """
    if len(secs) == 1 or not isinstance(value, (int, float)):
        return secs[0], True
    conds = [_condition(sec) for sec in secs]
    if any(conds):
        return _conditional_section(value, secs[:3], conds)
    if value < 0:
        return secs[1], False                    # 음수 몫의 절이라 부호를 절이 든다
    return secs[2 if value == 0 and len(secs) >= 3 else 0], True


# ── 코드와 글자 — 절 하나를 덩이로 가르고, 그린 수를 글자 사이에 앉힌다 ───────

#: 소문자 지수 표시 — `e` 한 자가 아니라 뒤의 부호까지 문다(`General` 의 `e` 는 지수가 아니다).
_FMT_LOWER_EXPONENT = re.compile(r"e[+-]")
#: 서식 코드 글자 — 이 밖은 전부 작성자가 적은 글자다. `@` 는 셀 글자가 앉는 자리표다(`"앞"@"뒤"` → `앞abc뒤`).
#  ⚠ `e` · `g` · `a` 는 낱자로 안 넣는다 — `e` · `g` 가 들면 `General` 이 통째로 코드로 읽히고, `a` 하나둘은 엑셀도 글자로 본다.
#    지수(`E+`)와 요일(`aaa`)은 `_parts` 가 낱말로 문다.
_FMT_CODE = set("0#?.,%/:@ymdhsYMDHS")
#: `[$₩-412]` 꼴 — 색 · 조건과 달리 통화 기호를 그리는 코드다. 둘째 무리는 로케일(LCID 나 `ko-KR` 꼴 이름)로, 날짜의
#  이름 표를 고른다(`_locale_id`).
_FMT_CURRENCY = re.compile(r"\[\$([^\]\-]*)(?:-([^\]]*))?\]")
#: 오전 · 오후 — 낱자로 쪼개면 `M` 이 월 코드로 읽혀 서식이 통째로 어긋난다.
_DT_CLOCK_WORDS = ("am/pm", "a/p")
_FMT_CLOCK_WORD = re.compile("|".join(_DT_CLOCK_WORDS), re.I)
#: 「서식 없음」이라는 코드다 — 안 물면 낱자에 코드가 없어 셀마다 `General` 이라는 낱말이 앉는다.
_FMT_GENERAL = re.compile(r"General", re.I)
#: 요일 코드 — 한국어 엑셀의 `aaa`(`목`) · `aaaa`(`목요일`). 엑셀은 `aaaaa` 를 `aaaa` 로 줄이고, `a` 하나둘은 `\a` 로 이스케이프해
#  적는 글자라 셋부터 문다.
_DT_WEEKDAY_MIN = 3
_FMT_WEEKDAY = re.compile(f"a{{{_DT_WEEKDAY_MIN},}}", re.I)
#: 경과 시간 — `[h]:mm` 꼴. 괄호째 코드로 넘겨야 누적 자리(`[h]` = 37)와 나머지 자리(`mm` = 30)가 갈린다.
_FMT_ELAPSED = re.compile(r"\[(h{1,2}|m{1,2}|s{1,2})\]", re.I)


def _parts(sec):
    """서식 절 `sec` 을 코드와 작성자가 적은 글자로 가른 `(갈래, 글자)` 목록.

    갈래는 `"code"` · `"lit"`, 그리고 로케일 토큰의 `"loc"` 다(그 글자는 LCID — 그릴 것이 아니라 이름 표를 고르는 번호다).
    같은 갈래가 이어지면 한 덩이로 묶는다 — 숫자가 앉을 자리가 코드 덩이 하나여야 한다.

    자리맞춤(`_`)과 채움(`*`)은 칸 너비가 정하는 화면 정렬이라 다음 한 글자까지 버린다 — 글자로 흘리면 화면에 없던 것을 지어낸다.
    """
    out = []

    def put(kind, text):
        if not text:
            return
        if out and out[-1][0] == kind:
            out[-1] = (kind, out[-1][1] + text)
        else:
            out.append((kind, text))

    i, n = 0, len(sec)
    while i < n:
        ch = sec[i]
        if ch == '"':
            j = sec.find('"', i + 1)
            j = n if j < 0 else j
            put("lit", sec[i + 1:j])
            i = j + 1
        elif ch == "\\":                    # 다음 한 글자를 글자 그대로
            put("lit", sec[i + 1:i + 2])
            i += 2
        elif ch == "[":
            j = sec.find("]", i)
            j = n - 1 if j < 0 else j
            if m := _FMT_ELAPSED.match(sec, i, j + 1):
                put("code", m.group(0))
            elif m := _FMT_CURRENCY.match(sec, i, j + 1):
                put("lit", m.group(1))      # 통화 기호만 그린다
                put("loc", m.group(2))      # LCID 는 날짜의 이름 표를 고른다 — 기호와 함께 와도 같다(`[$₩-412]`)
            i = j + 1                       # 색 · 조건은 값을 안 바꾼다
        elif ch in "_*":
            i += 2
        elif ((m := _FMT_CLOCK_WORD.match(sec, i)) or (m := _FMT_GENERAL.match(sec, i))
              or (m := _FMT_WEEKDAY.match(sec, i))):
            put("code", m.group(0))
            i = m.end()
        elif ch in "Ee" and sec[i + 1:i + 2] in ("+", "-"):
            put("code", sec[i:i + 2])       # 지수
            i += 2
        else:
            put("code" if ch in _FMT_CODE else "lit", ch)
            i += 1
    return out


def _seated(parts, at, drawn):
    """통째로 그린 수 `drawn`(지수 · `General`)을 절 `parts` 의 덩이 번호 `at` 자리에 앉히고 작성자가 적은 글자를 제자리에 둔 글자.

    수는 한 번만 앉는다 — 나머지 코드 덩이는 안 그린다. 자릿수 서식은 자리표마다 앉힌다(`_digits_seated`).
    """
    return "".join(drawn if j == at else text
                   for j, (kind, text) in enumerate(parts) if j == at or kind == "lit")


# ── openpyxl 덧칠 — 읽개가 칸 값과 서식 코드를 엑셀과 같게 넘기도록 심는다 ────

#: 읽개가 잃은 콜론 — 내장 47. 저쪽 내장표는 명세의 낱말 `mmss.0` 을 드는데 진짜 엑셀은 `mm:ss.0` 으로 들고 그린다(`30:45.0`).
#  손으로 친 `mmss.0`(화면 `0703.2`)과 문자열로는 못 가르므로, 번호가 살아 있는 여는 길에서 47 만 갈아 끼운다.
_XL_BUILTIN_SUBSEC = {47: "mm:ss.0"}
#: 읽개가 영어판으로 아는 로케일 내장 서식 — 통화 5~8 · 음수 37~40 · 회계 41~44. 번호의 뜻을 엑셀이 제 로케일로 들어, 저쪽
#  표(`$` · 괄호 음수)로 읽으면 맨 번호로 앉은 칸이 화면에 없는 `$46,261` · `(1)` 로 선다. 오른쪽은 한국어 엑셀 16 이 그 번호에
#  드는 코드 그대로다. 잠긴 길(`xl_xmlss.format_code`)도 이 표로 `Currency`(8)를 푼다.
_XL_BUILTIN_KO = {
    5: r'"₩"#,##0;\-"₩"#,##0',                                           # ₩46,261 · -₩46,261
    6: r'"₩"#,##0;[Red]\-"₩"#,##0',
    7: r'"₩"#,##0.00;\-"₩"#,##0.00',                                     # ₩46,260.61
    8: r'"₩"#,##0.00;[Red]\-"₩"#,##0.00',
    37: r"#,##0;\-#,##0",                                                # -46,261
    38: r"#,##0;[Red]\-#,##0",
    39: r"#,##0.00;\-#,##0.00",
    40: r"#,##0.00;[Red]\-#,##0.00",
    41: r'_-* #,##0_-;\-* #,##0_-;_-* "-"_-;_-@_-',
    42: r'_-"₩"* #,##0_-;\-"₩"* #,##0_-;_-"₩"* "-"_-;_-@_-',
    43: r'_-* #,##0.00_-;\-* #,##0.00_-;_-* "-"??_-;_-@_-',
    44: r'_-"₩"* #,##0.00_-;\-"₩"* #,##0.00_-;_-"₩"* "-"??_-;_-@_-',
}
#: 읽개가 모르는 한중일 내장 서식 — 저쪽 표에 27~36 · 50~58 이 비어, 그 번호의 날짜 칸이 `General` 의 `float`(`46260.6046875`)로
#  온다. 한국어 엑셀에서 `yyyy/mm/dd` 를 치면 내장 55 가 되므로 사내 문서가 늘 이 길을 탄다.
#  심는 것은 엑셀이 부르는 이름이 아니라 `shown` 이 화면과 같은 글자를 내는 틀이다. 오른쪽 주석이 값 `2026-08-26 14:30:45` 를
#  한국어 엑셀이 그린 화면이다. 파일에는 번호만 앉고 로케일 표시가 없어, 다른 로케일에서 만든 파일도 여기서는 이대로
#  그려진다 — 다른 로케일 판의 화면은 안 쟀다.
_XL_BUILTIN_CJK = {
    27: 'yyyy"年" mm"月" dd"日"',        # 2026年 08月 26日
    28: "mm-dd",                         # 08-26
    29: "mm-dd",                         # 08-26
    30: r"mm\-dd\-yy",                   # 08-26-26  ← 안 감싸면 내장 14번의 별명이 된다
    31: 'yyyy"년" mm"월" dd"일"',        # 2026년 08월 26일
    32: 'h"시" mm"분"',                  # 14시 30분   (오전 9시는 `9시 07분` — `h` 는 안 채운다)
    33: 'h"시" mm"분" ss"초"',           # 14시 30분 45초
    34: r"yyyy\/mm\/dd",                 # 2026/08/26 ← 안 감싸면 `/` 가 로케일 구분자로 읽힌다
    35: "yyyy-mm-dd",                    # 2026-08-26
    36: 'yyyy"年" mm"月" dd"日"',        # 2026年 08月 26日
    50: 'yyyy"年" mm"月" dd"日"',        # 2026年 08月 26日
    51: "mm-dd",                         # 08-26
    52: r"yyyy\/mm\/dd",                 # 2026/08/26
    53: "yyyy-mm-dd",                    # 2026-08-26
    54: "mm-dd",                         # 08-26
    55: r"yyyy\/mm\/dd",                 # 2026/08/26
    56: "yyyy-mm-dd",                    # 2026-08-26
    57: 'yyyy"年" mm"月" dd"日"',        # 2026年 08月 26日
    58: "mm-dd",                         # 08-26
}


def teach_openpyxl():
    """openpyxl 의 내장 서식 표를 화면과 같게 채우고, 접는 표를 거기 맞추고, 날짜 판정을 덧칠한다 — 부작용: 저쪽 모듈 상태.

    언제 부르나는 머리말 「부르는 꼴」이 든다. 한중일 대역은 `setdefault` 로 심는다 — 저쪽이 이 대역을 배우면 그쪽 값이 이긴다.
    덮는 것은 저쪽 값 자체가 화면과 다른 번호(콜론을 잃은 47 · 영어판 로케일 내장)뿐이다.
    """
    from openpyxl.styles import numbers as _numbers

    for fmt_id, code in _XL_BUILTIN_CJK.items():
        _numbers.BUILTIN_FORMATS.setdefault(fmt_id, code)
    _numbers.BUILTIN_FORMATS.update(_XL_BUILTIN_SUBSEC)
    _numbers.BUILTIN_FORMATS.update(_XL_BUILTIN_KO)
    _xl_keep_codes()
    _xl_teach_is_date()


def _xl_keep_codes():
    """openpyxl 이 서식 코드를 내장 번호로 접는 표(`BUILTIN_FORMATS_REVERSE`)에서, 그 번호가 이제 다른 코드로 읽히는 줄을 걷는다 — 부작용: 저쪽 모듈 상태.

    저쪽은 영어판 내장 코드와 글자째 같은 코드를 번호로 접고, 읽을 때 `BUILTIN_FORMATS` 로 다시 푼다. 덧칠이 그 번호의 코드를
    바꿨으므로 그대로 두면 파일에 적힌 코드(`#,##0_);(#,##0)` — 화면 `(46,261)`)가 한국어 내장 코드(`#,##0;\\-#,##0` — `-46,261`)로
    뒤바뀐다. 맨 번호만 든 칸은 접기를 안 거쳐 한국어 판으로 읽히고, 코드가 든 칸은 사용자 서식 번호에 제 코드째 남는다.

    ⚠ 제자리에서 걷는다 — 접는 자리 셋(`stylesheet` · `styleable` · `named_styles`)이 이 딕셔너리를 이름으로 함께 쥐어, 새 것으로
    갈아 끼우면 `numbers` 만 바뀐다. 맨 번호 칸이 든 검체를 openpyxl 로 구우려면 번호를 바로 건다 — 덧칠 뒤에는 영어판 코드가
    번호로 안 접힌다.
    """
    from openpyxl.styles import numbers as _numbers

    folds, codes = _numbers.BUILTIN_FORMATS_REVERSE, _numbers.BUILTIN_FORMATS
    for code in [c for c, fmt_id in folds.items() if codes.get(fmt_id) != c]:
        del folds[code]


#: `_xl_teach_is_date` 가 덧칠한 자에 다는 표식 — 거듭 부를 때 껍질이 쌓이지 않게 한다.
_XL_DATE_TAUGHT = "_atelier_is_date"


def _xl_teach_is_date():
    """openpyxl `stylesheet.is_date_format` 이 서식의 첫 절을 따옴표를 알고 가르고, 요일만 부르는 서식도 날짜로 읽게 한다 — 부작용: 저쪽 모듈 상태.

    칸 값의 갈래는 여는 길에 짜는 목록 하나(`wb._date_formats`)가 정해 덧칠할 자리도 이 하나다 — `cell.Cell.is_date` 는 값의
    갈래를 안 정한다. 두 구멍을 메운다 — 어느 쪽이든 날짜 칸이 시리얼 수로 온다.

    - 저쪽은 첫 절을 `fmt.split(";")` 로 가른다 — 따옴표 안 `;`(`"x;y" yyyy-mm-dd`)에서 날짜를 놓치고 `"d;"0` 의 `d` 를 날짜로
      읽는다. `_sections` 로 가른 첫 절에서 글자를 걷어 넘긴다 — 걷지 않으면 저쪽이 다시 `;` 로 자른다
    - 저쪽은 `y` · `m` · `d` · `h` · `s` 로만 날짜를 가려 `aaa` 를 모른다. ⚠ 낱자 `a` 를 더하면 `General` 의 `a` 가 걸려 서식 없는
      칸이 전부 날짜로 뒤집힌다 — `_parts` 가 코드로 가른 셋 이상의 `a` 만 센다
    """
    from openpyxl.styles import stylesheet as _sheet

    inner = _sheet.is_date_format
    if getattr(inner, _XL_DATE_TAUGHT, False):
        return

    def is_date_format(fmt):
        first = _sections(fmt)[0]
        if inner(_FMT_NOT_CODE.sub("", first)):
            return True
        return any(kind == "code" and _FMT_WEEKDAY.search(text) for kind, text in _parts(first))

    setattr(is_date_format, _XL_DATE_TAUGHT, True)
    _sheet.is_date_format = is_date_format


# ── 날짜 · 시각 · 경과 시간 ───────────────────────────────────────────────────

#: 화면에 그려지는 날짜 구분자 — 서식의 안 감싼 `/` 는 글자가 아니라 자리표라 한국어 판 화면은 `-` 로 그린다(`yyyy/mm` →
#  `2026-08`). 글자 그대로의 빗금은 `\/` 로 와서 `_parts` 가 글자 쪽으로 가른다(`mm\/dd\/yy` → `08/26/26`).
_DATE_SEP = "-"
#: 로케일이 그리는 내장 날짜 서식 — openpyxl 이 넘기는 글자(왼쪽 별명) → 화면이 쓰는 코드. 엑셀은 이 번호들을 뜻(「짧은 날짜」)으로
#  들고 꼴은 로케일이 정해, 별명대로 조립하면 화면과 다른 `08-26-26` 이 선다. 내장 날짜 가운데 코드가 화면과 갈리는 것이 이 넷이다.
#  ⚠ `_parts` 를 거치기 전의 날것 절에 댄다 — 사람이 적은 틀(`mm\-dd\-yy`)과 가르는 것이 이스케이프뿐이라, 거치면 안 갈린다.
#  내장 47 은 문자열로 못 갈라 여는 길이 받는다(`_XL_BUILTIN_SUBSEC`).
_FMT_LOCALE_DATE = {
    "mm-dd-yy": "yyyy/mm/dd",                # 14 「짧은 날짜」
    "d-mmm-yy": "dd/mmm/yy",                 # 15 — 엑셀 화면 `05-Mar-26`
    "d-mmm": "dd/mmm",                       # 16 — 엑셀 화면 `05-Mar`
    "m/d/yy h:mm": "yyyy/mm/dd h:mm",        # 22 「일반 날짜」 — 엑셀 화면 `2026-03-05 9:07`
}
#: 달 · 요일의 영문 이름 — 엑셀은 한국어 판에서도 `mmm` · `ddd` 를 영문으로 그린다. ⚠ `strftime("%b")` 를 쓰면 돌리는 기계의
#  로케일을 타서 같은 파일이 기계마다 다른 글자를 낸다.
_MONTH_NAMES = ("January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December")
_DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday",
              "Friday", "Saturday", "Sunday")
_DAY_NAMES_KO = ("월", "화", "수", "목", "금", "토", "일")
#: 일본어 요일 — 엑셀에서 잰 것은 수요일(`水` · `水曜日`) 하나고 나머지는 요일 순환으로 채웠다.
_DAY_NAMES_JA = ("月", "火", "水", "木", "金", "土", "日")
#: 로케일 토큰 `[$-LCID]` 가 고르는 요일 이름 표 — 요일마다 `(짧은꼴, 긴꼴)`. `aaa` 무리도 `ddd` 무리도 따른다(`[$-409]aaa` → `Wed`
#  · `[$-412]dddd` → `수요일`). 표에 없는 LCID 는 지어내지 않고 기본 표로 그린다 — 그 로케일 판에서 잰 뒤에 줄을 더한다.
_DT_LOCALE_DAYS = {
    "409": tuple((n[:3], n) for n in _DAY_NAMES),
    "411": tuple((n, n + "曜日") for n in _DAY_NAMES_JA),
    "412": tuple((n, n + "요일") for n in _DAY_NAMES_KO),
}
#: 로케일 토큰이 없을 때 요일 코드의 머리글자가 쓰는 표 — `aaa` 는 한국어, `ddd` 는 영어다.
_DT_DEFAULT_DAYS = {"a": "412", "d": "409"}
#: 로케일 토큰이 고르는 오전 · 오후 — 서식의 `AM/PM` · `A/P` 어느 쪽 · 어떤 대소문자든 이 낱말을 그린다(`[$-412]h:mm a/p` → `2:30 오후`).
_DT_LOCALE_HALVES = {"409": ("AM", "PM"), "411": ("午前", "午後"), "412": ("오전", "오후")}
#: 한중일 로케일의 달 — `mmmm` 은 숫자에 달 글자가 붙고(`8월`), `mmm` · `mmmmm` 은 맨 숫자다(`8`).
_DT_MONTH_UNITS = {"411": "月", "412": "월"}
#: 로케일 토큰의 이름 꼴 — 잰 것만 LCID 로 옮긴다. `12` 는 `ko` 를 엑셀이 저장하는 번호고, 뒤의 둘은 윈도우 지역 설정을 따르는 서식의
#  다른 이름이다.
_DT_LOCALE_TAGS = {"12": "412", "ko": "412", "ko-kr": "412", "en-us": "409", "ja-jp": "411",
                   "x-sysdate": "f800", "x-systime": "f400"}
#: 윈도우 지역 설정을 따르는 서식(긴 날짜 · 긴 시각) — 적힌 코드는 버려지고 한국어 윈도우의 꼴이 선다(`[$-F800]yyyy-mm-dd` →
#  `2026년 8월 26일 수요일` · `[$-F400]h:mm` → `오후 2:30:45`).
_DT_SYSTEM = {"f800": '[$-412]yyyy"년" m"월" d"일" dddd', "f400": "[$-412]AM/PM h:mm:ss"}
#: 0일의 좌표 — (연, 월, 일, 요일). 시각만 든 값에 날짜 코드가 불리면 엑셀은 1900-01-00 토요일을 그리는데(`d` → `0` · `aaa` →
#  `토`) `datetime` 은 일 0 을 못 담는다.
_DAY0_DATE = (1900, 1, 0, _DAY_NAMES.index("Saturday"))
#: 날짜 · 시각 서식의 낱 토큰 — 같은 글자가 이어진 만큼이 한 코드다(`mm` 과 `m` 은 다르다). 경과 시간(`[h]`)은 맨 앞에서 괄호째
#  문다 — 안 그러면 누적이 아니라 시계의 시로 읽힌다.
_DT_TOKEN = re.compile(rf"\[[hms]{{1,2}}\]|{_FMT_CLOCK_WORD.pattern}|y+|m+|d+|h+|s+|"
                       rf"{_FMT_WEEKDAY.pattern}|.", re.I | re.S)
#: 날짜 · 시각을 부르는 코드의 머리글자.
_DT_HEADS = set("ymdhsa")


def _locale_id(tag):
    """로케일 토큰 `tag` 를 이름 표의 열쇠(소문자 16진 LCID)로 — `ko-KR` · `0412` · `10412` 는 모두 `412` 다.

    윗자리(달력 · 숫자 표기)는 이름 표를 안 바꿔 버린다(`1010409` → `409`). 모르는 것은 소문자 글자 그대로 낸다.
    """
    key = tag.lower()
    if re.fullmatch(r"[0-9a-f]+", key):
        key = f"{int(key, 16) & 0xFFFF:x}"
    return _DT_LOCALE_TAGS.get(key, key)


def _parts_locale(parts):
    """`_parts` 목록의 첫 로케일 토큰의 열쇠 — 없으면 빈 글자."""
    return _locale_id(next((text for kind, text in parts if kind == "loc"), ""))


def _dt_head(text):
    """토큰의 머리글자 — 경과 시간의 괄호는 벗긴다 (`[h]` → `h`)."""
    return text.strip("[]")[:1].lower()


def _dt_code(kind, text):
    """토큰 `(kind, text)` 가 날짜 · 시각을 부르는 코드인가 — bool.

    ⚠ `a` 의 문턱(`_DT_WEEKDAY_MIN`)을 여기서도 본다 — 이 층은 코드 덩이를 낱자까지 쪼개, 안 보면 `General` 의 `a` 한 자가
    요일로 읽혀 `Gener수요일l` 이 앉는다.
    """
    if kind != "code":
        return False
    if text.lower() in _DT_CLOCK_WORDS:         # 머리가 `a` 라 요일보다 먼저 문다
        return True
    if _dt_head(text) == "a":
        return len(text) >= _DT_WEEKDAY_MIN
    return _dt_head(text) in _DT_HEADS


def _dt_tokens(parts):
    """`_parts` 가 가른 `parts` 를 날짜 · 시각 토큰 `(갈래, 글자)` 목록으로 편다 — 코드 덩이만 쪼개고 글자와 LCID 는 통째로 둔다."""
    return [(kind, token) for kind, text in parts
            for token in (_DT_TOKEN.findall(text) if kind == "code" else [text])]


def _dt_minute(toks, i):
    """`toks[i]` 의 `m` 이 분인가 — bool. 엑셀 규약: 앞의 날짜 · 시각 코드가 `h` 이거나 뒤의 것이 `s` 면 분이다.

    사이에 낀 글자는 건너뛰고 코드끼리 본다 — `h"시"mm"분"` 의 `mm` 도 분이다.
    """
    back = next((t for k, t in reversed(toks[:i]) if _dt_code(k, t)), "")
    fore = next((t for k, t in toks[i + 1:] if _dt_code(k, t)), "")
    return _dt_head(back) == "h" or _dt_head(fore) == "s"


#: 초 뒤에 붙는 소수 자리 — `ss.0` · `ss.00`.
_DT_SUBSEC = re.compile(r"\.(0+)$")
#: 초 반올림에서 동수의 방향 — 명세에 없고 엑셀에서 잰 값이다. 소수를 안 부른 초(.5초)와 한 자리 동수(`.05` … `.95`)는 전부
#  내려간다. 두 자리 동수는 이 규칙과 갈린다(`.005` `.015` `.025` 는 올라가고 `.045` 는 내려간다) — 규칙을 못 찾아 안 맞춘다.
_DT_SUBSEC_ROUND = decimal.ROUND_HALF_DOWN


def _subsec_tail(toks, i):
    """`toks[i]`(`ss`) 바로 뒤에 붙어 소수 초를 이루는 토큰 글자 목록 — 토큰이 `.` · `0` 으로 갈려 온다."""
    tail = []
    for kind, text in toks[i + 1:]:
        if kind != "code" or not set(text) <= set(".0"):
            break
        tail.append(text)
    return tail


def _subsec_digits(toks):
    """토큰 열 `toks` 가 부른 초의 소수 자릿수 — 안 불렀으면 0."""
    for i, (kind, text) in enumerate(toks):
        if not (_dt_code(kind, text) and _dt_head(text) == "s"):
            continue
        if m := _DT_SUBSEC.match("".join(_subsec_tail(toks, i))):
            return len(m.group(1))
    return 0


def _second_rounded(us, digits):
    """초 아래 마이크로초 `us` 를 소수 `digits` 자리로 굴린다 — `(초 뒤에 그릴 소수 글자, 값에 보탤 마이크로초)`. 안 올리면 0 이다.

    엑셀은 안 부른 소수를 자르지 않고 반올림한다(`9:07:59.999` + `h:mm:ss` → `9:08:00`). 눈금은 분 · 시가 아니라 초다
    (`14:30:45` + `h:mm` 은 `14:30`). ⚠ 올림은 초 밖으로 번져(`23:59:59.999` 는 다음 날 0시다) 값을 먼저 굴린 뒤 그린다.
    """
    frac = (decimal.Decimal(us) / 1000000).quantize(decimal.Decimal(1).scaleb(-digits), rounding=_DT_SUBSEC_ROUND)
    return f"{frac % 1:.{digits}f}"[1:], 1000000 - us if frac >= 1 else 0


def _dt_lifted(value, us):
    """날짜 · 시각 값 `value` 를 `us` 마이크로초만큼 뒤로 옮긴 값 — 시각만 든 값은 자정에서 감긴다(0일은 0일로 남는다)."""
    delta = datetime.timedelta(microseconds=us)
    if isinstance(value, datetime.time):        # `time` 은 `timedelta` 를 못 받아 날짜 하나를 빌린다
        return (datetime.datetime.combine(datetime.date.min, value) + delta).time()
    return value + delta


def _dt_joined(toks, second, sub, draw):
    """토큰 열 `toks` 를 차례로 그려 이은 글자 — 작성자의 글자는 그대로, 날짜 · 시각 코드는 `draw(번호, 글자)` 가 그린다.

    `draw` 가 None 을 낸 코드에는 초를 그린다 — 초 `second` 뒤에 소수 초 `sub` 를 붙이고, 그것을 부른 `.` · `0` 토큰은 건너뛴다.
    """
    out, skip = [], 0
    for i, (kind, text) in enumerate(toks):
        if i < skip or kind == "loc":
            continue
        if not _dt_code(kind, text):
            out.append(text)
        elif (drawn := draw(i, text)) is not None:
            out.append(drawn)
        else:
            out.append(f"{second:0{min(len(text), 2)}d}{sub}")
            if sub:
                skip = i + 1 + len(_subsec_tail(toks, i))
    return "".join(out)


def _date_code_drawn(text, date, loc):
    """연 · 월 · 일 · 요일 코드 `text` 하나를 `date`(연, 월, 일, 요일)로 그린 글자 — `loc` 은 이름 표를 고르는 LCID(없으면 빈 글자)."""
    year, month, day, weekday = date
    head, wide = _dt_head(text), len(text)
    if head == "y":
        return f"{year % 100:02d}" if wide <= 2 else f"{year:04d}"
    if head == "m":
        if wide <= 2:
            return f"{month:0{wide}d}"
        if unit := _DT_MONTH_UNITS.get(loc):
            return f"{month}{unit}" if wide == 4 else f"{month}"
        name = _MONTH_NAMES[month - 1]
        if wide == 3:
            return name[:3]
        return name if wide == 4 else name[:1]
    if head == "d" and wide <= 2:
        return f"{day:0{wide}d}"
    short, full = (_DT_LOCALE_DAYS.get(loc) or _DT_LOCALE_DAYS[_DT_DEFAULT_DAYS[head]])[weekday]
    return short if wide == 3 else full


def _clock_code_drawn(text, hour, minute, half_day, loc):
    """오전 · 오후, 시, 분 코드 `text` 하나를 그린 글자 — `half_day` 면 시를 12시간제로 적는다. `loc` 은 로케일 열쇠(없으면 빈 글자).

    로케일이 없으면 오전 · 오후는 서식에 적힌 대소문자 그대로다(`am/pm` → `pm` · `Am/Pm` → `Pm`). 표에 없는 로케일은 대문자다.
    """
    if text.lower() in _DT_CLOCK_WORDS:
        half = int(hour >= 12)
        if halves := _DT_LOCALE_HALVES.get(loc):
            return halves[half]
        return (text if not loc else text.upper()).split("/")[half]
    unit = minute if _dt_head(text) == "m" else (hour % 12 or 12) if half_day else hour
    return f"{unit:0{min(len(text), 2)}d}"


def _dt_locale_tokens(sec, parts):
    """절 `sec`(그 `_parts` 가 `parts`)의 토큰 목록 — 로케일이 꼴을 정하는 내장 날짜 · 윈도우 지역 설정을 따르는 서식 · 날짜 구분자를
    한국어 화면의 것으로 바꿔 낸다."""
    alias = _DT_SYSTEM.get(_parts_locale(parts)) or _FMT_LOCALE_DATE.get(sec.strip().lower())
    return [(kind, _DATE_SEP if (kind, text) == ("code", "/") else text)
            for kind, text in _dt_tokens(_parts(alias) if alias else parts)]


def _drawn_dt(value, sec, parts):
    """날짜 · 시각 값 `value` 를 절 `sec`(그 `_parts` 가 `parts`)이 부른 만큼만 그린 글자 — 날짜 · 시각 코드가 없으면 None.

    안 부른 글자를 그리면 화면에 없던 글자가 앉는다 — `yyyy` 는 `2026`, `dddd` 는 `Wednesday` 뿐이다.
    """
    toks = _dt_locale_tokens(sec, parts)
    if not any(_dt_code(k, t) for k, t in toks):
        return None
    sub, lift = _second_rounded(getattr(value, "microsecond", 0), _subsec_digits(toks))
    if lift:
        value = _dt_lifted(value, lift)
    loc = _parts_locale(toks)
    date = (_DAY0_DATE if isinstance(value, datetime.time)
            else (value.year, value.month, value.day, value.weekday()))
    # 날짜만 든 값(`datetime.date`)에는 시 · 분 · 초가 없다 — 서식이 불러도 0 으로 든다.
    hour, minute, second = (getattr(value, unit, 0) for unit in ("hour", "minute", "second"))
    half_day = any(k == "code" and t.lower() in _DT_CLOCK_WORDS for k, t in toks)    # 12시간제는 `AM/PM` 이 부를 때만이다

    def draw(i, text):
        head = text[0].lower()
        if text.lower() in _DT_CLOCK_WORDS or head == "h" or (head == "m" and _dt_minute(toks, i)):
            return _clock_code_drawn(text, hour, minute, half_day, loc)
        return _date_code_drawn(text, date, loc) if head in "ymda" else None

    return _dt_joined(toks, second, sub, draw)


def _drawn_elapsed(value, parts):
    """경과 시간 `value`(`timedelta`)를 `[h]:mm` 꼴 서식 `parts` 대로 그린 글자 — 괄호 친 코드가 없으면 None.

    괄호 친 첫 단위가 24시간을 넘겨 누적한 전체를 받고, 뒤따르는 `mm` · `ss` 는 남은 만큼만 그린다(1.5625일 → `[h]:mm` 은 `37:30` ·
    `[mm]:ss` 는 `2250:00` · `[ss]` 는 `135000`). 음수는 엑셀이 칸을 `#` 으로 채우지만 그것은 칸 너비가 정하는 화면 정렬이라,
    부호를 앞에 달아 값을 살린다.
    """
    toks = _dt_tokens(parts)
    lead = next((t for k, t in toks if _dt_code(k, t) and t.startswith("[")), None)
    if lead is None:
        return None
    total = abs(value) // datetime.timedelta(microseconds=1)
    sub, lift = _second_rounded(total % 1000000, _subsec_digits(toks))
    piled, rest = divmod((total + lift) // 1000000, {"h": 3600, "m": 60}.get(_dt_head(lead), 1))
    minute, second = divmod(rest, 60)
    left = {"h": 0, "m": minute}                 # 괄호 친 단위가 시를 다 받아 남는 시는 없다

    def draw(_i, text):
        if text.startswith("["):
            return f"{piled:0{len(text) - 2}d}"
        head = _dt_head(text)
        return f"{left[head]:0{min(len(text), 2)}d}" if head in left else None

    return ("-" if value < datetime.timedelta(0) else "") + _dt_joined(toks, second, sub, draw)


# ── 수 — 분수 · 지수 · 자릿수 ─────────────────────────────────────────────────

def _round(value, digits, scale=1):
    """`value × scale` 을 소수 `digits` 자리로 엑셀 화면처럼 반올림한 `Decimal` — 5 는 늘 올린다.

    파이썬 기본(뱅커스)은 `1234.5` 를 `1,234` 로 쓰는데 엑셀 화면은 `1,235` 다. ⚠ 값도 배율도 `str` 을 거쳐 넣는다 — 이진수
    근사(`0.145` → `0.14499…`)가 반올림을 한 자리 어긋나게 한다.
    """
    try:
        with decimal.localcontext() as ctx:
            ctx.prec = 60          # 엑셀 자신이 15자리라 이 아래로 떨어질 일이 없다
            q = (decimal.Decimal(str(value)) * decimal.Decimal(str(scale))).quantize(
                decimal.Decimal(1).scaleb(-digits), rounding=decimal.ROUND_HALF_UP)
        # 0 으로 접힌 음수(엑셀은 `-0`)는 0 으로 낸다 — 값으로 같고, `-0` 은 뽑기 결함으로 읽힌다.
        return abs(q) if not q else q
    except (decimal.InvalidOperation, ValueError, OverflowError):
        # 엑셀이 낼 수 없는 크기 — 반올림 하나 때문에 셀을 통째로 잃지는 않는다
        return decimal.Decimal(str(round(value * scale, digits)))


#: 천 단위 구분 — 자릿수 코드 사이의 쉼표다(`#,##0`). 뒤에 숫자 코드가 없는 쉼표는 축약이다(`_scale`).
_FMT_GROUPED = re.compile(r"[0#?],[0#?]")
#: 분수 서식의 분자/분모 — 코드 덩이 하나가 통째로 이 꼴이라야 분수다. `/` 는 날짜 구분자 · `AM/PM` 에도 있어 앞이 자릿수
#  코드일 때만 문다. 분모가 비는 꼴(`?/`)은 분모가 숫자로 박힌 서식(`# ?/8`)이다 — `8` 은 곁 글자 덩이로 온다(`_fraction_at`).
_FMT_FRACTION = re.compile(r"([0#?]+)/([0#?]*)$")
#: 지수 표기 — 가수 정수부 · 소수부 · 부호 · 지수부. `E+` 는 양수 지수에 `+` 를 붙이고 `E-` 는 안 붙인다(`0.00E-00` 의 12345 는
#  `1.23E04`). 소문자 `e` 는 엑셀이 서식으로 안 받아 안 문다.
_FMT_EXPONENT = re.compile(r"([0#?]*)(?:\.([0#?]*))?E([+-])([0#?]+)")


def _fraction_at(parts):
    """`_parts` 목록 `parts` 에서 분수 자리 — `(분수 덩이 번호, 분모, 분모 자릿수, 분모를 삼킨 마지막 덩이, 나머지)`, 없으면 None.

    분모는 `?/?` 처럼 자릿수만 열어 둔 꼴이면 None, `# ?/8` 처럼 박혀 있으면 그 수다.
    ⚠ 박힌 분모는 여러 덩이로 쪼개져 온다 — `0` 만 코드라 `100` 이 `1`(글자)과 `00`(코드)으로 갈린다. 숫자가 이어지는 동안 모은다.
    """
    for i, (kind, text) in enumerate(parts):
        if kind != "code":
            continue
        m = _FMT_FRACTION.match(text)
        if not m:
            continue
        if m.group(2):
            return i, None, len(m.group(2)), i, None
        den, j, rest = "", i + 1, ""
        while j < len(parts) and not rest and parts[j][0] != "loc":     # LCID 의 숫자는 분모가 아니다
            d = re.match(r"\d+", parts[j][1])
            if not d:
                break
            den, rest, j = den + d.group(0), parts[j][1][d.end():], j + 1
        if den and int(den):
            return i, int(den), 0, j - 1, rest
    return None


def _ratio(value, den, digits):
    """`value` 에 엑셀이 고르는 (분자, 분모) — 분모 `den` 이 박혀 있으면 그 분모로, 열려 있으면 `digits` 자리 안의 가장 가까운 분수.

    `limit_denominator` 가 엑셀과 같은 답을 낸다(`?` 하나면 `0.05` 가 0 으로 접히고, `??` 면 `1/20`, `???` 면 `0.14159` 가 `16/113`).
    """
    if den:
        return int(_round(value, 0, den)), den
    approx = fractions.Fraction(value).limit_denominator(max(1, 10 ** digits - 1))
    return approx.numerator, approx.denominator


def _fraction_texts(value, whole_code, den, digits, lead):
    """`value`(`Decimal`)를 분수로 그린 `(정수부 글자, 분수 글자)` — `whole_code` 가 None 이면 가분수라 정수부가 빈 글자다.

    부호 `lead` 는 맨 앞 글자에 앉는다 — `# ?/?` 의 −0.5 는 `- 1/2` 로 가름표 빈칸이 산다.
    """
    if whole_code is None:
        p, q = _ratio(value, den, digits)
        return "", f"{lead}{p}/{q}"
    whole = int(value)
    p, q = _ratio(value - whole, den, digits)
    if p and p == q:                      # 분수가 1 로 올라서면 정수로 올린다 (`# ?/2` · 1.99 → `2`)
        whole, p = whole + 1, 0
    frac = f"{p}/{q}" if p else ""
    # 정수부 0 은 `0` 코드면 늘 그리고, `#` · `?` 면 분수가 있을 때만 감춘다 — 분수까지 비면 칸이 통째로 사라진다.
    if not whole and frac and "0" not in whole_code:
        return lead, frac
    return lead + (f"{whole:,}" if _FMT_GROUPED.search(whole_code) else f"{whole}"), frac


def _fraction_shown(value, parts, at, lead):
    """`value` 를 분수 서식 `parts` 대로 그린 글자 — `at` 은 `_fraction_at` 의 답, `lead` 는 그린 수 앞에 앉을 부호.

    분수 앞에 코드 덩이가 따로 서 있으면 대분수다(`# ?/?` 는 `1 1/2`, `#?/?` 는 `3/2`). `?` 가 남기는 빈칸은 분수선을 맞추는
    자리맞춤이라 안 그린다. 정수부와 분수 사이의 글자는 가름표라 한쪽이 비면 안 그리고, 밖에 선 글자(`"약 "` · `"개"`)는 그대로 온다.
    """
    i, den, digits, end, rest = at
    head = next(j for j, (kind, _text) in enumerate(parts) if kind == "code")
    whole, frac = _fraction_texts(decimal.Decimal(str(value)), parts[head][1] if head < i else None, den, digits, lead)
    drawn = []
    for j, (kind, text) in enumerate(parts):
        if j == i:
            drawn.append(frac)
        elif i < j <= end:
            if j == end and rest:
                drawn.append(rest)        # 분모를 떼어낸 나머지 (`# ?/8"개"` 의 `개`)
        elif j == head:
            drawn.append(whole)
        elif kind == "lit" and (whole and frac or not head < j < i):
            drawn.append(text)
    return "".join(drawn)


def _exponent_at(parts):
    """`_parts` 목록 `parts` 에서 지수 자리 — `(덩이 번호, _FMT_EXPONENT 매치)`, 없으면 None."""
    for i, (kind, text) in enumerate(parts):
        if kind == "code" and (m := _FMT_EXPONENT.search(text)):
            return i, m
    return None


def _mantissa(value, step, digits):
    """`value`(`Decimal`)의 `(소수 digits 자리로 반올림한 가수, 지수)` — 지수는 가수 정수부 폭 `step` 의 배수다.

    `##0.0E+0` 의 `12345` 는 `12.3E+3` 이다(공학 표기). ⚠ 바닥으로 내리는 나눗셈이라야 한다 — 0 쪽으로 자르면 `0.00012345` 가
    `123.5E-6` 아닌 `0.1E-3` 이 된다.
    """
    exp = 0 if value.is_zero() else value.adjusted() // step * step
    q = _round(value.scaleb(-exp), digits)
    if q >= decimal.Decimal(10) ** step:      # 반올림이 가수 폭을 넘기면(`9.99…E+3` → `10.00E+3`) 지수를 한 칸 올린다
        exp += step
        q = _round(value.scaleb(-exp), digits)
    return q, exp


def _mantissa_drawn(q, int_code, frac_code):
    """반올림한 가수 `q` 를 정수부 코드 `int_code` · 소수부 코드 `frac_code` 대로 채운 글자.

    정수부의 `0` 은 그 자리를 늘 세우고(`000.0E+0` 의 `1` 은 `001.0E+0`), `?` 는 빈칸으로 잡고(`??0.0E+0` → `  1.0E+0`), `#` 은 안
    채운다. 값이 0 이면 코드 글자와 상관없이 전체 폭을 `0` 으로 채운다(`##0.0E+0` 의 0 은 `000.0E+0`).
    """
    body = f"{q}"
    if frac_code:
        if "." not in body:                   # 소수 일곱 자리부터의 0 을 `Decimal` 은 점 없이 `0E-7` 로 적는다
            body += "."
        elif "0" not in frac_code:            # `#` 뿐이면 없는 자리는 안 보이는데 점은 남는다(`#.##E+00` 의 0 은 `0.E+00`)
            body = body.rstrip("0")
    head = body.partition(".")[0]
    if not q:
        width, fill = len(int_code), "0"
    elif "?" in int_code:
        width, fill = len(int_code), " "
    else:
        width, fill = int_code.count("0"), "0"
    return head.rjust(width, fill) + body[len(head):]


def _exponent_shown(value, parts, at):
    """음수가 아닌 `value` 를 지수 서식 `parts` 대로 그린 글자 — `at` 은 `_exponent_at` 의 답.

    거꾸로 읽은 규칙이라 잰 서식 밖에서 틀릴 수 있다.
    """
    i, m = at
    int_code, frac_code, plus, exp_code = m.group(1), m.group(2) or "", m.group(3), m.group(4)
    q, exp = _mantissa(decimal.Decimal(str(value)), max(len(int_code), 1), len(frac_code))
    sign = "-" if exp < 0 else "+" if plus == "+" else ""
    return _seated(parts, i, f"{_mantissa_drawn(q, int_code, frac_code)}E{sign}{abs(exp):0{len(exp_code)}d}")


def _decimals(code):
    """자릿수 코드 `code` 가 보이는 소수 자릿수 — `0.0%` 면 1, `#,##0` 이면 0.

    `#` · `?` 도 센다 — `0` 만 세면 `#,##0.##` 의 `1,234.56` 이 `1,235` 라는 다른 값으로 앉는다.
    """
    return len(re.findall(r"[0#?]", code.partition(".")[2]))


def _scale(code):
    """자릿수 코드 `code` 가 부른 배율(`Decimal`) — 백분율은 100, 숫자 코드 뒤에 붙은 쉼표는 하나마다 천 배 축약(`#,##0,`)."""
    m = re.search(r"[0#?](,+)(?![0#?,])", code)
    return decimal.Decimal(100 if "%" in code else 1) / decimal.Decimal(1000) ** (len(m.group(1)) if m else 0)


#: 수가 못 채운 자리표가 그리는 글자 — `0` 은 0, `?` 는 빈칸, `#` 는 없음.
_PAD_DRAWN = {"0": "0", "?": " ", "#": ""}


def _digit_slots(q, code):
    """반올림한 절댓값 `q`(`Decimal`)를 자릿수 코드 `code` 의 자리표마다 나눈 `(넘친 정수, 자리표별 글자 목록)`.

    `code` 는 절의 코드 덩이를 다 이은 것이다 — 자리표가 글자로 갈려 있어도(`000-0000`) 한 수의 자리들이다. 넘친 정수는 정수부에
    자리표가 하나도 없는 서식(`.00`)의 정수 글자다.

    엑셀은 자리표를 하나하나 그린다:
    - 정수부는 오른쪽부터 수의 자리가 자리표를 하나씩 채우고, 자리표보다 긴 앞자리는 맨 왼쪽 자리표가 다 받는다. 남은 자리표는
      `_PAD_DRAWN` 이다. 정수가 0 이면 의미 있는 자리가 없다 — `#` 의 0 은 빈 글자, `00` 의 5 는 `05`, `"-"??` 의 0 은 `-  `
    - 천 단위 쉼표는 채운 글자 위에 오른쪽부터 3자리마다 서고 윗자리 글자에 붙어 간다(`#,##0-00` 의 1234567 은 `1,234,5-67`).
      왼쪽이 빈칸이면 쉼표도 빈칸 (`000,000` 의 5 는 `000,005`, `?,??0` 의 0 은 `    0`)
    - 소수부는 왼쪽부터 채운다. `0` 은 늘 그 자리 숫자를, `#` · `?` 는 의미 있는 자리(뒤 0 을 뗀 길이)까지만 숫자를 그린다
      (`0.0??` 의 1.5 는 `1.5  `, `#.#0` 의 1 은 `1.0`)
    """
    whole, _, frac = format(q, "f").partition(".")
    head, _, tail = code.partition(".")
    int_codes = re.findall(r"[0#?]", head)
    digits = "" if whole == "0" else whole
    spare = len(digits) - len(int_codes)
    if spare < 0:
        slots = [_PAD_DRAWN[c] for c in int_codes[:-spare]] + list(digits)
    elif int_codes:
        slots, digits = [digits[:spare + 1], *digits[spare + 1:]], ""
    else:
        slots = []
    if _FMT_GROUPED.search(code):
        count = 0
        for k in reversed(range(len(slots))):
            out = []
            for ch in reversed(slots[k]):
                if count and count % 3 == 0:
                    out.append("," if ch.isdigit() else " ")
                out.append(ch)
                count += 1
            slots[k] = "".join(reversed(out))
    sig = len(frac.rstrip("0"))
    slots += [d if (c == "0" or i < sig) else _PAD_DRAWN[c]
              for i, (c, d) in enumerate(zip(re.findall(r"[0#?]", tail), frac))]
    return ("" if int_codes else digits), slots


def _digits_seated(parts, q, code):
    """반올림한 절댓값 `q` 를 절 `parts` 의 자리표마다 앉히고 작성자가 적은 글자 · 소수점 · `%` 를 제자리에 둔 글자.

    소수점은 서식에 있으면 늘 남는다 — `#,##0.##` 의 1234 는 `1,234.`
    """
    spare, slots = _digit_slots(q, code)
    slot, out, dotted = iter(slots), [], False
    for kind, text in parts:
        if kind == "lit":
            out.append(text)
            continue
        if kind != "code":
            continue
        for i, ch in enumerate(text):
            if _FMT_LOWER_EXPONENT.match(text, i):
                return "".join(out)
            if ch in _PAD_DRAWN:
                out.append(next(slot))
            elif ch == "%" or (ch == "." and not dotted):
                dotted = dotted or ch == "."
                out.append(spare + ch)
                spare = ""
    return "".join(out)


def _general_drawn(value):
    """서식이 자릿수를 안 정한 수 `value`(음수 아님)의 글자 — 실수는 유효숫자 15자리(엑셀이 드는 만큼)라 이진수 찌꺼기가 없다.

    지수 꼴은 엑셀 화면처럼 대문자 `E` 다(`1E+20`). 칸 너비에 맞춘 줄임은 화면 정렬이라 안 한다.
    """
    if isinstance(value, float):
        value = format(value + 0.0, ".15g")         # `+ 0.0` 은 `-0.0` 을 `0` 으로 세운다
    return str(value).replace("e", "E")


def _number_shown(value, parts, code, lead):
    """음수가 아닌 수 `value` 를 절 `parts`(그 코드만 모은 것이 `code`)가 부른 꼴로 그린 글자 — `lead` 는 앞에 앉을 부호.

    분수 · 지수를 먼저 가른다 — 자릿수 셈에 태우면 `# ?/?` 의 `1.5` 가 `2` 로, `0.00E+00` 의 `12345` 가 `12345.00` 으로 앉는다.
    """
    if at := _fraction_at(parts):
        return _fraction_shown(value, parts, at, lead)
    if at := _exponent_at(parts):
        return lead + _exponent_shown(value, parts, at)
    percent = "%" in code
    if not percent and not re.search(r"[0#?]", code):
        # 자릿수를 안 정한 서식은 값이 곧 보이는 글자다.
        raw = _general_drawn(value)
        # `General` 도 수가 앉는 자리다 — 곁의 글자를 함께 그린다(`General"개"` 의 5 는 `5개`). 못 읽는 코드의 곁 글자는 안 그린다.
        at = next((i for i, (kind, text) in enumerate(parts) if kind == "code" and _FMT_GENERAL.fullmatch(text)), None)
        return lead + (raw if at is None else _seated(parts, at, raw))
    # 소문자 `e+` 는 지수가 아니다(엑셀은 그 서식이 든 파일을 안 연다) — 거기서 수가 끝난다. 뒤의 자리표까지 한 수로 이으면
    # `0.00e+00` 의 소수 자리가 넷으로 는다.
    code = _FMT_LOWER_EXPONENT.split(code)[0]
    return lead + _digits_seated(parts, _round(value, _decimals(code), _scale(code)), code)


# ── 문 — 값의 갈래를 갈라 넘긴다 ──────────────────────────────────────────────

def _text_shown(value, secs):
    """글자 값 `value` 를 절 목록 `secs` 대로 그린 글자 — 엑셀은 글자에 서식을 거의 안 입힌다.

    - 절이 넷 이상이면 넷째가 글자 몫이다 — 리터럴만 들면 그 글자가 셀 글자를 대신한다 (`…;"ZERO";"TXT"` → `TXT`)
    - 절이 둘 · 셋이면 서식을 무시하고 글자를 그대로 그린다 (`[>100]"BIG";"SMALL"` 에 `abc` → `abc`)
    - 절이 하나면 글자 자리표 `@` 가 있을 때만 꾸민다 (`"앞"@"뒤"` → `앞abc뒤`)
    """
    if len(secs) in (2, 3):
        return value
    parts = _parts(secs[3] if len(secs) >= 4 else secs[0])
    if len(secs) == 1 and not any(kind == "code" and "@" in text for kind, text in parts):
        return value
    return "".join(text if kind == "lit" else value * text.count("@") for kind, text in parts)


def shown(value, fmt):
    """셀 값 `value` 를 서식 `fmt` 대로, 사용자가 화면에서 본 글자로 낸다 — 빈 칸(None)은 빈 글자.

    원시값이 아니라 보이는 값을 쓴다 — 화면 `87.5%` 인 셀이 `0.875` 로 실리면 원문이 바뀐 것이다. 작성자가 글자로 적은 것(통화
    기호 · 단위 · 음수 괄호)은 뜻이라 그리고, 못 읽는 코드(자리맞춤 `_-* ` 따위)는 안 그린다 — 틀린 값이 아니라 덜 꾸민 값이다.
    """
    secs = _sections(fmt)
    # ⚠ 글자 · 빈 칸은 「코드가 없으면 절의 글자만 그린다」보다 먼저 가른다 — 거기 들어가면 셀 글자가, 또는 사람이 안 쓴 빈 칸이
    #   `"미정"` 같은 리터럴로 바뀐다. 참거짓도 글자다(`@"뒤"` 의 TRUE 는 `TRUE뒤`).
    if isinstance(value, bool):
        return _text_shown("TRUE" if value else "FALSE", secs)
    if isinstance(value, str):
        return _text_shown(value, secs)
    if value is None:
        return ""
    sec, signed = _section_for(value, secs)
    parts = _parts(sec)
    code = "".join(text for kind, text in parts if kind == "code")
    # 엑셀은 고른 절을 절댓값으로 그린 뒤 부호 하나를 앞에 붙이거나 안 붙인다(`[>100]#,##0;-#,##0` 의 −50 은 `--50`, `"Z"` 는 `-Z`).
    lead = ""
    if isinstance(value, (int, float)) and value < 0:
        value, lead = -value, "-" if signed else ""
    if not code.strip():
        # 코드가 없으면 절의 글자만 그린다 — 원시값을 흘리면 사용자가 감춘 것(`;;;`)이 산출물에 실린다.
        return lead + "".join(text for kind, text in parts if kind == "lit")
    # 날짜 · 시각을 안 부르는 서식(`General` 등)이면 날짜는 날까지, 시각은 분까지만 적는다.
    if isinstance(value, datetime.timedelta):
        return _drawn_elapsed(value, parts) or str(value)
    if isinstance(value, datetime.time):
        return _drawn_dt(value, sec, parts) or value.strftime("%H:%M")
    if isinstance(value, datetime.date):
        return _drawn_dt(value, sec, parts) or value.strftime("%Y-%m-%d")
    if not isinstance(value, (int, float)):
        return str(value)
    return _number_shown(value, parts, code, lead)
