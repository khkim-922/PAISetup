"""엑셀 서식 엔진 — 칸의 값과 서식 코드에서 사람이 엑셀 화면에서 본 글자를 짓고(`shown`), openpyxl 이 칸 값의 갈래(날짜인가)를
화면과 같게 가르도록 그 내장 서식 표와 날짜 판정을 덧칠한다(`teach_openpyxl`). 판단이 없는 규격 풀이라 산출이 값과 서식에만 달린다.
앱 설정을 안 읽는다.
⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/xl_shown.py`(같은 저장소 · 같은 판)이고,
  고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

⚠ **진본은 claude-config `seeds/office/xl_shown.py` 한 자리다** — 화면 규칙과 덧칠은 거기서 자란다. 받는 쪽은 둘이다: 스킬
  drm-office-read `scripts/xl_shown.py`(같은 저장소의 빌린 사본 — 글 짓는 손 `plain_text.py` 와 풀기 손 `xl_xmlss.py` 가 싣는다) ·
  아뜰리에 `app/xl_shown.py`(평문 읽개 `doctext` 와 잠긴 엑셀의 눈 `xlsx_com` 이 싣는다 — 이 몸은 `doctext` 에서 났다). 둘 다
  `borrowed_check` 가 낡음을 잰다. 받는 쪽 모듈을 import 하지 않는다 — 하면 한 벌이 두 자리에서 못 선다.

부르는 꼴::

    teach_openpyxl()               # openpyxl 로 통합 문서를 열거나 칸에 서식을 걸기 전에 — 연 뒤에 심으면 값이 이미 수로 굳어 있고,
                                   # 건 뒤에 심으면 그 칸은 이미 맨 번호로 접혀 있다. 거듭 불러도 한 번이다
    shown(값, 서식 코드) -> 글자    # 값은 openpyxl 이 칸에 내는 갈래(수 · 글 · 참거짓 · datetime · date · time · timedelta · None)

`teach_openpyxl` 은 저쪽 모듈 상태를 바꾼다 — 내장 서식 표(`BUILTIN_FORMATS`)의 한중일 · 한국어 로케일 번호, 코드를 번호로 접는 표
(`BUILTIN_FORMATS_REVERSE`)에서 뜻이 바뀐 번호로 접는 줄, 날짜 판정(`stylesheet.is_date_format`). 사내 엑셀이 한국어라는 전제가 그 표
(`_XL_BUILTIN_KO` · `_XL_BUILTIN_CJK`)에 산다.

화면 규칙은 진짜 엑셀 16.0(한국어)의 화면 글자를 잰 것이다. 곁말이 다는 `#번호` · 결정 번호(0208 · 0220 · 0225 · 0266) · 표 한 줄(`_row`) ·
`pack_check` 는 이 몸이 난 아뜰리에 저장소의 것이다 — 그 실측과 까닭이 거기 있다.

무는 검사 — claude-config `_check/skills/drm-office-read/check_strip.py` 「엑셀 읽을 글」 · 「엑셀 날짜 칸」(스킬 사본을 싣는다) ·
아뜰리에 `_check/pack_check.py` §13 의 서식 판정(아뜰리에가 받은 사본을 싣는 날부터).
"""
import datetime
import decimal
import fractions
import re


def _decimals(fmt):
    """엑셀 서식 문자열 `fmt` 이 보이는 소수 자릿수 — `0.0%` 면 1, `#,##0` 이면 0.

    `0` 만이 아니라 `#`·`?` 도 자릿수 코드로 센다(#168 ③) — `#` 를 빼면 `#,##0.##` 의 `1,234.56` 이
    `1,235` 라는 다른 값으로 앉는다.
    """
    m = re.search(r"\.([0#?]+)", fmt or "")
    return len(m.group(1)) if m else 0


def _round(value, digits, scale=1):
    """`value × scale` 을 소수 `digits` 자리로 엑셀 화면처럼 반올림한 `Decimal` — 5 는 늘 올린다.

    파이썬 기본(뱅커스)은 `1234.5` 를 `1,234` 로 쓰는데 엑셀 화면은 `1,235` 다 — 뽑은 글자가 곧
    원문이라, 여기서 틀리면 무결 대조도 그 틀린 값을 지킨다. float 는 `str` 을 거쳐 넣는다 —
    이진수 근사(`0.145` → `0.14499…`)가 반올림을 한 자리 어긋나게 한다. 엑셀이 못 낼 크기는
    파이썬 `round` 로 떨어진다.
    """
    try:
        with decimal.localcontext() as ctx:
            ctx.prec = 60          # 엑셀 자신이 15자리라 이 아래로 떨어질 일이 없다
            # ⚠ 배율도 `str` 을 거친 Decimal 이다 — 백분율과 축약이 겹치면 배율이 `0.1` 같은
            #   소수라, float 로 곱하면 이진수 근사가 여기서 들어온다 (#168).
            q = (decimal.Decimal(str(value)) * decimal.Decimal(str(scale))).quantize(
                decimal.Decimal(1).scaleb(-digits), rounding=decimal.ROUND_HALF_UP)
        # 0 으로 접힌 음수(엑셀은 `-0`)는 0 으로 낸다 — 값으로 같고, `-0` 은 뽑기 결함으로 읽힌다.
        return abs(q) if not q else q
    except (decimal.InvalidOperation, ValueError, OverflowError):
        # 엑셀이 낼 수 없는 크기 — 반올림 하나 때문에 셀을 통째로 잃지는 않는다
        return decimal.Decimal(str(round(value * scale, digits)))


#: 수가 못 채운 정수 자리표가 그리는 글자 — `0` 은 0, `?` 는 빈칸, `#` 는 없음. 소수부의 `?` · `#` 도
#  의미 있는 자리를 넘으면 같은 글자다(`_digits_drawn`).
_PAD_DRAWN = {"0": "0", "?": " ", "#": ""}


def _digits_drawn(q, fmt, grouped):
    """반올림한 절댓값 `q`(`Decimal`)를 코드만 모은 `fmt` 의 자리표대로 그린 글자 — 백분율 `%` 는 부르는 쪽이 붙인다.

    엑셀은 자리표를 하나하나 그린다 — 진짜 엑셀 16.0(한국어)의 `.Text` 를 서식 16개 × 값 7개로 잰 규칙:
    - 정수부는 오른쪽부터 수의 자리가 자리표를 채우고, 남은 자리표는 `_PAD_DRAWN` 이다. 정수가 0 이면
      의미 있는 자리가 없다 — `#` 의 0 은 빈 글자, `00` 의 5 는 `05`, `"-"??` 의 0 은 `-  `
    - 천 단위 쉼표는 채운 글자 위에 오른쪽부터 3자리마다 선다 — 왼쪽이 빈칸이면 쉼표도 빈칸
      (`000,000` 의 5 는 `000,005`, `?,??0` 의 0 은 `    0`)
    - 소수부의 `0` 은 늘 그 자리 숫자를, `#` · `?` 는 의미 있는 자리(뒤 0 을 뗀 길이)까지만 숫자를 그린다
      (`0.0??` 의 1.5 는 `1.5  `, `#.#0` 의 1 은 `1.0`)
    - 소수점은 서식에 있으면 늘 남는다 — `#,##0.##` 의 1234 는 `1,234.`
    `?` 의 빈칸은 자리맞춤이라 표 한 줄(`_row`)이 접는다. 이 함수는 화면 글자 그대로 둔다 — 지수 길
    (`_exponent_shown`)과 같은 규칙이다.
    """
    whole, _, frac = format(q, "f").partition(".")
    head, dot, tail = fmt.partition(".")
    int_codes = re.findall(r"[0#?]", head)
    dec_codes = re.findall(r"[0#?]", tail)
    digits = "" if whole == "0" else whole
    pad = int_codes[:max(0, len(int_codes) - len(digits))]
    body = "".join(_PAD_DRAWN[c] for c in pad) + digits
    if grouped:
        out = []
        for i, ch in enumerate(reversed(body)):
            if i and i % 3 == 0:
                out.append("," if ch.isdigit() else " ")
            out.append(ch)
        body = "".join(reversed(out))
    if not dot:
        return body
    sig = len(frac.rstrip("0"))
    drawn = "".join(d if (c == "0" or i < sig) else _PAD_DRAWN[c]
                    for i, (c, d) in enumerate(zip(dec_codes, frac)))
    return body + "." + drawn


def _sections(fmt):
    """엑셀 서식 `fmt` 의 절 목록 — `양수;음수;0;텍스트` 를 가른다 (#168).

    ⚠ 따옴표 안과 대괄호 안의 `;` 는 구분자가 아니다 — 통짜 `fmt.split(";")` 로 가르면 사람이 넣은
    글자(`0"a;b"`)가 절 경계로 읽혀 엉뚱한 절을 탄다. 감춤(`;;;`)과 축약 쉼표는 그 값이 타는 절
    안에서만 읽힌다(`#,##0,;[Red](#,##0,)` 는 양수 절이 축약이다).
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


#: 절 앞에 붙는 조건 — `[>100]` 꼴 (#187 ③). 비교 연산자와 수를 둘 다 문다 — 색(`[빨강]`)·통화
#  로케일(`[$₩-412]`)·경과시간(`[h]`)·숫자 표기(`[DBNum1]`)도 대괄호를 써, 대괄호만 보면 멀쩡한
#  서식이 엉뚱한 절을 탄다.
_FMT_CONDITION = re.compile(r"\[(<=|>=|<>|[<>=])\s*(-?\d+(?:\.\d+)?)\]")
#: 조건을 찾기 전에 걷을 것 — 이스케이프(`\[`)와 따옴표 안. 작성자가 글자로 적은 대괄호를 조건으로
#  안 읽는다 (결정 `0225` 의 글자·코드 경계).
_FMT_NOT_CODE = re.compile(r'\\.|"[^"]*"')
#: 조건 연산자 — 엑셀이 받는 것 전부다.
_FMT_COMPARE = {
    ">": lambda v, n: v > n,
    "<": lambda v, n: v < n,
    ">=": lambda v, n: v >= n,
    "<=": lambda v, n: v <= n,
    "=": lambda v, n: v == n,
    "<>": lambda v, n: v != n,
}
#: 어느 절도 안 걸릴 때 — 조건절만 있고 else 절이 없는 서식(`[>100]"A";[>50]"B"`)이다. 엑셀
#  화면은 칸을 `#` 으로 채우지만 그것은 칸 너비가 정하는 화면 정렬이라(`0225` 가 안 그리는 자리)
#  원시값을 낸다.
_FMT_NO_MATCH = "General"


def _cond_signed(op, num):
    """제 조건(`op`·`num`)이 있는 절이 부호를 그리나 — bool (#187 ㉠).

    조건이 문법으로 음수만 문다고 말할 때만 안 그린다 — 그 절이 곧 음수 몫이라 부호가 절에 들어
    있다. `>`·`>=`·`<>` 나 문턱이 0 이상인 `<=`·`=` 는 양수도 물어 부호를 그린다
    (`[<=0]"Z";#,##0` 의 −50 은 `-Z`).
    """
    return not ((op in ("<", "<=", "=") and num < 0) or (op == "<" and num == 0))


def _else_signed(first, lanes):
    """조건 없는 마지막 절(else)이 부호를 그리나 — bool (#187 ㉠).

    제 조건이 아니라 첫 절의 조건 `first`(정규식 매치 또는 None)와 숫자 절 수 `lanes` 가 정한다 —
    `[>100]…;…` 의 else 는 부호를 그리고 `[<-100]…;…` 의 else 는 안 그린다. 문턱이 0 인
    `[>0]`·`[>=0]` 은 기본 양수 절과 같은 말이라 엑셀이 조건 없는 두 절 서식으로 읽어 안 그린다
    (`[>0]#,##0;#,##0` 의 −50 은 `50`) — 리브레오피스도 같은 정규화를 든다.
    """
    if lanes >= 3:
        return True
    if first is None:
        return True
    op, num = first.group(1), float(first.group(2))
    return op == "=" or (op in (">", ">=") and num > 0)


def _section_for(value, secs):
    """값 `value` 가 타는 절과 그 절이 부호를 그리나 — (절, bool). `secs` 는 `_sections` 의 목록.

    조건이 없으면 엑셀 규약대로다: 절 하나면 전부, 둘이면 양수·0/음수, 셋 이상이면 양수/음수/0.
    조건이 한 절이라도 들면 부호가 아니라 조건이 절을 고른다(#187 ③ · 진짜 엑셀 16.0 에서 잰
    고르기) — 부호로 고르면 `[>100]#,##0,"K";#,##0` 의 50 이 첫 절을 타 1/1000 로 줄어든다.
    그때는 절을 차례로 훑는다:

    - 조건이 붙은 절은 그 조건이 참일 때만 탄다
    - 조건 없는 마지막 절은 else 다 — 안 걸린 것을 다 받는다(`[>100]"큼";"작음"` 의 50·0·−50 은 `작음`)
    - 조건 없는 가운데 절은 제자리의 부호 몫을 든다(`[>100]"A";"B";"C"` 의 −50 은 `B`, 50 과 0 은 `C`)
    - 넷째 절은 글자 몫이라 숫자가 안 탄다(`[>100]"A";[>50]"B";"C";"T"` 의 20 은 `C`)
    - 아무 데도 안 걸리면 `_FMT_NO_MATCH`

    날짜·시각(숫자가 아닌 값)은 엑셀 안에서 시리얼 수라 첫 절을 탄다. 글자 값은 여기 안 온다 —
    `shown` 이 그 앞에서 `_text_shown` 으로 보낸다.
    """
    if len(secs) == 1:
        return secs[0], True
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        conds = [_FMT_CONDITION.search(_FMT_NOT_CODE.sub("", sec or "")) for sec in secs]
        if any(conds):
            # 넷째 절은 글자 몫이라 숫자가 탈 자리에서 뺀다 — else 는 그 앞까지에서 찾는다
            lanes = secs[:3] if len(secs) >= 4 else secs
            for i, sec in enumerate(lanes):
                cond = conds[i]
                if cond is not None:
                    if _FMT_COMPARE[cond.group(1)](value, float(cond.group(2))):
                        return sec, _cond_signed(cond.group(1), float(cond.group(2)))
                elif i == len(lanes) - 1:
                    # 조건 없는 마지막 절이 else 다 — 부호는 옆 절의 조건이 든다
                    return sec, _else_signed(conds[0], len(lanes))
                elif i == 0 and (value > 0 if len(lanes) >= 3 else value >= 0):
                    return sec, True                 # 첫 절은 제자리의 양수 몫
                elif i == 1 and value < 0:
                    return sec, False                # 둘째 절은 제자리의 음수 몫이라 절이 든다
            return _FMT_NO_MATCH, True
        if value < 0:
            return secs[1], False                    # 조건 없는 음수 절 — 부호를 절이 든다
        if value == 0 and len(secs) >= 3:
            return secs[2], True
        return secs[0], True
    # ⚠ 날짜·시각은 시리얼 수라 첫 절을 탄다 — 넷째(글자) 절로 보내면 넷 절 서식의 날짜가 통째로
    #   그 리터럴로 바뀐다.
    return secs[0], True


#: 서식 코드 글자 — 이 밖은 전부 작성자가 적은 글자다 (#187). `@` 는 셀 글자가 앉는 자리표다
#  (`"앞"@"뒤"` → `앞abc뒤`).
#  ⚠ `e`·`g`·`a` 는 낱자로 안 넣는다 — `e`·`g` 가 들면 `General` 이 통째로 코드로 읽히고(지수는
#    `E+`·`E-` 두 글자로 `_parts` 가 따로 문다), `a` 하나둘은 엑셀도 글자로 본다(요일은 셋부터
#    `_FMT_WEEKDAY` 가 낱말로 문다).
_FMT_CODE = set("0#?.,%/:@ymdhsYMDHS")
#: `[$₩-412]` 꼴 — 색·조건과 달리 통화 기호를 그리는 코드다. 기호 없이 로케일만 들면(`[$-412]`)
#  요일·달의 이름 표를 고른다(#187 ⓑ · `_DT_LOCALE_DAYS`) — 둘째 무리가 그 번호를 든다.
_FMT_CURRENCY = re.compile(r"\[\$([^\]\-]*)(?:-([^\]]*))?\]")
#: 오전·오후 — 낱자로 쪼개면 `M` 이 월 코드로 읽혀 서식이 통째로 어긋난다. 날짜 토큰(`_DT_TOKEN`) ·
#  코드 가르기(`_dt_code`) · 그리기(`_drawn_dt`)도 이 낱말 목록을 쓴다.
_DT_CLOCK_WORDS = ("am/pm", "a/p")
_FMT_CLOCK_WORD = re.compile("|".join(_DT_CLOCK_WORDS), re.I)
#: `General` 은 「서식 없음」이라는 코드다 — 낱자에 코드가 없어 안 물면 「글자만 든 절」로 떨어져
#  셀마다 `General` 이라는 낱말이 원문에 앉는다.
_FMT_GENERAL = re.compile(r"General", re.I)
#: 요일 코드 — 한국어 엑셀의 `aaa`(`목`)·`aaaa`(`목요일`) (#187 ①). 엑셀은 `aaaaa` 를 `aaaa` 로
#  줄인다. `a` 하나둘은 엑셀이 `\a` 로 이스케이프해 적는 글자라 셋부터 문다. `General`·`AM/PM`·
#  `A/P` 는 여기 안 걸린다. 로케일 토큰이 붙으면 그 나라 요일을 그린다(`[$-409]aaa` 는 `Thu`) —
#  어느 표를 고르나는 `_DT_LOCALE_DAYS` 가 든다. 문턱(셋)은 날짜 토큰(`_DT_TOKEN`)과 코드 판정
#  (`_dt_code`)도 쓴다.
_DT_WEEKDAY_MIN = 3
_FMT_WEEKDAY = re.compile(f"a{{{_DT_WEEKDAY_MIN},}}", re.I)
#: 경과 시간 — `[h]:mm` 꼴 (#187 ①). 24시간을 넘겨 누적한 값을 그리는 코드라(1.5625일 → `37:30`)
#  괄호째 코드로 넘겨야 「누적 자리」(`[h]` = 37)와 「나머지 자리」(`mm` = 30)가 갈린다.
_FMT_ELAPSED = re.compile(r"\[(h{1,2}|m{1,2}|s{1,2})\]", re.I)


def _parts(sec):
    """서식 절 `sec` 을 코드와 작성자가 적은 글자로 가른 `(갈래, 글자)` 목록 (#187 · 결정 0225).

    갈래는 `"code"`·`"lit"`, 그리고 로케일 토큰의 `"loc"` 다(그 글자는 LCID — 그릴 것이 아니라 이름
    표를 고르는 번호다). 같은 갈래가 이어지면 한 덩이로 묶는다 — 숫자가 앉을 자리가 코드 덩이
    하나여야 한다. 통화 기호(`₩`)·단위(`개`)·음수 괄호·리터럴만 든 절(`"—"`)은 글자로 남는다.

    자리맞춤(`_`)과 채움(`*`)은 칸 너비가 정하는 화면 정렬이라 다음 한 글자까지 버린다 — 글자로
    흘리면 화면에 없던 것을 원문에 지어낸다. 지수(`E+`·`E-`)는 코드로 가른다 — 자릿수 셈이 먹으면
    안 되고, 그리는 것은 `_exponent_shown` 이 든다(#355 · 결정 0266).
    """
    out = []

    def put(kind, text):
        if not text:
            return
        if out and out[-1][0] == kind:
            out[-1] = (kind, out[-1][1] + text)
        else:
            out.append((kind, text))

    i, n = 0, len(sec or "")
    while i < n:
        ch = sec[i]
        if ch == '"':                       # 따옴표 안은 통째로 사람이 넣은 글자다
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
                put("code", m.group(0))     # 경과 시간 — 괄호째 코드다
            elif m := _FMT_CURRENCY.match(sec, i, j + 1):
                if m.group(1):
                    put("lit", m.group(1))  # 통화 로케일 토큰 — 기호만 그린다
                else:
                    # 기호 없는 로케일 토큰(`[$-412]`)은 이름 표를 고르는 코드다 (#187 ⓑ) — 화면에는
                    #   안 그리지만, 지우면 `[$-409]aaa` 가 `Wed` 아닌 기본 표의 `수` 로 그려진다.
                    put("loc", m.group(2) or "")
            i = j + 1                       # 색·조건은 값을 안 바꾼다
        elif ch in "_*":                    # 자리맞춤·채움 — 다음 한 글자까지 삼킨다
            i += 2
        elif ((m := _FMT_CLOCK_WORD.match(sec, i)) or (m := _FMT_GENERAL.match(sec, i))
              or (m := _FMT_WEEKDAY.match(sec, i))):
            put("code", m.group(0))
            i = m.end()
        elif ch in "Ee" and sec[i + 1:i + 2] in ("+", "-"):
            put("code", sec[i:i + 2])       # 지수 — 그리는 것은 `_exponent_shown` 이 든다
            i += 2
        else:
            put("code" if ch in _FMT_CODE else "lit", ch)
            i += 1
    return out


#: 화면에 그려지는 날짜 구분자 (#187 ①) — 서식의 안 감싼 `/` 는 글자가 아니라 자리표라, 파일에는
#  로케일 중립 `/` 로 적히고 한국어 판 화면은 `-` 로 그린다(`yyyy/mm` → `2026-08`). 글자 그대로의
#  빗금은 `\/` 로 와서 `_parts` 가 글자 쪽으로 가른다(`mm\/dd\/yy` → `08/26/26`).
_DATE_SEP = "-"
#: 로케일이 그리는 내장 서식 — 서식 코드가 화면을 안 말하는 자리다 (#187 ①). 엑셀은 이 번호들을
#  뜻(「짧은 날짜」·「일반 날짜」)으로 들고 화면 꼴은 로케일이 정하는데, openpyxl 은 번호를 왼쪽
#  문자열(별명)로 풀어 넘긴다 — 곧이곧대로 조립하면 `08-26-26`, 화면은 `2026-08-26` 이다.
#  ⚠ 별명과 사람이 적은 틀을 가르는 것은 이스케이프다 — 엑셀은 글자 그대로의 붙임표·빗금을
#    `\-`·`\/` 로 적어, 안 감싼 별명은 사람이 적은 틀일 수 없다. 그래서 이 판정은 `_parts` 를 거치기
#    전의 날것 절에 대야 한다 — 거친 뒤에는 `mm\-dd\-yy` 와 안 갈린다.
#  진짜 엑셀 16.0 의 내장 날짜 서식 가운데 코드가 화면과 갈리는 것이 이 넷이다(17~21 은 맞는다).
#  15·16·22 도 자릿수 문제가 아니라 14 와 같은 별명이다 — 내장 15 는 사람이 `dd-mmm-yy` 를 쳤을 때
#  앉는데 저쪽은 `d-mmm-yy` 를 넘긴다.
#  오른쪽은 strftime 이 아니라 화면이 쓰는 서식 코드다 — strftime 의 달 이름은 돌리는 기계의
#  로케일을 타고, 코드로 두면 날짜 구분자도 `_DATE_SEP` 한 자리가 든다(그래서 `/` 로 적는다).
#  내장 47 은 이 표에 못 산다 — 문자열로는 손으로 친 `mmss.0` 과 못 가르므로 번호가 살아 있는 여는
#  길이 받는다(`_XL_BUILTIN_SUBSEC`).
_FMT_LOCALE_DATE = {
    "mm-dd-yy": "yyyy/mm/dd",                # 14 「짧은 날짜」
    "d-mmm-yy": "dd/mmm/yy",                 # 15 — 엑셀 화면 `05-Mar-26`
    "d-mmm": "dd/mmm",                       # 16 — 엑셀 화면 `05-Mar`
    "m/d/yy h:mm": "yyyy/mm/dd h:mm",        # 22 「일반 날짜」 — 엑셀 화면 `2026-03-05 9:07`
}
#: 읽개가 잃은 콜론 — 내장 47 (#187 ①). 저쪽 내장표는 명세의 낱말 `mmss.0` 을 드는데, 진짜 엑셀
#  16.0 은 47 을 `mm:ss.0` 으로 들고 그린다(`30:45.0`). 콜론 없는 `mmss.0` 을 손으로 친 사용자
#  서식(화면 `0703.2`)과 문자열로는 못 가르므로, 번호가 살아 있는 여는 길(`teach_openpyxl`)에서
#  47 만 갈아 끼운다.
_XL_BUILTIN_SUBSEC = {47: "mm:ss.0"}
#: 읽개가 영어판으로 아는 로케일 내장 서식 (#455) — 통화 5~8 · 음수 37~40 · 회계 41~44 는 번호의 뜻을
#  엑셀이 제 로케일로 든다. openpyxl 표는 영어판(`$` · 괄호 음수)이라, 맨 번호로 앉은 칸이 화면에 없는
#  `$46,261` · `(1)` 로 원문에 선다. 한국어 엑셀 16 은 37~40 을 맨 번호로 저장하고(5~8 · 41~44 는 코드째
#  적어 저쪽도 맞다) 다른 생산자는 어느 번호든 맨 번호로 적는다. 오른쪽은 한국어 엑셀 16 이 그 번호에
#  드는 코드 그대로다 — 맨 번호 칸을 열어 XML 스프레드시트(`Range.Value(11)`)와 저장본 `numFmt` 가
#  적은 것을 받았고, 그 코드로 그린 화면이 엑셀 화면과 같다. 잠긴 길(`xl_xmlss.format_code`)도 이 표로
#  `Currency`(8)를 푼다. 뜻이 파일이 아니라 읽는 쪽에 있는 것은 `_XL_BUILTIN_CJK` 와 같다 — 사내 엑셀이
#  한국어라는 전제다.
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
#: 읽개가 모르는 한중일 내장 서식 (#187 ①) — openpyxl 내장 표에는 0~22 · 37~49 만 있고 한중일
#  날짜·시각 대역(27~36 · 50~58)이 비어, 그 번호를 만나면 `General` 로 보고 셀 값을 `datetime` 이
#  아니라 `float` 로 넘긴다 — 화면이 `2026/08/26` 인 칸이 `46260.6046875` 로 앉는다. 날짜는
#  사실값이라 무결의 대상이다(`0225`). 한국어 엑셀에서 `yyyy/mm/dd` 를 치면 내장 55 가 되므로
#  사내 문서가 늘 이 길을 탄다.
#  심는 것은 엑셀이 부르는 이름이 아니라 우리 서식층이 화면과 같은 글자를 내는 틀이다 — 안 감싼
#  `/` 는 `_DATE_SEP` 로 그려지므로 빗금을 `\/` 로 박고, 안 감싼 `mm-dd-yy` 는 내장 14 의 별명이라
#  30 은 `\-` 로 박는다. 오른쪽 주석은 값 `2026-08-26 14:30:45` 를 진짜 엑셀 16.0(한국어)이 그린
#  화면이다.
#  뜻은 파일이 아니라 읽는 쪽이 든다 — 파일에는 번호만 앉고 로케일 표시가 없으므로, 이 표는 한국어
#  판의 화면이고 다른 로케일에서 만든 파일도 여기서는 이대로 그려진다. 다른 로케일 판의 화면은
#  아직 안 쟀다.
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
    """`_XL_BUILTIN_CJK`·`_XL_BUILTIN_SUBSEC`·`_XL_BUILTIN_KO` 를 openpyxl 내장 표에 심고, 접는 표를 거기 맞추고, 날짜 판정을 덧칠한다 — 부작용: 저쪽 모듈 상태 (#187 ① · #455).

    ⚠ 통합문서를 열기 전에, 칸에 서식을 걸기 전에 불러야 한다 — 저쪽은 `load_workbook` 안에서 날짜
    서식 목록을 미리 짜 두므로, 연 뒤에 심으면 서식 글자만 고쳐지고 값은 이미 `float` 로 굳어 있다.
    칸에 건 서식은 거는 그 자리에서 번호로 접혀, 건 뒤에 심으면 그 칸은 맨 번호로 적힌다(`_xl_keep_codes`).
    한중일 대역은 `setdefault` 로 심는다 — 잃은 것만 되돌린다는 것이 기계로 참이고, 저쪽이 이 대역을
    배우면 그쪽 값이 이기며 어긋나면 `pack_check` §13 이 운다. 덮는 것은 저쪽 값 자체가 화면과 다른
    번호뿐이다 — 콜론을 잃은 47 과 영어판 로케일 내장(`_XL_BUILTIN_KO`).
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

    접기는 파일에 맨 번호만 든 칸과 코드가 든 칸을 가르는 단 한 자리다. 저쪽은 영어판 내장 코드와 글자째 같은 코드를 번호로 접는다 —
    여는 길은 파일의 사용자 서식(`numFmt` 의 코드)을, 적는 길은 칸에 건 코드를, 이름 스타일을 적는 길도 같은 표로. 접은 번호는 읽을 때
    `BUILTIN_FORMATS` 로 다시 풀리는데, 덧칠이 그 번호의 코드를 바꿨으면 파일에 적힌 코드(`#,##0_);(#,##0)` — 화면 `(46,261)`)가 한국어
    내장 코드(`#,##0;\\-#,##0` — `-46,261`)로 뒤바뀐다. 그래서 「접은 번호가 같은 코드로 읽히는」 줄만 남긴다 — 맨 번호만 든 칸은
    접기를 안 거쳐 여전히 한국어 판으로 읽히고, 코드가 든 칸은 사용자 서식 번호(164 부터)에 제 코드째 남는다. 걷는 것은 덮은 번호
    (`_XL_BUILTIN_KO` · `_XL_BUILTIN_SUBSEC`)의 영어판 코드뿐이다 — 손으로 친 `mmss.0` 도 47 로 접히지 않고 제 화면으로 남는다.
    줄을 더하지는 않는다 — 한국어 코드를 맨 번호로 적어도 읽는 글은 같다.

    ⚠ 접는 자리 셋(`stylesheet` 여는 길 · `styleable` 적는 길 · `named_styles` 이름 스타일)이 `numbers` 의 한 딕셔너리를 이름으로 함께
    쥐어 제자리에서 걷는다 — 새 딕셔너리로 갈아 끼우면 `numbers` 만 바뀌고 접는 자리들은 옛 표를 그대로 쓴다. 맨 번호 칸이 든 검체를 openpyxl 로 굽는 쪽은
    덧칠 전에 굽거나 번호를 바로 건다 — 덧칠 뒤에는 영어판 코드를 걸어도 번호로 안 접힌다.
    """
    from openpyxl.styles import numbers as _numbers

    folds, codes = _numbers.BUILTIN_FORMATS_REVERSE, _numbers.BUILTIN_FORMATS
    for code in [c for c, fmt_id in folds.items() if codes.get(fmt_id) != c]:
        del folds[code]


#: `_xl_teach_is_date` 가 덧칠한 자에 다는 표식 — 두 번 덧칠하지 않으려고 단다.
_XL_DATE_TAUGHT = "_atelier_is_date"


def _xl_teach_is_date():
    """openpyxl `stylesheet.is_date_format` 을 덧칠해 서식의 첫 절을 따옴표를 알고 가르고, 요일만 부르는 서식도 날짜로 읽게 한다 — 부작용: 저쪽 모듈 상태 (#187 ①).

    칸 값의 갈래를 정하는 것은 여는 길에 짜는 목록 하나(`wb._date_formats`)라 덧칠할 자리도 이
    하나다 — `cell.Cell.is_date` 는 값의 갈래를 안 정한다. 두 구멍을 메운다.

    - 저쪽은 첫 절을 `fmt.split(";")` 로 덮어놓고 가른다 — 따옴표 안 `;`(`"x;y" yyyy-mm-dd`)에서 첫
      절이 `"x` 로 잘려 날짜를 놓치고 칸이 시리얼 수로 온다. 첫 절은 `_sections`(`shown` 이 그리는 그
      자)로 가르고, 따옴표 · 이스케이프를 걷은 뒤 저쪽 판정에 넘긴다 — 걷지 않으면 저쪽이 다시 `;` 로
      자른다. 그래서 저쪽이 잘린 조각의 글자(`"d;"0` 의 `d`)를 날짜 코드로 읽던 오판도 함께 바로선다
    - 저쪽은 `y`·`m`·`d`·`h`·`s` 로만 날짜를 가려 요일만 부르는 서식(`aaa`·`(aaa)`)이 시리얼 수로
      온다. ⚠ 낱자 `a` 를 더하는 식으로는 못 고친다 — `General` 에 `a` 가 있어 서식 없는 칸이 전부
      날짜로 뒤집힌다. 그래서 `_parts` 로 갈라 따옴표 · 이스케이프 밖에 선 셋 이상의 `a` 만 센다

    표식(`_XL_DATE_TAUGHT`)으로 두 번 덧칠하지 않는다 — 열 때마다 껍질이 쌓여 재귀가 깊어진다.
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


#: 달·요일 이름은 영문 고정이다(`mmm-yy` → `Aug-26` · `dddd` → `Wednesday`). ⚠ `strftime("%b")` 를
#  쓰면 돌리는 기계의 로케일을 타서 같은 파일이 기계마다 다른 원문을 낸다.
_MONTH_NAMES = ("January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December")
_DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday",
              "Friday", "Saturday", "Sunday")
#: 요일 코드가 그리는 한국어 이름 — `aaa` 가 짧은 쪽, `aaaa` 가 긴 쪽 (#187 ① · `_FMT_WEEKDAY`).
#  `_DAY_NAMES` 와 따로 둔다 — 저쪽은 `ddd`·`dddd` 몫이고 엑셀이 한국어 판에서도 영문으로 그린다.
_DAY_NAMES_KO = ("월", "화", "수", "목", "금", "토", "일")
#: 일본어 요일 낱자 — `[$-411]` 이 부른다. 엑셀에서 잰 것은 수요일(`水`·`水曜日`) 하나고 나머지는
#  요일 순환으로 채웠다(`0225` 의 결 — 안 잰 것은 안 쟀다고 적는다).
_DAY_NAMES_JA = ("月", "火", "水", "木", "金", "土", "日")
#: 로케일 토큰이 고르는 요일 이름 표 — 요일마다 `(짧은꼴, 긴꼴)` (#187 ⓑ). `[$-LCID]` 는 이름 표를
#  고르는 코드라(`[$-409]aaa`→`Wed` · `[$-411]aaaa`→`水曜日` · `[$-412]dddd`→`수요일`) `aaa` 무리도
#  `ddd` 무리도 따른다. 토큰이 없으면 `aaa` 는 한국어, `dddd` 는 영어다. 표에 없는 LCID(`[$-404]`
#  등)는 표를 지어내지 않고 기본 표로 그린다 — 그 로케일 판에서 잰 뒤에 줄을 더한다(`0225`).
_DT_LOCALE_DAYS = {
    "409": tuple((n[:3], n) for n in _DAY_NAMES),
    "411": tuple((n, n + "曜日") for n in _DAY_NAMES_JA),
    "412": tuple((n, n + "요일") for n in _DAY_NAMES_KO),
}
#: 한중일 로케일의 `mmm` 은 달 이름이 아니라 맨 숫자다(`[$-411]mmm`·`[$-412]mmm` → `8`). `mmmm`
#  이상은 아직 안 쟀다 — 기본(영문 이름)으로 그린다.
_DT_BARE_MONTH = ("411", "412")
#: 0일의 좌표 — (연, 월, 일, 요일) (#187 ①). 시각만 든 값(시리얼 < 1)에 날짜 코드가 불리면 엑셀은
#  1900-01-00 토요일을 그린다(`mm-dd-yy` → `1900-01-00` · `d` → `0` · `aaa` → `토` · `mmm` → `Jan`).
#  `datetime` 은 일 0 을 못 담아 조립기(`_drawn_dt`)가 이 좌표로 그린다.
_DAY0_DATE = (1900, 1, 0, _DAY_NAMES.index("Saturday"))
#: 날짜·시각 서식의 낱 토큰 — 같은 글자가 이어진 만큼이 한 코드다(`mm` 과 `m` 은 다르다). 경과
#  시간(`[h]`)은 괄호째 한 토큰이라 맨 앞에서 문다 — 안 그러면 `h` 가 누적이 아니라 시계 시로
#  읽힌다. 맨 끝 `.` 은 나머지 한 글자라 어느 자리에서도 하나는 물어 제자리걸음이 없다.
_DT_TOKEN = re.compile(rf"\[[hms]{{1,2}}\]|{_FMT_CLOCK_WORD.pattern}|y+|m+|d+|h+|s+|"
                       rf"{_FMT_WEEKDAY.pattern}|.", re.I | re.S)
#: 날짜·시각을 부르는 코드의 머리글자 — `AM/PM`·`A/P` 는 낱말이라 따로 문다.
#  ⚠ 집합이라야 한다 — 문자열이면 `"" in _DT_HEADS` 가 참이라 괄호를 벗겨 빈손이 된 토큰이 날짜
#    코드로 읽힌다.
_DT_HEADS = set("ymdhsa")


def _dt_head(text):
    """토큰의 머리글자 — 경과 시간의 괄호는 벗긴다 (`[h]` → `h`)."""
    return text.strip("[]")[:1].lower()


def _dt_code(kind, text):
    """토큰 `(kind, text)` 가 날짜·시각을 부르는 코드인가 — bool. 글자와 그 밖의 코드는 아니다.

    경과 시간 `[h]` 는 괄호를 벗겨 머리를 본다(`_dt_head`). `a` 는 `_DT_WEEKDAY_MIN` 자부터 코드다 —
    ⚠ `_parts` 에만 문턱을 세워 두면 안 걸린다: 이 층은 코드 덩이를 낱자까지 다시 쪼개, `General` 의
    `a` 한 자가 요일로 읽혀 `Gener수요일l` 이 앉는다.
    """
    if kind != "code":
        return False
    if text.lower() in _DT_CLOCK_WORDS:         # `AM/PM`·`A/P` 도 머리가 `a` 다 — 먼저 문다
        return True
    if _dt_head(text) == "a":
        return len(text) >= _DT_WEEKDAY_MIN
    return _dt_head(text) in _DT_HEADS


def _dt_tokens(parts):
    """`_parts` 가 가른 `parts` 를 날짜·시각 토큰 `(갈래, 글자)` 목록으로 편다 (#187 ①).

    코드 덩이만 `_DT_TOKEN` 으로 쪼갠다. 글자(`lit`)와 로케일 토큰(`loc`)은 통째로 한 토큰이다 —
    쪼개면 작성자가 적은 글자가 코드로 읽혀 화면에 없던 숫자가 앉고, LCID 가 낱자로 흩어진다.
    """
    out = []
    for kind, text in parts:
        if kind != "code":
            out.append((kind, text))
            continue
        i = 0
        while i < len(text):
            m = _DT_TOKEN.match(text, i)
            out.append((kind, m.group(0)))
            i = m.end()
    return out


def _dt_minute(toks, i):
    """`toks[i]` 의 `m` 이 분인가 — bool. 엑셀 규약: 앞의 날짜·시각 코드가 `h` 이거나 뒤의 것이 `s` 면 분이다.

    사이에 낀 글자는 건너뛰고 코드끼리 본다 — `h"시"mm"분"` 의 `mm` 도 분이다.
    """
    back = next((t for k, t in reversed(toks[:i]) if _dt_code(k, t)), "")
    fore = next((t for k, t in toks[i + 1:] if _dt_code(k, t)), "")
    return _dt_head(back) == "h" or _dt_head(fore) == "s"


#: 초 뒤에 붙는 소수 자리 — `ss.0`·`ss.00` (#187 ①). `.` 과 `0` 은 둘 다 서식 코드 글자라 따로 안
#  물면 소수 초를 잃는다(엑셀 `03.25` 가 `03.00` 으로).
_DT_SUBSEC = re.compile(r"\.(0+)$")
#: 소수 초의 동수 반올림 방향 — 명세에 없고 엑셀에서 잰 값이다 (#187 ①). 한 자리 동수(`.05` …
#  `.95`)는 전부 내려가고, 동수가 아닌 값은 보통 반올림과 같다. 두 자리 동수에서는 이 규칙과
#  갈린다(`.005 .015 .025` 는 올라가고 `.045` 는 내려간다) — 밀리초 아래에서 엑셀이 무엇을 보는지는
#  밖에서 못 읽어, 거기까지는 이 규칙이 답하지 않는다 — 판정은 `pack_check` §13 의 한 자리 동수만 문다.
_DT_SUBSEC_ROUND = decimal.ROUND_HALF_DOWN


def _subsec_tail(toks, i):
    """`toks[i]`(`ss`) 바로 뒤에 붙어 소수 초를 이루는 토큰 글자 목록 — 그리는 쪽이 삼킬 만큼이다."""
    tail = []
    for k2, t2 in toks[i + 1:]:
        if k2 != "code" or not set(t2) <= set(".0"):
            break
        tail.append(t2)
    return tail


def _subsec_digits(toks):
    """토큰 열 `toks` 가 부른 초의 소수 자릿수 — 안 불렀으면 None (#187 ①).

    `ss` 바로 뒤에 `.0`·`.00` 이 붙은 꼴만 문다 — 토큰은 `ss` · `.` · `0` 으로 갈려 오므로 그것들이
    이어져야 소수 초다(`_subsec_tail`).
    """
    for i, (kind, text) in enumerate(toks):
        if not (_dt_code(kind, text) and _dt_head(text) == "s"):
            continue
        if m := _DT_SUBSEC.match("".join(_subsec_tail(toks, i))):
            return len(m.group(1))
    return None


def _subsec_carry(us, digits):
    """마이크로초 `us` 를 소수 `digits` 자리로 굴린다 — `(그릴 글자, 초를 올릴까)` (#187 ①).

    올림은 초 밖으로 번진다(`23:59:59.999` 가 `ss.0` 에서 다음 날 `0:00:00.0`) — 그래서 부르는
    쪽은 토큰마다 따로 굴리지 않고 값 자체를 먼저 굴린 뒤 그린다.
    """
    step = decimal.Decimal(1).scaleb(-digits)
    frac = (decimal.Decimal(us) / 1000000).quantize(step, rounding=_DT_SUBSEC_ROUND)
    if frac >= 1:
        return f".{'0' * digits}", True
    return f"{frac:.{digits}f}"[1:], False


def _dt_whole_second(value):
    """날짜·시각 값 `value` 를 초 단위로 반올림한 값 — 서식이 소수 초를 안 불렀을 때 (#187 ⓒ).

    엑셀은 마이크로초를 자르지 않고 반올림한다(`9:07:59.999`+`h:mm:ss` → `9:08:00`). 올림은 위
    단위로 번지고 표시 범위를 넘으면 말없이 감긴다(`0:59:59.999`+`mm:ss` → `00:00`) — 여기서는
    값만 굴리고, 감김은 안 부른 단위를 안 그리는 그리기가 낸다(`ss.0` 쪽 `_subsec_carry` 와 한 기전).
    눈금은 분·시가 아니라 초다 — `14:30:45`+`h:mm` 은 `14:30` 이고, `9:07:59.9`+`h:mm` 의 `9:08` 은
    초 올림이 분으로 번진 것이다. 동수(.5초)는 `_DT_SUBSEC_ROUND` 와 같이 내려가며, 내림은 자름이
    곧 내림이라 덧셈이 없다. 시각만 든 값은 날짜가 없어 넘친 몫이 감긴다(`23:59:59.9` → `0:00:00`).
    """
    lift = _second_lift(getattr(value, "microsecond", 0))
    if not lift:
        return value                            # 내림 — 안 그리는 것으로 이미 내려가 있다
    return _dt_shift(value, datetime.timedelta(microseconds=lift))


def _second_lift(us):
    """초 아래 마이크로초 `us` 를 초로 반올림할 때 보탤 마이크로초 — 내리면 0. 동수(.5초)는 내린다 (#187 ⓒ)."""
    return 1000000 - us if 2 * us > 1000000 else 0


def _dt_shift(value, delta):
    """날짜·시각 값 `value` 를 `delta` 만큼 옮긴 값 — 시각만 든 값은 날짜 하나를 빌려 옮기고 시각만 되집는다.

    `datetime.time` 은 `timedelta` 를 못 받는다. 자정을 넘으면 시각이 감기고 0일은 0일로 남는다.
    """
    if isinstance(value, datetime.time):
        return (datetime.datetime.combine(datetime.date.min, value) + delta).time()
    return value + delta


def _drawn_dt(value, sec, parts):
    """날짜·시각 값 `value` 를 절 `sec`(그 `_parts` 가 `parts`)이 부른 만큼만 그린 글자 — 날짜·시각 코드가 없으면 None.

    부른 코드만 그린다 — `yyyy` 는 `2026`, `dddd` 는 `Wednesday` 다. 안 부른 글자를 그리면 화면에
    없던 글자가 원문에 앉는다(감춘 셀 #168 ② 와 같은 뿌리). None 이면 부르는 쪽 갈래로 간다 —
    `General` 이 여기서 날짜로 새면 안 된다.
    """
    # 별명이 먼저다 — 내장 14·15·16·22 는 뜻이라, 걸리면 화면이 쓰는 코드로 갈아 끼우고 아래 조립을
    #   그대로 태운다(조립기를 두 벌 두지 않는다).
    alias = _FMT_LOCALE_DATE.get((sec or "").strip().lower())
    if alias:
        parts = _parts(alias)
    toks = _dt_tokens(parts)
    if not any(_dt_code(k, t) for k, t in toks):
        return None
    # 로케일 토큰 — 이름 표를 고른다 (#187 ⓑ · `_DT_LOCALE_DAYS`). 화면엔 안 그린다.
    loc = next((t for k, t in toks if k == "loc"), "")
    # 12시간제는 `AM/PM` 이 부를 때만이다 — 없으면 `h` 도 24시간으로 그린다.
    ampm = any(_dt_code(k, t) and t.lower() in _DT_CLOCK_WORDS for k, t in toks)
    # 값을 먼저 굴린다 — 올림이 초·분·시·날짜로 번진다. 소수를 안 불렀어도 초 단위로 굴린다 (#187 ⓒ).
    sub, digits = "", _subsec_digits(toks)
    if digits is not None:
        sub, carry = _subsec_carry(getattr(value, "microsecond", 0), digits)
        if carry:
            value = _dt_shift(value, datetime.timedelta(seconds=1))
    else:
        value = _dt_whole_second(value)
    # 날짜만 든 값(`datetime.date`)에는 시·분·초가 없다 — 서식이 불러도 0 으로 든다.
    hour24 = getattr(value, "hour", 0)
    hour = (hour24 % 12 or 12) if ampm else hour24
    # 시각만 든 값(`datetime.time`)에는 연·월·일이 없다 — 날짜 코드가 불리면 0일을 그린다(`_DAY0_DATE`).
    year, month, day, wday = (_DAY0_DATE if isinstance(value, datetime.time)
                              else (value.year, value.month, value.day, value.weekday()))
    out, eaten = [], -1
    for i, (kind, text) in enumerate(toks):
        low, wide = text.lower(), len(text)
        if i <= eaten:
            continue                            # 소수 초가 이미 삼킨 `.`·`0`
        if kind == "loc":
            continue                            # 로케일 토큰 — 표만 고르고 화면에는 없다
        if not _dt_code(kind, text):
            # 글자는 그대로, 날짜 구분자만 화면 꼴로 바꾼다. 나머지 코드(`:`·`.`)는 통과.
            out.append(_DATE_SEP if kind == "code" and text == "/" else text)
        elif low in _DT_CLOCK_WORDS:
            mark = "PM" if hour24 >= 12 else "AM"
            out.append(mark if low == "am/pm" else mark[:1])
        elif _dt_head(text) == "a":             # 요일 — `aaa` 는 `목`, `aaaa` 는 `목요일`
            short, full = (_DT_LOCALE_DAYS.get(loc)
                           or _DT_LOCALE_DAYS["412"])[wday]
            out.append(short if wide == 3 else full)
        elif low[0] == "y":
            out.append(f"{year % 100:02d}" if wide <= 2 else f"{year:04d}")
        elif low[0] == "m" and _dt_minute(toks, i):
            out.append(f"{getattr(value, 'minute', 0):0{min(wide, 2)}d}")
        elif low[0] == "m":
            if wide == 3 and loc in _DT_BARE_MONTH:
                out.append(f"{month}")          # 한중일 로케일 — 이름이 아니라 맨 숫자다
            else:
                name = _MONTH_NAMES[month - 1]
                out.append(name[:1] if wide >= 5 else name if wide == 4
                           else name[:3] if wide == 3 else f"{month:0{wide}d}")
        elif low[0] == "d":
            if wide >= 3:                       # 요일 — `ddd` 무리도 로케일 토큰을 따른다
                short, full = (_DT_LOCALE_DAYS.get(loc)
                               or _DT_LOCALE_DAYS["409"])[wday]
                out.append(full if wide >= 4 else short)
            else:
                out.append(f"{day:0{wide}d}")
        elif low[0] == "h":
            out.append(f"{hour:0{min(wide, 2)}d}")
        else:                                   # `s` — 초
            out.append(f"{getattr(value, 'second', 0):0{min(wide, 2)}d}")
            if sub:
                out.append(sub)                 # `.` 과 `0` 을 대신 그린다
                eaten = i + len(_subsec_tail(toks, i))
    return "".join(out)


def _drawn_elapsed(value, parts):
    """경과 시간 `value`(`timedelta`)를 `[h]:mm` 꼴 서식 `parts` 대로 그린 글자 — 괄호 친 코드가 없으면 None (#187 ①).

    괄호 친 첫 단위가 24시간을 넘겨 누적한 전체를 받고, 뒤따르는 `mm`·`ss` 는 그 단위 안에서
    남은 만큼만 그린다(1.5625일 → `[h]:mm` 은 `37:30` · `[mm]:ss` 는 `2250:00` · `[ss]` 는
    `135000`). 파이썬 낱말(`1 day, 13:30:00`)을 그대로 싣지 않는다 — 사람이 쓴 글자가 아니다
    (`0225`). 음수는 엑셀이 칸을 `#` 으로 채우지만 그것은 칸 너비가 정하는 화면 정렬이라, 부호를
    앞에 달아 값을 살린다.
    """
    toks = _dt_tokens(parts)
    lead = next((t for k, t in toks if _dt_code(k, t) and t.startswith("[")), None)
    if lead is None:
        return None
    sign = "-" if value < datetime.timedelta(0) else ""
    total_us = abs(value) // datetime.timedelta(microseconds=1)
    sub, digits = "", _subsec_digits(toks)
    if digits is not None:
        sub, carry = _subsec_carry(total_us % 1000000, digits)
        total_us += (1000000 if carry else 0) - total_us % 1000000
    else:
        # 안 부른 소수도 초로 굴린다 (#187 ⓒ · `_second_lift`) — 내림은 아래 `// 1000000` 이 하므로
        #   올림 몫만 보탠다.
        total_us += _second_lift(total_us % 1000000)
    secs = total_us // 1000000
    # 괄호 친 단위가 전체를 받고 남은 것이 아래 단위로 내려간다 — `[h]` 뒤에는 분·초, `[m]` 뒤에는 초.
    step = {"h": 3600, "m": 60}.get(_dt_head(lead), 1)
    piled, rest = divmod(secs, step)
    hour, rem = divmod(rest, 3600)
    minute, second = divmod(rem, 60)
    out, eaten = [], -1
    for i, (kind, text) in enumerate(toks):
        wide = len(text.strip("[]"))
        if i <= eaten:
            continue
        if kind == "loc":
            continue                            # 로케일 토큰 — 경과 표시엔 그릴 것이 없다
        if not _dt_code(kind, text):
            out.append(text)
        elif text.startswith("["):
            out.append(f"{piled:0{wide}d}")
        elif _dt_head(text) == "h":
            out.append(f"{hour:0{min(wide, 2)}d}")
        elif _dt_head(text) == "m":
            out.append(f"{minute:0{min(wide, 2)}d}")
        else:                                   # `s` — 남은 초
            out.append(f"{second:0{min(wide, 2)}d}")
            if sub:
                out.append(sub)
                eaten = i + len(_subsec_tail(toks, i))
    return sign + "".join(out)


#: 분수 서식의 분자/분모 — 코드 덩이 하나가 통째로 이 꼴이라야 분수다 (#187 ④). `/` 는 날짜
#  구분자(`yyyy/mm`)·`AM/PM` 에도 있으므로 앞뒤가 자릿수 코드(`0#?`)일 때만 문다. 분모가 비는
#  꼴(`?/`)은 `# ?/8` 처럼 분모가 숫자로 박힌 서식이다 — `8` 은 곁 `lit` 로 갈려 와 `_fraction_at` 이
#  마저 본다.
_FMT_FRACTION = re.compile(r"([0#?]+)/([0#?]*)$")

#: 지수(과학) 표기 — 가수·지수부를 한 번에 문다 (#355). `_parts` 가 `E+`·`E-` 를 코드로 갈라 지수는
#  늘 코드 덩이 하나 안에 든다. `E` 뒤의 부호는 서식이다 — `E+` 는 양수 지수에 `+` 를 붙이고 `E-` 는
#  안 붙인다(`0.00E-00` 의 12345 는 `1.23E04`). 소문자 `e` 는 엑셀이 서식으로 안 받아 안 문다.
_FMT_EXPONENT = re.compile(r"([0#?]*)(?:\.([0#?]*))?E([+-])([0#?]+)")

#: 천단위 구분 — 자릿수 코드 사이의 쉼표다(`#,##0`). 분수의 정수부(`_fraction_shown`)와 자릿수
#  그리기(`shown`)가 같은 자로 묻는다. 뒤에 숫자 코드가 없는 쉼표는 축약이다(`shown`).
_FMT_GROUPED = re.compile(r"[0#?],[0#?]")


def _fraction_at(parts):
    """`_parts` 목록 `parts` 에서 분수 자리 — `(분수 덩이 index, 분모, 분모 자릿수, 분모를 삼킨 마지막 덩이, 나머지)`, 없으면 None (#187 ④).

    분모는 `?/?`·`??/??` 처럼 자릿수만 열어 둔 꼴이면 None(그 자릿수 안에서 가장 가까운 분수를
    고른다), `# ?/8` 처럼 박혀 있으면 그 수다. 대분수인가는 엑셀 규칙대로 빈칸이 가른다(`# ?/?` 는
    `1 1/2`, `#?/?` 는 `3/2`) — 빈칸은 `lit` 로 갈려 오므로 앞에 코드 덩이가 따로 서 있으면 대분수다.
    ⚠ 박힌 분모는 여러 덩이로 쪼개져 온다 — `0` 만 코드라 `100` 이 `1`(글자)과 `00`(코드)으로 갈려,
    한 덩이만 보면 분모가 `1` 이 되어 분수가 정수로 접힌다. 그래서 숫자가 이어지는 동안 모은다.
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
        while j < len(parts):
            if parts[j][0] == "loc":
                break                     # 로케일 토큰의 LCID 숫자는 분모가 아니다
            d = re.match(r"\d+", parts[j][1])
            if not d:
                break
            den, rest, j = den + d.group(0), parts[j][1][d.end():], j + 1
            if rest:
                break                     # 이 덩이에 글자가 남았다 — 분모는 여기까지
        if den and int(den):
            return i, int(den), 0, j - 1, rest
    return None


def _ratio(value, den, digits):
    """`value` 에 엑셀이 고르는 (분자, 분모) — 분모 `den` 이 박혀 있으면 그 분모로, 열려 있으면 `digits` 자리 안의 가장 가까운 분수.

    가장 가까운 분수는 `fractions` 의 `limit_denominator` 가 든다 — 엑셀과 같은 답이다(`?` 하나면
    `0.05` 가 0 으로 접히고, `??` 면 `1/20`, `???` 면 `0.14159` 가 `16/113`).
    """
    if den:
        return int(_round(value, 0, den)), den
    approx = fractions.Fraction(value).limit_denominator(max(1, 10 ** digits - 1))
    return approx.numerator, approx.denominator


def _fraction_shown(value, parts, at, lead=""):
    """`value` 를 분수 서식 `parts` 대로 그린 글자 — `at` 은 `_fraction_at` 의 답, `lead` 는 정수부 앞에 앉을 부호 (#187 ④ · `0225`).

    `?` 가 남기는 빈칸은 안 그린다 — 칸 안에서 분수선을 맞추는 자리맞춤이라 `_`·`*` 와 같은 화면
    정렬이다. 정수부와 분수 사이의 글자는 가름표라 한쪽이 비면 안 그리고, 밖에 선 글자(`"약 "`·
    `"개"`)는 그대로 온다.
    """
    i, den, digits, end, rest = at
    head = next((j for j, (k, _t) in enumerate(parts) if k == "code"), None)
    if head is not None and head >= i:
        head = None                       # 한 덩이 — 가분수다 (`?/?` → `3/2`)
    # 분수의 부호는 정수부 자리(`lead`)에 앉는다 — `# ?/?` 의 −0.5 는 `- 1/2` 로 가름표 빈칸이 산다.
    v = decimal.Decimal(str(abs(value)))
    if head is None:
        p, q = _ratio(v, den, digits)
        whole_text, frac_text = "", f"{lead}{p}/{q}"
    else:
        code = parts[head][1]
        whole = int(v)
        p, q = _ratio(v - whole, den, digits)
        if p and p == q:                  # 분수가 1 로 올라서면 정수로 올린다 (`# ?/2` · 1.99 → `2`)
            whole, p = whole + 1, 0
        frac_text = f"{p}/{q}" if p else ""
        # 정수부 0 은 `0` 코드면 늘 그리고, `#`·`?` 면 분수가 있을 때만 감춘다 — 분수까지 비면 칸이
        #   통째로 사라지므로 그때는 `0` 을 그린다.
        shown = whole or not frac_text or "0" in code
        text = f"{whole:,}" if _FMT_GROUPED.search(code) else f"{whole}"
        whole_text = f"{lead}{text}" if shown else lead
    drawn = []
    for j, (kind, text) in enumerate(parts):
        if kind == "loc":
            continue                      # 로케일 토큰 — 이름 표 몫이라 여기 그릴 것이 없다
        if j == i:
            drawn.append(frac_text)
        elif i < j <= end:
            if j == end and rest:
                drawn.append(rest)        # 분모를 떼어낸 나머지 (`# ?/8"개"` 의 `개`)
        elif kind == "code":
            if j == head:
                drawn.append(whole_text)
        elif head is not None and head < j < i and not (whole_text and frac_text):
            continue                      # 가를 것이 없는 가름표
        else:
            drawn.append(text)
    return "".join(drawn)


def _exponent_at(parts):
    """`_parts` 목록 `parts` 에서 지수 자리 — `(덩이 index, 가수 정수부 폭, 가수 소수 자릿수, 지수 부호 코드, 지수부 폭)`, 없으면 None (#355)."""
    for i, (kind, text) in enumerate(parts):
        if kind == "code" and (m := _FMT_EXPONENT.search(text)):
            return i, len(m.group(1)), len(m.group(2) or ""), m.group(3), len(m.group(4))
    return None


def _exponent_shown(value, parts, at, lead=""):
    """`value` 를 지수 서식 `parts` 대로 그린 글자 — `at` 은 `_exponent_at` 의 답, `lead` 는 앞에 붙일 부호 (#355 · 결정 0266).

    원시값이 아니라 그린다 — 자릿수 셈에 태우면 `E+00` 만 버리고 `0.00` 을 먹어 `12345` 가
    `12345.00` 이라는 지어낸 수가 되고, COM 길(결정 0264)이 같은 칸을 `1.23E+04` 로 내므로 봉투가
    DRM 이냐에 따라 값이 갈린다. 규칙은 명세가 아니라 엑셀 COM 화면(`Range.Text`)에서 거꾸로 읽었다:

    ① 가수 소수 자릿수는 소수점 뒤 코드 수다 (`0.00`→2 · `0`→0)
    ② 가수 정수부 폭이 지수를 그 배수로 맞춘다 — `##0.0E+0` 의 `12345` 는 `12.3E+3`(공학 표기)
    ③ 지수부 폭 — `E+00`→2자리 영채움 · `E+000`→3자리 · `E+0`→채움 없음
    ④ `E+` 는 양수 지수에 `+` 를 붙이고 `E-` 는 안 붙인다 — 음수 지수는 둘 다 `-`
    ⑤ 값의 음수 부호는 `shown` 이 떼어 `lead` 로 준다
    ⑥ 소수부가 `#` 뿐이면 점이 남는다 — `#.##E+00` 의 `0` 은 `0.E+00`

    거꾸로 읽은 규칙이라 잰 서식 밖에서 틀릴 수 있다. 작성자가 적은 글자는 제자리에 둔다(`0225`).
    """
    i, int_w, dec_w, sign_code, exp_w = at
    dec = decimal.Decimal(str(value))
    if dec.is_zero():
        exp = 0
    else:
        # ② 정수부 폭의 배수로 지수를 내린다(폭 1이면 가수 1자리).
        # ⚠ 파이썬 `%` 가 음수에서도 바닥으로 내리는 것(`-4 % 3 == 2`)이 여기 필요한 것이다 — 부호마다
        #   갈라 보정하면 `0.00012345` 가 `123.5E-6` 아닌 `0.1E-3` 이 된다.
        step = max(int_w, 1)
        exp = dec.copy_abs().adjusted()
        exp -= exp % step
    mant = dec.scaleb(-exp)
    # 반올림이 가수 폭을 넘기면(`9.99…E+3` → `10.00E+3`) 엑셀처럼 지수를 한 칸 올려 다시 그린다.
    q = _round(mant, dec_w, decimal.Decimal(1))
    if q.copy_abs() >= decimal.Decimal(10) ** max(int_w, 1):
        exp += max(int_w, 1)
        q = _round(dec.scaleb(-exp), dec_w, decimal.Decimal(1))
    body = f"{q}"
    if dec_w == 0 and "." in body:
        body = body.split(".", 1)[0]
    m = _FMT_EXPONENT.search(parts[i][1])
    int_code, frac_code = m.group(1) or "", m.group(2) or ""
    # ⑥ 소수부가 `#` 뿐이면 없는 자리는 안 보이는데 점은 남는다(`0.E+00`).
    if dec_w and "." in body:
        if "0" not in frac_code:
            body = body.rstrip("0")
    elif dec_w and "." not in body:
        body += "."
    # 정수부 채움은 코드 글자마다 뜻이 다르다.
    #   · `0` — 그 자리는 늘 선다(`000.0E+0` 의 `1` 은 `001.0E+0` · `##0` 은 안 채워 `1.0E+0`)
    #   · `?` — 자리를 빈칸으로 잡는다(`??0.0E+0` 의 `1` 은 `  1.0E+0`)
    #   · `#` — 없는 자리를 안 채운다
    # 0 값만은 코드 글자와 무관하게 전체 폭을 `0` 으로 채운다(`##0.0E+0`·`###.0E+0` 의 0 은 `000.0E+0`).
    head = body.split(".", 1)[0]
    if dec.is_zero():
        pad, fill = len(int_code), "0"
    else:
        zeros, marks = int_code.count("0"), int_code.count("?")
        pad, fill = (len(int_code), " ") if marks else (zeros, "0")
    if pad > len(head):
        body = head.rjust(pad, fill) + body[len(head):]
    # ③④ 지수부 — 폭만큼 영으로 채우고, 부호는 서식이 정한다.
    exp_sign = "-" if exp < 0 else ("+" if sign_code == "+" else "")
    drawn = f"{body}E{exp_sign}{abs(exp):0{exp_w}d}"
    # 작성자가 적은 글자를 제자리에 — 숫자는 지수 덩이가 선 자리에 앉는다.
    out = []
    for j, (kind, text) in enumerate(parts):
        if j == i:
            out.append(drawn)
        elif kind == "lit":
            out.append(text)
    return lead + "".join(out)


def _text_shown(value, secs):
    """글자 값 `value` 를 절 목록 `secs` 대로 그린 글자 — 엑셀은 글자에 서식을 거의 안 입힌다 (#187 ㉡).

    엑셀(16.0)의 규칙은 셋이다 —

    - 절이 넷 이상이면 넷째가 글자 몫이라 그것을 쓴다 (`…;"ZERO";"TXT"` → `TXT`)
    - 절이 둘·셋이면 서식을 무시하고 글자를 그대로 그린다 (`[>100]"BIG";"SMALL"` 에 `abc` → `abc`)
    - 절이 하나면 글자 자리표 `@` 가 있을 때만 글자를 꾸민다 (`"앞"@"뒤"` → `앞abc뒤`)

    첫 절을 태우면 리터럴만 든 절이 셀 글자를 딴 글자로 바꾼다(`abc` → `BIG`) — 유실과 같다(`0225`).
    """
    sec = secs[3] if len(secs) >= 4 else secs[0] if len(secs) == 1 else None
    if sec is None:
        return value
    parts = _parts(sec)
    codes = [t for k, t in parts if k == "code"]
    if len(secs) < 4 and "@" not in "".join(codes):
        return value                      # 글자 자리표가 없는 절은 글자를 안 꾸민다
    # 자리표마다 앉는다 — `@@` 는 `abcabc` 다.
    drawn = [text if kind == "lit" else value * text.count("@") for kind, text in parts]
    # 넷째 절이 리터럴만 들면(`"TXT"`) 그 글자가 셀 글자를 대신한다 — 엑셀이 그렇게 그린다.
    return "".join(drawn)


def shown(value, fmt):
    """셀 값 `value` 를 서식 `fmt` 대로, 사용자가 화면에서 본 글자로 낸다 — 빈 칸(None)은 빈 글자.

    원시값이 아니라 보이는 값을 쓴다 — 뽑은 글자를 그대로 무결 대조에 태우므로 기준이 사용자 눈이어야
    한다(화면 `87.5%` 인 셀이 `0.875` 로 실리면 원문이 바뀐 것이다). 바깥 바퀴 없이 여기서 짓는
    까닭은 결정 `0220` 이 든다 — **이 층을 지우려거든 그것부터 읽는다.**

    - 작성자가 글자로 적은 것(통화 기호·단위·음수 괄호)은 그린다 — 꾸밈이 아니라 뜻이다(`0225` · `_parts`)
    - 못 읽는 코드(자리맞춤 `_-* ` 따위)는 안 그린다 — 틀린 값이 아니라 덜 꾸민 값이다
    - 자릿수·배율은 엑셀과 같은 자로 센다(`_round`) — 어긋나면 덜 꾸민 값이 아니라 다른 값이다
    - 절을 먼저 가른다(#168 · `_sections`) — 감춤(`;;;`)과 축약 쉼표(`#,##0,`)는 그 값이 타는 절 안에서 읽힌다
    - 분수(`_fraction_shown`)·지수(`_exponent_shown`)는 자릿수 셈 앞에서 제 갈래로 간다
    - 날짜·시각은 서식이 부른 만큼만 그린다(#187 ① · `_drawn_dt`) — 내장 14 따위는 별명이고 서식의 `/` 는
      로케일 구분자다(`_FMT_LOCALE_DATE`·`_DATE_SEP`)
    """
    secs = _sections(fmt)
    # ⚠ 글자 값은 숫자 갈래보다 먼저 가른다 (#187 ㉡) — 아래 「절이 비면」 가드는 숫자·날짜 몫이라,
    #   글자가 거기 들어가면 셀 글자가 그 절의 리터럴로 바뀐다. 참거짓도 글자다 — 엑셀은 불리언을
    #   넷째 절과 자리표로 그리고(`@"뒤"` 의 TRUE 는 `TRUE뒤`), 화면 글자는 대문자 `TRUE` 다.
    if isinstance(value, bool):
        return _text_shown("TRUE" if value else "FALSE", secs)
    if isinstance(value, str):
        return _text_shown(value, secs)
    # 빈 칸에는 서식이 무엇이든 아무것도 안 그린다 (#256 ②) — 절 수도, 리터럴인지도 상관없다.
    # ⚠ 아래 「절이 비면」 가드보다 앞이라야 한다 — 그 문은 값이 있는 칸의 몫이라, 값 없는 칸이
    #   지나가면 `"미정"` 같은 리터럴이 사람이 안 쓴 사실값으로 빈 칸에 앉는다.
    if value is None:
        return ""
    sec, _signed = _section_for(value, secs)
    parts = _parts(sec)
    # 자릿수·배율·쉼표를 세는 아래 셈은 코드만 모은 `fmt` 를 보고, 글자(`lit`)는 따로 든다 (#187).
    fmt = "".join(text for kind, text in parts if kind == "code")
    lit = "".join(text for kind, text in parts if kind == "lit")
    # 부호는 절 앞에 붙는 토큰이다 (#187 ㉠) — 엑셀은 고른 절을 절댓값으로 그린 뒤 부호 하나를
    #   붙이거나 안 붙인다(`[>100]#,##0;-#,##0` 의 −50 은 `--50`, `"Z"` 는 `-Z`). 붙이나는
    #   `_section_for` 가 낸 `_signed` 가 든다.
    # ⚠ 빈 서식 가드보다 앞이라야 한다 — 리터럴만 든 절이 그 문으로 빠지면 부호를 못 붙인다.
    neg = ""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value < 0:
        value = -value
        neg = "-" if _signed else ""
    if not fmt.strip():
        # 코드가 없으면 절의 글자만 그린다 — `;;;` 는 감춤이라 빈 글자고(#168 ②), `"—"` 처럼 글자만 든
        #   절은 그 글자다(#187 ②). 원시값을 흘리면 사용자가 감춘 것이 산출물에 실린다(`0208`).
        return neg + lit
    low = fmt.lower()
    # 경과 시간 — 읽개는 `[h]:mm` 꼴에 `datetime` 이 아니라 `timedelta` 를 넘긴다 (#187 ① · `_drawn_elapsed`).
    if isinstance(value, datetime.timedelta):
        drawn = _drawn_elapsed(value, parts)
        if drawn is not None:
            return drawn
        return neg + str(value)
    if isinstance(value, datetime.time):
        # 시각도 서식이 부른 코드만 그린다 (#187 ① · `_drawn_dt`) — `mm:ss` 는 `30:45`, `h:mm AM/PM` 은
        #   `2:30 PM` 이고, 날짜 코드가 불리면 0일을 그린다(`_DAY0_DATE`).
        drawn = _drawn_dt(value, sec, parts)
        if drawn is not None:
            return drawn
        # 서식이 날짜·시각을 안 부른다(`General` 등) — 시각을 그대로 적는다.
        return value.strftime("%H:%M:%S" if "s" in low else "%H:%M")
    if isinstance(value, (datetime.datetime, datetime.date)):
        # 서식이 부른 만큼만 그린다 (#187 ① · `_drawn_dt`).
        drawn = _drawn_dt(value, sec, parts)
        if drawn is not None:
            return drawn
        # 서식이 날짜·시각을 안 부른다(`General` 등) — 날짜를 그대로 적는다.
        return value.strftime("%Y-%m-%d")
    # 참거짓·글자·None 은 머리에서 갈라져 여기 안 온다 — 남는 것은 숫자와 그 밖이다.
    if not isinstance(value, (int, float)):
        return str(value)
    # 분수·지수는 아래 자릿수 셈 앞에서 갈라 낸다 — 셈에 태우면 `# ?/?` 의 `1.5` 가 `2` 로(#187 ④),
    #   `0.00E+00` 의 `12345` 가 `12345.00` 으로(#355) 앉는다.
    at = _fraction_at(parts)
    if at is not None:
        return _fraction_shown(value, parts, at, neg)
    at = _exponent_at(parts)
    if at is not None:
        return _exponent_shown(value, parts, at, neg)
    digits = _decimals(fmt)
    # 자릿수를 정한 서식인가 — `0`·`#`·`?` 가 있으면 그렇다. `General` 은 필요한 만큼 보이므로
    #   원시값이 곧 보이는 값이지만, 이쪽은 `0` 하나만으로도 「소수 없이」라는 지시다.
    fixed = bool(re.search(r"[0#?]", fmt))
    # 숫자 코드 뒤에 붙은 쉼표는 천 배 축약이다(`#,##0,` 는 천, `,,` 는 백만). 뒤에 또 숫자 코드가
    #   오는 쉼표(`#,##0`)는 천단위 구분자다.
    m = re.search(r"[0#?](,+)(?![0#?])", fmt)
    scale = decimal.Decimal(100 if "%" in fmt else 1)
    if m:
        scale /= decimal.Decimal(1000) ** len(m.group(1))
    # 천단위 구분과 백분율은 같이 선다 — `#,##0.0%` 는 `1,234.5%` 다.
    grouped = bool(_FMT_GROUPED.search(fmt))
    if not fixed and "%" not in fmt:
        # 자릿수를 안 정한 서식(General 등) — 원시값 그대로. 부호는 위에서 뗀 것을 되붙인다. 지수 꼴은 엑셀 화면처럼
        #   대문자 `E` 다(`1.2345E-05` · `1E+20`) — 파이썬 `str` 은 소문자를 낸다.
        return neg + str(value).replace("e", "E")
    # 자리표마다 그린다(`_digits_drawn`) — 수 글자를 통째로 쓰면 `00` 의 5 가 `5`, `"-"??` 의 0 이 `-0` 이다.
    out = _digits_drawn(_round(value, digits, scale), fmt, grouped)
    out = out + "%" if "%" in fmt else out
    if not lit:
        return neg + out
    # 작성자가 적은 글자는 제자리에 둔다 (#187 · `0225`) — 숫자는 코드 덩이가 처음 서는 자리에 한 번
    #   앉고, 나머지는 적힌 차례대로 온다(`"₩"#,##0` → `₩1,235` · `\(#,##0\)` → `(1,235)`).
    drawn, placed = [], False
    for kind, text in parts:
        if kind == "lit":
            drawn.append(text)
        elif kind == "code" and not placed:     # 로케일 토큰은 숫자가 앉을 자리가 아니다
            drawn.append(out)
            placed = True
    return neg + "".join(drawn)
