"""회사 스킬의 명령이 똑같이 쓰는 답과 멈춤의 꼴을 정한다 — 종료 값의 뜻과 「세션이 끊겼다 · 서버가 느리다」 뒤의 다음 걸음, 긴 답을 어디서 자르나, 받는 날 말(오늘 · 내일 · 모레)과 시각, 요일을 말했을 때 돌려주는 날짜 표, 사람 파일의 칸, 받아
둔 파일을 며칠 쓰나, 표 파일의 꼴(.json · .md), 비는 때의 셈, 확인 열쇠가 여기 있다. 내주는 이름은 곁의 ``handout.py`` 가, 누가 무엇을 싣나는 싣는 스킬마다의 ``references/DESIGN.md`` 지도가 든다. 앱 손(서버를 묻는
쪽)이 쓰는 것 — 세션 파일 · opener · SSO 넘김 칸 · 이름 누르기 · node 손 돌리기 — 은 곁의 ``ep_session.py`` 가 든다. 새 사내 앱 스킬은 제 서버를 묻는 앱 손과 제 명령만 짓고 나머지는 여기서 부른다.

부르는 꼴::

    HERE = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(HERE.parents[1] / "ep-login" / "scripts"))   # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
    import ep_command, ep_session
    from ep_command import EXIT_ARGS, Stop, load

    def main() -> int:
        ep_command.utf8_out()                                   # --help · 인자 오류의 글이 -X utf8 없이도 산다
        args = parser().parse_args()
        return ep_command.finish(
            lambda app: ep_session.session_first(lambda file: run(app.App(file), args),
                                                 expired=(app.SessionExpired, app.SessionMissing)),
            "xclick", HERE)                                     # 앱 손의 모듈 이름 · 그 폴더

    ep_command.guarded_session(args, GUARDS, run, expired, MUTATING)   # 세션 앞 거름 → 그 답을 받는 run(args, 파일[, 거름의 답]) 한 판(바꾸는 명령은 받는 손부터) — finish 의 work 안에서
    raise Stop(EXIT_ARGS, "args", "까닭. 다음: …")              # 명령 어디서든 — finish 가 종료 값과 JSON 으로 옮긴다
    ep_command.fit_text(out, "text", body, start, most, lambda end: f"--from {end}", ep_command.OUT_BYTES)
    ep_command.fit_groups(out, ("rooms",), "id", lambda cut: f"{cut} 부터는 안 실었다", ep_command.OUT_BYTES)   # 무리(같은 id)째 뒤부터 덜기
    gaps = ep_command.gaps_of([(시작, 끝), …], lo, hi, need)     # lo ~ hi 안에서 need 이상 비는 (시작, 끝) 들
    at = ep_command.stamp_of("2026-11-20 15:00")                # 서울 벽시계 → 서울 시각(꼴이 아니면 Stop(인자)) · stamp(at) 가 거꾸로
    day = ep_command.date_of("2026-11-20", "--since 는")         # 있는 날의 YYYY-MM-DD 만 — 아니면 Stop(인자)
    piece = ep_command.text_file(path, "--swap-file 의 파일")     # 모델이 쓴 글 파일 — BOM · 끝 줄바꿈을 걷는다 · 없으면 Stop(인자)
    target = ep_command.doc_target(HERE, args.out, CATALOG, "원장 목록", "catalog")   # 스킬의 글 자리 — 설치된 사본에 --out 이 없으면 Stop(인자)
    ep_command.write_doc(target, text)                          # 그 자리에 utf-8 · \\n 으로
    ep_command.add_people_file(sub_parser)                      # 사람을 받는 손의 한 인자 --people-file(여러 번) — args.people_file
    people = ep_command.distinct(ep_command.people_of(args.people_file))   # 사람 파일 → Person 들 · 꼴이 아니면 Stop(인자)
    got = ep_command.kept(path, FORMAT, DAYS)                   # (받아 둔 dict, 받은 시각) 이나 None
    why = ep_command.keep(path, {"format": FORMAT, "stamp": time.time(), ...})   # 못 남긴 까닭 — 남겼으면 빈 글자

내는 것(``finish``) — 표준 출력에 JSON 하나와 종료 값: 0 됐다(명령의 답 그대로) · 1 도구 · 앱 고장 · 2 인자가 틀렸다 · 3 사내
세션이 없다 · 끊겼다(스킬 ep-login). 0 이 아니면 ``{"error": 갈래, "message": 까닭과 「다음: …」}`` 다 — 답의 끝 낱말로 4 를 내는
명령(``stale``)의 4 는 답 그대로다. 명령이 제 종료 값을 더
두면 ``Stop`` 에 그 값과 갈래를 실어 올린다. 값마다의 뜻은 ``EXIT_MEANINGS`` 한 표이고, 손의 맨 위 ``--help`` 는
``exit_legend(그 손이 내는 값, 손이 덧붙일 말)`` 로 범례를 짓는다 — 손으로 범례를 적지 않는다.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import pathlib
import re
import sys
import time
from dataclasses import dataclass
from datetime import date as _date, datetime as _datetime, timedelta as _timedelta, timezone as _timezone

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))                  # 파일 경로로 실려도 곁의 ep_session 을 찾는다
import ep_session  # noqa: E402 — 이 폴더를 넣은 뒤에 싣는다

WholeFlags = functools.partial(argparse.ArgumentParser, allow_abbrev=False)      # 하위 명령의 깃발을 줄여 못 쓰게 — ``add_subparsers(parser_class=…)``. 깃발의 이름으로 막는 쪽이 줄인 꼴(``--ou``)을 놓친다
EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION = 0, 1, 2, 3
# 명령이 더 두는 종료 값 — 사내 앱 명령마다 한 값은 한 뜻이라, 새 갈래는 여기서 빈 값을 골라 이름을 더한다(5 는 메일의 보내는 손이 쓴다)
EXIT_STALE = 4          # 확인 열쇠가 지금과 다르다 — 미리 본 뒤 바뀌어 아무것도 안 바꿨다. 미리 보기를 다시 사람에게 보인다
EXIT_DEFAULT_APP = 6    # 사람이 그 확장자의 기본 앱을 한 번 골라야 한다
EXIT_CLASSIFIED = 7     # 기밀 · 핵심기술 문서이거나 등급을 못 읽어 사람에게 묻기 전에 멈췄다 — 답을 받은 뒤에만 넘긴다
EXIT_URL = 8            # 그 앱의 주소가 틀렸거나 잰 기본 주소로 안 읽힌다 — 사람에게 앱 화면의 주소를 받는다
# 도구 · 앱 고장의 걸음 — 뜻 표(--help 범례)와, 제 걸음을 안 든 종료 1 의 답(``_failed`` · ``no_session``)이 함께 쓰는 한 말
TOOL_STEP = ("까닭이 이 PC 쪽(경로 · 빠진 도구)이면 고쳐 다시 부르고, 아니면 답의 까닭을 그대로 사람에게 전한다 — 같은 부름을 그대로 "
             "되풀이하거나 손을 거치지 않고 돌아가지 않는다")
NEXT_TOOL = f"다음: {TOOL_STEP}"
# 앱이 시한 안에 답하지 않은 실패의 걸음(``ep_session.slow``) — 세션은 살았을 수 있다. 다시 로그인하면 사람의 사내 화면만 끊기고 느린 서버는 그대로다
NEXT_SLOW = ("다음: 세션 문제가 아니다 — 앱 서버가 시한 안에 답하지 않았다. 다시 로그인하지 않는다. 같은 명령을 다시 보내지 "
             "않는다(끊어도 서버는 그 조회를 끝까지 지어, 다시 보내면 짐이 곱이 된다). 바꾸는 명령이면 들어갔을 수 있으니 조회로 들어갔는지부터 "
             "본다. 서버가 느리다고 사람에게 알리고 멈춘다")
# 종료 값의 뜻 — 한 값은 어느 명령에서나 한 뜻이다. 손마다의 맨 위 --help 가 이 표에서 그 손이 내는 값의 범례를 짓는다(exit_legend)
EXIT_MEANINGS = {
    EXIT_OK: "됐다",
    EXIT_TOOL: f"도구 · 앱 고장 — {TOOL_STEP}. 앱이 시한 안에 답하지 않았다는 말이면 그 말의 「다음: …」 을 따른다",
    EXIT_ARGS: "인자가 틀렸거나 그 값으로는 안 된다 — 아무것도 안 바꿨다. 말의 「다음: …」 을 따른다",
    EXIT_SESSION: "사내 세션이 없다 · 끊겼다 — 스킬 ep-login 을 부른 뒤 같은 명령을 다시",
    EXIT_STALE: "확인 열쇠가 지금과 다르다 — 미리 본 뒤 바뀌어 아무것도 안 바꿨다. 미리 보기를 다시 사람에게 보인다",
    EXIT_DEFAULT_APP: "사람이 그 확장자의 기본 앱을 한 번 골라야 한다 — 말이 할 일을 든다",
    EXIT_CLASSIFIED: "기밀 · 핵심기술 문서이거나 등급을 못 읽어 사람에게 묻기 전에 멈췄다 — 답을 받은 뒤에만 넘긴다",
    EXIT_URL: "그 앱의 주소가 틀렸거나 잰 기본 주소로 안 읽힌다 — 사람에게 앱 화면의 주소를 받는다",
}
SAID_JSON = "0 이 아니면 답의 message 가 까닭과 「다음: …」 을 든다"
STALE = "moved"         # 「보여 드린 뒤 달라졌다」의 끝 낱말 — 한 건을 바꾸는 손(일정 · 회의실)의 답 state. finish(stale=) 가 종료 4 로 옮긴다
# 끊긴 세션의 다음 걸음 셋 — 스킬 ep-login 의 글을 안 열어도 서게 입구의 명령(이 폴더의 절대 경로)과 시한을 함께 댄다. 어느 쪽을 내나는
# ``next_ep_login`` 이 받는 손의 까닭과 이 로그온의 평소 로그인 기록으로 가른다. 하위 에이전트 · 사람 없는 실행의 멈춤이 맨 앞이다 — 같은 줄을 받는 그쪽이 뒤의
# 명령부터 치지 않게
UNATTENDED_STOP = "다음: 하위 에이전트와 사람 없는 실행은 로그인하지 않고 여기서 멈춰 돌려준다"
LOGIN_ENTRY = (HERE / "login.sh").as_posix()
# 평소 로그인 기록이 없는 로그온 — 입구가 로그인 창을 띄워 사람의 사내 화면을 끊을 수 있어 먼저 알린다
BORROW_LEAD = "평소 Edge 에서 EP 에 로그인해 두셨으면 그 로그인을 빌려 창 없이 선다. 아니면 EP 로그인 창이 뜰 수 있고"
NEXT_EP_LOGIN = (f"{UNATTENDED_STOP}. 대화면 사람에게 먼저 알린다 — {BORROW_LEAD}(자동 로그인이 안 되는 VDI 면 평소 Edge 가 작은 창으로 아이디 · 비밀번호를 물을 때 회사 메일 주소와 비밀번호를 넣는다 · "
                 "평소 Edge 에 EP 탭이 열리면 거기서 한 번 로그인하면 된다 — 입구가 그 로그인을 빌린다 · 그 로그인을 못 읽는 PC 만 이어 뜨는 EP 로그인 창에서 한 번 더 친다), 로그인하면 이미 띄워 두신 사내 메일 · 일정 화면과 EP "
                 "포털이 눌러도 안 되게 끊긴다(EP 포털에서 앱을 새로 못 띄운다 · 「EP 돌려줘」 하시면 돌린다). 그 뒤 Git Bash 에서 "
                 f'bash "{LOGIN_ENTRY}" 로 사내 세션을 세우고(문서함 일이면 끝에 ecm · 로그인을 지켜보느라 1 분 남짓, '
                 "사람이 아이디를 치는 PC 는 십 분까지 걸리니 배경으로 띄우거나 셸 시한을 그만큼 준다) 같은 명령을 다시 부른다")
# 받는 손이 평소 Edge 의 쿠키를 못 읽은 PC — 평소 로그인이 섰어도 빌리지 못해 입구의 창이 그 로그인을 끊는다. 기록과 상관없이 먼저 알린다
NEXT_EP_LOGIN_UNREAD = NEXT_EP_LOGIN.replace(BORROW_LEAD, "이 PC 에서 평소 Edge 의 로그인을 못 읽어 빌리지 못했다. 평소 Edge 에 로그인해 두셨어도 "
                                                          "EP 로그인 창이 뜰 수 있고")
# 평소 로그인이 선 기록이 있는 로그온 — 입구가 그 로그인을 빌려 창 없이 서니 묻지 않는다. 그 로그인이 그 사이 끊겼으면 사람의 사내 화면도
# 이미 끊겨 있어, 입구가 띄우는 로그인 창이 더 끊을 것이 없다
NEXT_EP_LOGIN_STOOD = (f"{UNATTENDED_STOP}. 대화면 사람에게 묻지 않는다 — 이 윈도 로그온에 평소 Edge 의 EP 로그인이 선 기록이 있어 입구가 "
                       "그 로그인을 빌려 창 없이 선다(아무것도 안 열고 안 끊는다). 바로 Git Bash 에서 "
                       f'bash "{LOGIN_ENTRY}" 로 사내 세션을 세우고(문서함 일이면 끝에 ecm · 사람이 아이디를 치게 되면 십 분까지 걸리니 배경으로 띄우거나 셸 시한을 그만큼 준다) 같은 '
                       "명령을 다시 부른다. 그 사이 평소 로그인이 끊겼으면 입구가 EP 로그인 창을 띄운다 — 그 창이 뜨면 거기서 로그인하시라고 "
                       "이른다(자동 로그인이 안 되는 VDI 면 회사 메일 주소와 비밀번호). 입구가 0 이 아닌 값으로 끝나면 그 끝 줄의 「다음」을 따른다")
# 받는 손이 로그인은 세웠는데 ECM 만 못 받은 판(종료 ECM_HANDOFF — 넘김을 못 따라갔다 · 문서함만 답이 없다)의 말 — 다시 로그인할 일이 아니다
ECM_HANDOFF_WORD = "EP 로그인은 섰는데 받는 손이 문서함(ECM) 세션을 화면 없이 못 받았다 — 다시 로그인할 일은 아니다(스킬 ep-login 이 다시 받아 보거나 탭 하나를 잠깐 연다)"
OUT_BYTES = ep_session.OUT_BYTES                   # 답 하나(JSON)의 크기 — 수가 사는 자리와 까닭은 ep_session
DAY_SECONDS = 86400


class Stop(Exception):
    """명령을 멈춘다 — ``code`` 가 종료 값, ``kind`` 가 JSON 의 error 값, 메시지가 사람에게 낼 까닭이다. ``stepped`` 는 그 글이 제 다음
    걸음(「다음: …」)을 드나다 — 글을 지은 자리가 안다. 이 멈춤을 제 꼴로 다시 싣는 스킬이 글을 뒤지지 않고 이 표시로 걸음을 가린다."""

    def __init__(self, code: int, kind: str, message: str, *, stepped: bool = False):
        super().__init__(message)
        self.code, self.kind, self.stepped = code, kind, stepped


def load(name: str, where: pathlib.Path):
    """``where`` 폴더의 모듈을 싣는다 — ``-I`` 로 돌면 그 폴더가 ``sys.path`` 에 없어 넣고 싣는다. 못 실으면 Stop(도구)."""
    if str(where) not in sys.path:
        sys.path.insert(0, str(where))
    try:
        return __import__(name)
    except ImportError as exc:
        raise Stop(EXIT_TOOL, "tool", f"{name} 를 못 실었다({where}) — 설치를 다시 돌린다") from exc


def answer_bytes(out: dict, indent: int | None = None) -> bytes:
    """답 하나가 표준 출력에 쓰일 바이트 — JSON(``indent`` 의 꼴) · UTF-8 · 줄 끝은 LF, 끝에 줄바꿈 하나. ``size`` 가 세고 ``print_answer`` 가 쓰는
    한 자리다 — 인터프리터의 깃발(``-X utf8`` 없는 ``-I`` 는 cp949)과 윈도 글 모드(LF → CRLF)에 안 맡긴다. 짝 잃은 서로게이트(서버가 이모지를
    반쪽에서 자른 글)는 「?」 로 바꿔 쓴다 — 글자 하나에 답 전부를 잃지 않게."""
    return (json.dumps(out, ensure_ascii=False, indent=indent) + "\n").encode("utf-8", "replace")


def utf8_out() -> None:
    """표준 출력 · 오류의 글 층을 UTF-8 로 — 입구의 머리에서 부른다. 답(``finish``)은 바이트로 쓰지만 ``--help`` · 인자 오류 · 손이 바로 찍는
    줄은 글 층을 지나, ``-X utf8`` 없이 돌면(cp949) 「—」 같은 글자에서 죽는다. 못 쓰는 글자의 처리(errors)는 통마다 그대로 둔다 — 안
    주면 strict 로 바뀌어 짝 잃은 서로게이트 하나에 죽는다. 글 층이 없는 통(검사가 담는 글 통)은 둔다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)


def size(out: dict, indent: int | None = None) -> int:
    """답이 표준 출력에서 차지할 바이트 수 — ``finish`` 가 쓰는 바이트(``answer_bytes``) 그대로 센다."""
    return len(answer_bytes(out, indent))


def exit_legend(codes, more: dict | None = None, said: str = SAID_JSON) -> str:
    """맨 위 --help 의 종료 값 범례 — 그 손이 내는 값(``codes``)마다 ``EXIT_MEANINGS`` 의 뜻을 한 줄씩, 손이 덧붙일 것(``more`` — 값 → 말)은
    그 아래 줄에 단다. ``said`` 는 0 이 아닐 때 까닭이 어디 서나다(JSON 답의 message · 표준 오류)."""
    more = more or {}
    lines = ["종료 값"]
    for code in sorted(codes):
        lines.append(f"  {code} {EXIT_MEANINGS[code]}")
        if code in more:
            lines.append(f"      {more[code]}")
    return "\n".join(lines + ([f"  {said}"] if said else []))


def add_command(sub, name: str, line: str, more: str, **extra) -> argparse.ArgumentParser:
    """하위 명령 하나를 ``sub``(``add_subparsers`` 의 답)에 달고 그 해석기를 낸다 — 설명은 한 줄(``line``)과 그 아래 말(``more``)이고 줄을
    그대로 둔다. help 를 안 준다 — 명령마다의 한 줄은 맨 위 지도(epilog)가 묶음째 내고, 여기서도 주면 같은 줄이 두 번 찍힌다. ``extra`` 는
    ``add_parser`` 에 그대로 간다."""
    return sub.add_parser(name, description=f"{line}\n\n{more}", formatter_class=argparse.RawDescriptionHelpFormatter, **extra)


# ── 명령의 끝 ────────────────────────────────────────────────────────────
def next_ep_login() -> str:
    """끊긴 세션의 다음 걸음 — 멈춘 말을 짓는 자리에서 부른다. 이 로그온에 평소 EP 로그인이 선 기록이 있으면(``ep_session.ordinary_login``
    의 기록만 — 눈을 안 띄운다) 묻지 않고 입구를 부르는 걸음(``NEXT_EP_LOGIN_STOOD``), 기록이 없거나 못 가렸으면 사람에게 먼저 알리는
    걸음(``NEXT_EP_LOGIN``)이다. 받는 손이 평소 Edge 의 쿠키를 못 읽었으면(``ep_session.UNREAD``) 기록이 있어도 먼저 알리는 걸음
    (``NEXT_EP_LOGIN_UNREAD``)이다 — 끊긴 것이 아니라 못 빌린 것이라, 입구의 창이 산 로그인을 끊는다. 이 프로세스의 받는 손이 평소 Edge 쿠키로 못 섰으면 그 까닭 줄(``ep_session.last_fell``)을 걸음 앞에
    싣는다 — 다시 나면 그 줄로 까닭을 가른다. 사람 없는 실행도 같은 글을 받는다(맨 앞 줄이 그쪽의 멈춤이다)."""
    step = NEXT_EP_LOGIN_STOOD if _logon_stood() else NEXT_EP_LOGIN
    fell = ep_session.last_fell().rstrip(". ")
    if ep_session.UNREAD in fell:
        step = NEXT_EP_LOGIN_UNREAD
    return f"{fell}. {step}" if fell else step


@functools.cache
def _logon_stood() -> bool:
    """이 로그온에 평소 EP 로그인이 선 기록이 있나 — 프로세스마다 한 번 묻는다(node 와 PowerShell 을 띄운다). 명령 한 판 안에서 멈춘 말을
    여러 번 지어도(버려지는 오류의 말까지) 그 값을 다시 치르지 않고 같은 글을 낸다."""
    return ep_session.ordinary_login(record_only=True) == ep_session.ORDINARY_STOOD


def no_session(got) -> Stop:
    """받는 손이 못 선 까닭(``ep_session.NoSession`` 의 ``got``)을 종료 값으로 옮긴다 — 남은 파일 없는 2 와 3, ECM 넘김을
    못 따라간 4 는 ep-login(종료 3), 1 과 경로 없는 0 은 도구 고장이다. 도구 고장의 말은 그렇다고 댄다 — 사람이 로그인을 다시 하러 가지 않게.
    메일 서버가 답이 없던 1 은 손의 말이 제 「다음」(입구로 가는 길)을 들어, 사람 없는 쪽의 멈춤만 앞에 달아 싣는다. 이 사실의 말은 이 한
    자리이고, 이 멈춤을 제 꼴로 옮기는 손(회사 메일 · 주소록)도 이 말을 받는다."""
    if got.code in (ep_session.NO_EDGE, ep_session.NOT_LOGGED_IN):
        why = "Edge 에 붙지 못했고 앞서 받은 세션도 없다(사내망 밖이면 로그인해도 안 서니 그것부터 본다)" if got.code == ep_session.NO_EDGE else "Edge 가 사내 로그인 전이다"
        return Stop(EXIT_SESSION, "session", f"사내 세션이 없다 — {why}. {next_ep_login()}", stepped=True)
    if got.code == ep_session.ECM_HANDOFF:   # ecm 을 준 부름에서만 난다 — 로그인은 섰다
        return Stop(EXIT_SESSION, "session", f"{ECM_HANDOFF_WORD}. {next_ep_login()}", stepped=True)
    if got.code == ep_session.OK:
        return Stop(EXIT_TOOL, "tool", f"세션 손이 0 으로 끝났는데 끝 줄에 세션 파일의 절대 경로가 없다(도구 고장). {NEXT_TOOL}",
                    stepped=True)
    tail = (got.said.splitlines() or [""])[-1]
    if ep_session.STEP_MARK in tail:
        step = tail.replace(ep_session.STEP_MARK, f"{UNATTENDED_STOP}. 대화면 ", 1)
        return Stop(EXIT_TOOL, "tool", f"사내 세션을 못 받았다 — {step}", stepped=True)
    return Stop(EXIT_TOOL, "tool", f"세션 손이 종료 {got.code} 로 졌다(도구 고장) — {tail}. {NEXT_TOOL}", stepped=True)


def _failed(app, exc: Exception, app_error: str, args_errors: tuple) -> tuple[dict, int]:
    """앱 손의 예외 → (답, 종료 값). 끊긴 · 없는 세션은 3, ``args_errors`` 는 2, 앱 손의 나머지 예외는 1, 모르는 예외는 꼴 이름과
    함께 1. 1 의 말에는 도구 고장의 걸음(``NEXT_TOOL``)을 붙인다 — 앱 손의 예외는 제 걸음을 안 든다. 제 걸음이 드는 멈춤은 앱 손이
    예외 대신 ``Stop`` 으로 올린다."""
    def one_of(*names) -> bool:   # 앱 손에 없는 이름은 건너뛴다 — 세션 없는 손(qm)은 SessionExpired 를 안 든다
        return bool(app) and isinstance(exc, tuple(c for n in names if (c := getattr(app, n, None)) is not None))

    if isinstance(exc, ep_session.ServerBusy):          # 앱 손마다 예외 이름이 달라도 한 말 — 서버에 아무것도 안 갔다
        return {"error": "tool", "message": str(exc)}, EXIT_TOOL
    if one_of("SessionExpired", "SessionMissing"):
        return {"error": "session", "message": f"{exc}. {next_ep_login()}"}, EXIT_SESSION
    if one_of(*args_errors):
        return {"error": "args", "message": str(exc)}, EXIT_ARGS
    if one_of(app_error):
        return {"error": "tool", "message": f"{exc}. {NEXT_SLOW if ep_session.slow(exc) else NEXT_TOOL}"}, EXIT_TOOL
    return {"error": "tool", "message": f"{type(exc).__name__}: {exc}. {NEXT_TOOL}"}, EXIT_TOOL


def _worked(work, app):
    """``work(앱 손)`` 을 돌려 그 답을 낸다 — 받는 손이 못 선 것(``NoSession``)은 ``no_session`` 의 ``Stop`` 으로 바꿔 올린다."""
    try:
        return work(app)
    except ep_session.NoSession as exc:
        raise no_session(exc.got) from exc


def _stopped(exc: Stop) -> tuple[dict, int]:
    """``Stop`` → (답, 종료 값) — 그 값과 갈래 그대로."""
    return {"error": exc.kind, "message": str(exc)}, exc.code


def print_answer(result: dict, indent: int | None = None) -> None:
    """답을 표준 출력에 JSON 하나로 쓴다 — ``size`` 가 센 바이트(``answer_bytes``) 그대로, 글 층을 건너 바이트 층에. 표준 출력이 바이트 층이
    없는 것으로 바뀐 판(검사가 담는 글 통)은 그 글을 그대로 넘긴다."""
    data = answer_bytes(result, indent)
    raw = getattr(sys.stdout, "buffer", None)
    if raw is None:
        sys.stdout.write(data.decode("utf-8"))
        return
    sys.stdout.flush()                               # 앞서 글 층에 쓴 것이 이 답 뒤로 밀리지 않게
    raw.write(data)
    raw.flush()


def finish(work, hand: str, where: pathlib.Path, *, indent: int | None = None,
           app_error: str = "AppError", args_errors: tuple = (), stale: str = "") -> int:
    """얇은 명령의 끝 — 앱 손(``where`` 폴더의 모듈 ``hand``)을 싣고(``load``) ``work(앱 손)`` 을 돌려(``_worked``) 예외를 답과 종료 값으로
    옮기고(``_stopped`` · ``_failed``) 찍는다(``print_answer``)(머리말 「내는 것」). ``work`` 가 세션을 쥐는 법(``ep_session.session_first`` ·
    파일부터인가 손부터인가 · 세션 없이 답하는 갈래)을 든다. 옮기는 자 — ``Stop`` 은 그 값대로, 받는 손이 못 선 것(``NoSession``)은
    ``no_session``, 앱 손의 예외는 이름으로: ``SessionExpired`` · ``SessionMissing`` → 3, ``args_errors`` 에 든 이름 → 2, ``app_error``(그
    손의 뿌리 예외) → 1. 낸 답의 ``state`` 가 ``stale``(보여 드린 뒤 달라졌다는 그 손의 낱말)이면 답은 그대로 두고 종료 값만 4 다.
    ``indent`` 는 JSON 을 찍는 꼴이다 — 그 명령의 답을 재는 ``size`` 에도 같은 값을 준다."""
    try:
        result = _worked(work, load(hand, where))
        code = EXIT_STALE if stale and (result or {}).get("state") == stale else EXIT_OK
    except Stop as exc:
        result, code = _stopped(exc)
    except Exception as exc:  # noqa: BLE001 — 손의 예외를 종료 값으로 옮긴다
        result, code = _failed(sys.modules.get(hand), exc, app_error, args_errors)
    print_answer(result, indent)
    return code


def word_answer(words: dict, state: str, **more) -> dict:
    """끝 낱말과 그 말의 답 ``{"state", "state_word", …}`` — 말은 손의 낱말 표(``words``)가 들고, 더 실을 칸은 그 뒤에. ``finish(stale=)``
    가 이 ``state`` 를 읽는다."""
    return {"state": state, "state_word": words[state], **more}


def guarded_session(args, guards: dict, run, expired: tuple, mutating, *given, local=None) -> dict:
    """명령 하나의 세션 판 — 그 명령의 세션 앞 거름(``guards[명령](args, *given)`` — 틀리면 Stop(인자))을 세션을 받기 전에 한 번 돌리고, 그
    답을 ``run`` 에 넘겨 ``ep_session.session_first`` 로 돈다: 거름이 있는 명령은 ``run(args, 세션 파일, 거름의 답)``, 없는 명령은
    ``run(args, 세션 파일)`` 이다 — ``run`` 은 거름을 다시 돌리지 않고 넘겨받은 답을 쓴다. 읽기는 있는 세션 파일부터, 바꾸는 명령
    (``mutating``)은 받는 손부터. ``local(args, *거름의 답)`` 을 주면 거름 뒤 세션 전에 묻는다 — None 이 아닌 답을 내면 세션 없이 그 답이다
    (받아 둔 것으로 서는 명령 · 앱에 안 닿는 명령). ``expired`` 는 앱 손의 끊긴 · 없는 세션 예외다."""
    held = (guards[args.command](args, *given),) if args.command in guards else ()
    if local is not None:
        answer = local(args, *held)
        if answer is not None:
            return answer
    return ep_session.session_first(lambda f: run(args, f, *held), expired=expired, file_first=args.command not in mutating)


# ── 답 크기에 본문 맞추기 ─────────────────────────────────────────────────
def fit_end(body: str, start: int, most: int, over) -> int:
    """본문을 start 째 글자부터 most 자까지 싣되 한도를 안 넘는 끝 자리. ``over(끝)`` 은 그 끝까지 실었을 때 한도를 넘친 바이트
    수다(안 넘으면 0 이하) — 한글은 한 자가 3 바이트라 글자 수로는 못 맞춰, 넘친 만큼 글자를 덜고 다시 잰다. 남은 글이 있으면 줄
    끝에서 끊는다(표의 한 행이 두 쪽에 안 걸치게 · 그러려고 반 넘게 물러서야 하면 그 자리에서 끊는다). 한 글자는 늘 싣는다 —
    안 그러면 이어 읽기가 제자리를 돈다. 마지막으로 잰 끝을 낸다."""
    end = min(len(body), start + most)
    while True:
        if end < len(body):
            line = body.rfind("\n", start, end)
            if line - start > (end - start) // 2:
                end = line + 1
        spill = over(end)
        if spill <= 0 or end - start <= 1:
            return end
        end -= min(end - start - 1, max(1, spill // 3))


def fit_text(out: dict, key: str, body: str, start: int, most: int, more, limit: int, indent: int | None = None) -> int:
    """답 ``out`` 의 ``key`` 칸에 본문을 start 부터 most 자까지 싣되 답 전체가 ``limit`` 바이트를 안 넘게 끝을 당긴다(``fit_end``).
    남은 글이 있으면 ``out["more"]`` 에 ``more(다음 자리)`` 를 싣는다 — 그 말은 명령마다 제 것이다. 실은 끝 자리를 낸다. 이 뒤에
    답에 칸을 더하면 그만큼 한도를 넘을 수 있다 — 더할 칸은 먼저 싣고 부른다."""
    def over(end: int) -> int:
        out[key] = body[start:end]
        out.pop("more", None)
        if end < len(body):
            out["more"] = more(end)
        return size(out, indent) - limit

    return fit_end(body, start, most, over)


def fit_rows(out: dict, key: str, rows: list, start: int, most: int, more, limit: int, indent: int | None = None) -> dict:
    """``fit_text`` 의 줄 목록 판 — ``key`` 칸에 줄을 start 째부터 most 줄 싣되 답이 ``limit`` 을 넘으면 줄 수를 여덟에 하나씩(적어도 하나 ·
    한 줄까지) 덜고 다시 잰다. 남은 줄이 있으면 ``out["more"]`` 에 ``more(다음 자리)`` 를 싣고 ``out`` 을 낸다."""
    while True:
        out[key] = rows[start:start + most]
        out.pop("more", None)
        if start + most < len(rows):
            out["more"] = more(start + most)
        if most <= 1 or size(out, indent) <= limit:
            return out
        most -= max(1, most // 8)


def fit_groups(out: dict, keys, group: str, more, limit: int, indent: int | None = None, *, order=list, **marks) -> dict:
    """``fit_rows`` 의 무리째 판 — 답이 ``limit`` 을 넘으면 ``keys`` 칸들의 줄을 뒤 무리부터 통째로 덜어 낸다. 줄의 ``group`` 칸 값이 같은
    줄이 한 무리이고(하루 · 회의실 하나), 무리를 가운데서 안 끊는다 — 반쯤 실린 무리는 남은 줄이 없는 것으로 읽힌다. 무리의 차례는 처음
    나온 차례를 ``order`` 에 준 것이고(날이면 ``sorted``) 그 끝부터 덜어 낸다. 덜었으면 ``marks`` 의 칸(덜었다는 그 손의 표지)과
    ``out["more"]`` 에 ``more(덜어 낸 첫 무리)`` 를 싣는다. 무리 하나만으로 넘치면 그 무리는 그대로 낸다. ``out`` 을 낸다."""
    groups = order(dict.fromkeys(row[group] for k in keys for row in out[k]))
    while len(groups) > 1 and size(out, indent) > limit:
        cut = groups.pop()
        for k in keys:
            out[k] = [row for row in out[k] if row[group] != cut]
        out.update(marks)
        out["more"] = more(cut)
    return out


# ── 받아 둔 파일 ─────────────────────────────────────────────────────────
def kept(path: pathlib.Path, form: int, days: float, *, by_mtime: bool = False) -> tuple[dict, float] | None:
    """받아 둔 JSON 파일 — 꼴 번호(``format`` 칸)가 ``form`` 이고 받은 지 ``days`` 날이 안 된 것만 (내용, 받은 시각)으로 낸다.
    없거나 낡았거나 꼴이 다르거나 깨졌으면 None — 부르는 쪽이 새로 받는다. 받은 시각은 파일의 ``stamp`` 칸, ``by_mtime`` 이면 파일을
    쓴 시각이다. 어디에 두고 며칠 쓰고 내용의 무엇을 더 보나는 스킬마다 제 것이다."""
    try:
        stamp = path.stat().st_mtime if by_mtime else None
        raw = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("format") != form:
            return None
        if not by_mtime:
            stamp = float(raw["stamp"])
        return (raw, stamp) if time.time() - stamp < days * DAY_SECONDS else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


keep = ep_session.keep   # 받아 둔 JSON 을 남기는 손은 세션 층이 든다 — 앱 쿠키 통도 같은 손으로 남긴다


# ── 다른 프로그램이 읽는 표 파일 ──────────────────────────────────────────
TABLE_KINDS = (".json", ".md")   # 회사 PC 의 DRM 은 .csv · .txt 를 쓰는 순간 감싸 파이썬 · 모델이 못 읽고, .json · .md 는 평문으로 둔다


def refuse_table_kind(path) -> None:
    """표 파일의 자리가 ``TABLE_KINDS`` 가 아니면 Stop(인자) — 받기 전에 불러, 긴 조회를 다 하고 쓰는 자리에서 거절하지 않게 한다."""
    if pathlib.Path(path).suffix.lower() not in TABLE_KINDS:
        raise Stop(EXIT_ARGS, "args", f"--out 은 {' · '.join(TABLE_KINDS)} 다 — .csv · .txt 는 회사 PC 의 DRM 이 감싸 다른 프로그램이 못 읽는다."
                                      " 엑셀로 볼 표는 .json 으로 받아 스킬 report-plan 의 엑셀 안내로 짓는다")


def unique_columns(columns) -> list:
    """겹친 열 이름에 번호를 붙인 열 이름 목록 — 뒤의 것이 「amt_2」 · 「amt_3」 이 된다(그 이름이 이미 있으면 다음 번호). 줄을 {열: 값} 으로 짓는
    자리마다 먼저 댄다 — 안 그러면 뒤 열의 값이 앞 열을 말없이 덮는다."""
    taken, out = set(columns), []
    for name in columns:
        fresh, n = name, 1
        while fresh in out:
            n += 1
            fresh = f"{name}_{n}" if f"{name}_{n}" not in taken else fresh
        out.append(fresh)
    return out


def table_file(path, columns: list, rows, title: str = "") -> str:
    """표 하나를 ``.json``(줄마다 {열: 값}) 이나 ``.md``(표 하나 · ``title`` 은 머리 주석)로 쓰고 그 경로 글자를 낸다. 줄은 ``columns`` 차례의
    값 목록이고 None 은 빈 칸이다. 겹친 열 이름은 ``unique_columns`` 로 가른다. 폴더가 없으면 짓는다. 다른 확장자면 ``refuse_table_kind`` 의 Stop(인자) — 엑셀로 볼 표는 스킬 report-plan 의 엑셀 안내가 짓는다."""
    refuse_table_kind(path)
    columns = unique_columns(columns)
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() == ".json":
        body = json.dumps([dict(zip(columns, r)) for r in rows], ensure_ascii=False, indent=1)
    else:
        cell = lambda v: "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")   # noqa: E731
        lines = ([f"<!-- {title} -->"] if title else []) + ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        body = "\n".join(lines + ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]) + "\n"
    p.write_text(body, encoding="utf-8", errors="replace", newline="\n")   # 짝 잃은 서로게이트는 답(answer_bytes)처럼 바꿔 쓴다
    return str(p)


# ── 모델이 쓴 글 파일 ─────────────────────────────────────────────────────
def text_file(name: str, lead: str = "글 파일", missing_next: str = "") -> str:
    """모델이 쓴 글 파일 하나(바꿀 조각 · 글) — UTF-8 로 읽어 앞의 BOM 과 끝 줄바꿈을 걷는다. PowerShell 5.1 의 Out-File 은 BOM 을, 편집기와
    Out-File 은 끝 줄바꿈을 붙인다 — 글이 아니라서 남기면 문서에 그대로 실린다(BOM 은 안 보이는 글자로). 없거나 UTF-8 이 아니면
    Stop(인자) — ``lead`` 는 무엇이 틀렸나다(「--swap-file 의 파일」). ``missing_next`` 는 파일이 없을 때 그 말 뒤에 다는 부르는 손의 다음
    걸음(「다음: …」)이다."""
    path = pathlib.Path(name).expanduser()
    if not path.is_file():
        raise Stop(EXIT_ARGS, "args", f"{lead}이 없다: {path}" + (f". {missing_next}" if missing_next else ""), stepped=bool(missing_next))
    try:
        return path.read_text(encoding="utf-8-sig").rstrip("\r\n")
    except UnicodeDecodeError as exc:
        raise Stop(EXIT_ARGS, "args", f"{lead}이 UTF-8 이 아니다: {path}. 다음: UTF-8 로 다시 쓴다(PowerShell 5.1 이면 Out-File · Set-Content 에 "
                                      "-Encoding utf8)", stepped=True) from exc
    except OSError as exc:
        raise Stop(EXIT_ARGS, "args", f"{lead}을 못 읽었다: {path} ({exc})") from exc


# ── 스킬의 글 한 장 ───────────────────────────────────────────────────────
# 받아 둔 것에서 짓는 스킬의 references 글(원장 목록 · 메뉴 나무) — 설정 저장소의 스킬에서 지어 커밋하고, 설치된 사본은 --out 의 파일에만 쓴다
def doc_target(here: pathlib.Path, out: str | None, default: pathlib.Path, what: str, command: str) -> pathlib.Path:
    """글을 쓸 자리 — ``out``, 없으면 스킬의 references 한 장(``default``). 스킬의 글은 설정 저장소 안의 스킬에서만 고친다 — 설치된 사본에서
    고치면 커밋할 곳이 없고 다음 설치가 덮는다. ``here`` 는 스킬의 scripts 폴더다. 설정 저장소는 뿌리에 git 과 그 스킬의 검사 폴더
    (``_check/skills/<스킬>``)가 함께 선 자리다 — 홈 · 배포본 클론이 git 저장소여도 설치된 사본 곁에는 검사 폴더가 없다. 글을 짓기 전에
    부른다(쓰기는 ``write_doc``)."""
    root = here.parents[3]
    if not out and not ((root / ".git").exists() and (root / "_check" / "skills" / here.parent.name).is_dir()):
        raise Stop(EXIT_ARGS, "args", f"이 스킬은 설치된 사본이라 스킬의 {what}을 고쳐도 다음 설치가 덮는다. 다음: --out <파일.md> 로 이 PC 의"
                                      f" {what}을 짓거나, 설정 저장소의 스킬에서 {command} 를 돌려 커밋한다")
    return pathlib.Path(out or default)


def refuse_shrinking(target: pathlib.Path, out: str | None, measured: list, unfetched: list, command: str, sample: str) -> None:
    """공용 목록(스킬의 references — ``out`` 이 없을 때)을 다시 지으면 지금 그 글이 잰 원장(``measured``) 가운데 이 PC 에 안 받은
    원장(``unfetched``)의 마디가 「안 받음」으로 줄어든다 — 그런 원장이 있으면 Stop(인자). 그 글은 한 PC 가 재어 다른 PC 에 뿌리는
    것이라 잰 것을 지우지 않는다. 이 PC 의 목록(``--out``)과 처음 재는 원장은 막지 않는다. ``sample`` 은 그 원장을 표본만큼 받는 명령이다."""
    lost = [n for n in unfetched if n in set(measured)]
    if out or not lost:
        return
    names = " · ".join(lost[:5]) + (f" 외 {len(lost) - 5}" if len(lost) > 5 else "")
    raise Stop(EXIT_ARGS, "args", f"공용 목록({target.name})이 잰 원장 {len(lost)} 개를 이 PC 에 안 받아({names}) 다시 지으면 그 마디가 지워진다."
                                  f" 다음: {sample} 로 그 원장의 표본을 받은 뒤 다시 짓거나, 이 PC 의 목록은 {command} --out <파일.md> 로 짓는다")


def write_doc(target: pathlib.Path, text: str) -> None:
    """글 한 장을 utf-8 · ``\\n`` 으로 쓴다 — 폴더가 없으면 짓는다."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


# ── 사람 파일 ─────────────────────────────────────────────────────────────
# 한 손이 찾은 사람을 다음 손이 옮겨 적지 않고 받는 파일 — 주소록(스킬 company-directory)의 찾기가 --out 에 쓰는 people.json 이다.
# 사람을 받는 손은 다 같은 이름의 인자(PEOPLE_FLAG)로 받고 이 한 벌이 읽는다. 손마다 사람을 아는 열쇠만 고른다 — 메일 · 회의실은
# email, 문서함은 name + mail_id, 일정은 notes(그 사람의 공유 일정함). 파일의 꼴(꼴 번호 · 칸과 그 차례)은 이 자리가 들고, 쓰는 주소록이
# 여기서 받아 사람마다 PEOPLE_KEYS 의 차례로 쓴다 — 칸을 바꾸면 꼴 번호를 올리고, 읽는 쪽은 같은 번호만 읽는다
PEOPLE_FLAG = "--people-file"
PEOPLE_FORMAT = 1  # 사람 파일의 꼴 번호 — 칸을 바꾸면 올린다
PEOPLE_KEYS = ("name", "email", "mail_id", "empno", "dept", "dept_code", "grade", "job_title", "is_boss", "notes", "field")
PEOPLE_TEXT = tuple(k for k in PEOPLE_KEYS if k != "is_boss")   # 글자인 칸 — is_boss 만 참 · 거짓이라 people_of 가 따로 읽는다
PEOPLE_FIELDS = ("to", "cc", "bcc")
PEOPLE_HELP = "사람 파일 — 주소록(스킬 company-directory)의 찾기가 --out 에 쓴 people.json 그대로(여러 번 준다)"
PEOPLE_NEXT = "다음: 주소록(스킬 company-directory)으로 사람을 다시 찾아 --out 이 쓴 people.json 을 그대로 준다 — 손으로 고쳐 쓰지 않는다"


@dataclass(frozen=True)
class Person:
    """사람 파일의 한 사람 — 칸은 파일의 칸 그대로이고, ``where`` 는 그 사람이 든 자리(「파일:몇째」)다. 모르는 사실은 빈 글자다."""
    name: str
    email: str
    mail_id: str
    empno: str
    dept: str
    dept_code: str
    grade: str
    job_title: str
    is_boss: bool
    notes: str
    field: str
    where: str = ""

    def label(self) -> str:
        """사람에게 보일 한 줄 — 동명이인이 부서 · 직급으로 갈리게."""
        return " · ".join(x for x in (self.name, self.dept, self.grade or self.job_title) if x)


def add_people_file(parser, more: str = "") -> None:
    """사람 파일 인자 하나를 단다 — 이름 · 꼴(여러 번 · 안 주면 None) · 도움말이 손마다 같게."""
    parser.add_argument(PEOPLE_FLAG, dest="people_file", action="append", default=None, metavar="파일",
                        help=PEOPLE_HELP + (f" — {more}" if more else ""))


def people_of(paths) -> list[Person]:
    """사람 파일들 → 사람들(준 차례 · 파일 안 차례 그대로). 꼴이 아니면 Stop(인자) — 없거나 UTF-8 이 아닌 파일 · JSON 이 아닌 글 · 꼴
    번호가 다른 파일 · 칸이 빠졌거나 값의 꼴이 틀린 사람 · 사람이 하나도 없는 파일. 같은 사람이 두 번 들어도(받는 칸이 달라) 그대로
    낸다 — 한 번씩만 쓸 손은 ``distinct`` 를 거친다."""
    out: list[Person] = []
    for name in paths or ():
        path = pathlib.Path(name).expanduser()
        if not path.is_file():
            raise Stop(EXIT_ARGS, "args", f"사람 파일이 없다: {path}. {PEOPLE_NEXT}", stepped=True)
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError as exc:
            raise Stop(EXIT_ARGS, "args", f"사람 파일이 UTF-8 이 아니다: {path}. {PEOPLE_NEXT}", stepped=True) from exc
        except ValueError as exc:
            raise Stop(EXIT_ARGS, "args", f"사람 파일이 JSON 이 아니다: {path} ({exc}). {PEOPLE_NEXT}", stepped=True) from exc
        except OSError as exc:
            raise Stop(EXIT_ARGS, "args", f"사람 파일을 못 읽었다: {path} ({exc})") from exc
        if not isinstance(raw, dict) or raw.get("format") != PEOPLE_FORMAT or not isinstance(raw.get("people"), list):
            raise Stop(EXIT_ARGS, "args", f"사람 파일의 꼴이 아니다(format {PEOPLE_FORMAT} 과 people 목록이 든다): {path}. {PEOPLE_NEXT}", stepped=True)
        if not raw["people"]:
            raise Stop(EXIT_ARGS, "args", f"사람 파일에 사람이 하나도 없다: {path}")
        for i, row in enumerate(raw["people"], 1):
            where = f"{path.name}:{i}"
            bad = ("사람이 객체가 아니다" if not isinstance(row, dict) else
                   next((f"칸 {k} 가 없거나 글자가 아니다" for k in PEOPLE_TEXT if not isinstance(row.get(k), str)), "")
                   or ("칸 is_boss 가 참 · 거짓이 아니다" if not isinstance(row.get("is_boss"), bool) else "")
                   or (f"칸 field 가 {' · '.join(PEOPLE_FIELDS)} 가운데 하나가 아니다" if row.get("field") not in PEOPLE_FIELDS else "")
                   or ("이름이 비었다" if not row["name"].strip() else ""))
            if bad:
                raise Stop(EXIT_ARGS, "args", f"사람 파일의 {where} — {bad}. {PEOPLE_NEXT}", stepped=True)
            out.append(Person(**{k: row[k].strip() for k in PEOPLE_TEXT}, is_boss=row["is_boss"], where=where))
    return out


def distinct(people) -> list[Person]:
    """한 사람은 한 번 — 사번 · 메일 주소 · Notes 이름 · (이름, 메일 ID) 가운데 먼저 찬 것으로 같은 사람을 가린다(이름만으로는 안 가린다 —
    동명이인이 하나로 접힌다). 먼저 든 줄이 남는다."""
    seen, out = set(), []
    for p in people:
        key = (("empno", p.empno) if p.empno else ("email", p.email.casefold()) if p.email else
               ("notes", notes_key(p.notes)) if p.notes else ("name", p.name, p.mail_id.casefold()))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def people_mails(paths=(), *, people: list[Person] | None = None) -> tuple[list[str], list[str]]:
    """사람 파일들(``people_of`` · 한 사람은 한 번 ``distinct``) → (메일 주소, 주소가 없는 분의 말 「이름 · 부서(파일:몇째)」) — 사람을 메일
    주소로 아는 손(회의실 · Teams 창)이 쓴다. 세션 앞 거름이 이미 읽은 사람이 있으면 ``people`` 로 받아 파일을 다시 안 읽는다. 주소 없는
    분을 막는 말은 멈춤 · 막는 까닭으로 꼴이 손마다 달라 손이 든다."""
    emails, no_mail = [], []
    for p in distinct(people_of(paths) if people is None else people):
        if p.email:
            emails.append(p.email)
        else:
            no_mail.append(f"{p.label()}({p.where})")
    return emails, no_mail


# 주소 · 사람 글 파일 — 주소록의 찾기가 --out 에 쓰는 to.txt · people.txt 의 꼴. 한 줄에 하나이고 LINE_COMMENT 뒤는 버린다(쓰는 쪽이 머리 줄에
# 그 찾기의 말을 단다). 주소 칸 한 칸에는 주소 여럿을 ADDRESS_SPLIT 으로 이어 준다
LINE_COMMENT = "#"
ADDRESS_SPLIT = re.compile(r"[\s,;]+")             # 빈칸 · 쉼표 · 쌍반점


def numbered_lines(text: str) -> list[tuple[int, str]]:
    """주소 · 사람 글 파일의 글 → (줄 번호 · 1 부터, 줄) — 한 줄에 하나, ``LINE_COMMENT`` 뒤는 버리고 빈 줄은 뺀다. 줄을 「파일:줄」 로 대는 손이 쓴다."""
    return [(n, x) for n, x in ((n, line.split(LINE_COMMENT, 1)[0].strip()) for n, line in enumerate(text.splitlines(), 1)) if x]


def text_lines(text: str) -> list[str]:
    """주소 · 사람 글 파일의 글 → 줄들 — ``numbered_lines`` 의 줄만."""
    return [x for _, x in numbered_lines(text)]


def split_addresses(chunks) -> list[str]:
    """글 조각들(주소 칸의 값 · 글 파일의 줄)의 주소 — ``ADDRESS_SPLIT`` 으로 나누고, 같은 주소(대소문자 무시)는 처음 것 한 번."""
    out, seen = [], set()
    for chunk in chunks:
        for a in ADDRESS_SPLIT.split(chunk):
            if a and a.casefold() not in seen:
                seen.add(a.casefold())
                out.append(a)
    return out


def notes_key(notes: str) -> str:
    """Notes 이름을 견줄 꼴 — 「CN=홍길동/OU=…/O=…」 와 줄인 꼴 「홍길동/…/…」 을 같게(마디마다 「이름=」 을 떼고 대소문자를 안 가린다)."""
    parts = [p.split("=", 1)[-1].strip() for p in (notes or "").strip().split("/")]
    return "/".join(parts).casefold() if any(parts) else ""


# ── 날 말 ─────────────────────────────────────────────────────────────────
WEEKDAYS = "월화수목금토일"                        # date.weekday() 의 0 ~ 6 — 답에 요일을 실어 모델이 요일을 제 셈으로 짐작하지 않게
WEEKEND = (5, 6)                                   # date.weekday() 의 토 · 일 — 회사가 일하지 않는 날(비는 때 · 반복 회차를 안 세운다)
DAY_WORDS = {"오늘": 0, "today": 0, "내일": 1, "tomorrow": 1, "모레": 2}   # 날 말 → 오늘에서 며칠 뒤
# 날짜(date_of)만 받는 자리가 날 말을 어떻게 주라고 이르나 — 그 명령의 --help 와 멈추는 말이 함께 쓴다
DAY_COUNT = "요일 · 「다음 주 금요일」 같은 말은 안 받는다 — 어느 날을 뜻하나를 정해 YYYY-MM-DD 로 준다"
# 요일 말(「금요일」 · 「다음 주 금요일」)이 어느 날인가는 말한 맥락을 읽어야 서는 판단이다 — 손이 규칙 하나로 고르면 틀린 날을 조용히 낸다.
# 손은 고르지 않고 셈만 댄다: 요일 말이 오면 오늘과 앞으로 세 주의 날짜 · 요일 표(``weeks_word``)를 돌려주고, 모델이 그 표에서 날을 정한다
WEEKDAY_WORD = re.compile(r"[월화수목금토일]요일")
WEEKS_SHOWN = 3                                    # 표에 내는 주의 수 — 이번 주부터
DAY_HELP = "오늘 · 내일 · 모레 · YYYY-MM-DD"


def weeks_word(today: _date) -> str:
    """이번 주부터 ``WEEKS_SHOWN`` 주의 날짜 · 요일 표 한 줄 — 요일로 말한 날을 모델이 세지 않고 고르게."""
    monday = today - _timedelta(days=today.weekday())
    weeks = []
    for w in range(WEEKS_SHOWN):
        days = [monday + _timedelta(days=7 * w + d) for d in range(7)]
        weeks.append(" ".join(f"{WEEKDAYS[d.weekday()]} {d.month}/{d.day}" for d in days))
    return " | ".join(weeks)


def weekday_help() -> str:
    """--help 머리에 싣는 요일 말 한 줄 — 손이 요일을 고르지 않는다는 것과 이번 주부터의 날짜 표(``day_of`` 가 멈추며 돌려주는 그 표)."""
    return f"요일로 말한 날은 어느 날인지 정해 날짜로 준다(손이 고르지 않는다) — 날짜 표: {weeks_word(_datetime.now(SEOUL).date())}"


def day_of(text: str | None, today: _date, lead: str = "") -> _date:
    """사람이 준 날 — 날 말(``DAY_WORDS`` · 대소문자 무시)이나 ``YYYY-MM-DD``. 비면 오늘이다. 요일 말은 날을 고르지 않고 Stop(인자)으로
    날짜 표를 돌려준다. 그 밖에 꼴이 아니면 Stop(인자) — 말이 받는 꼴과 오늘을 든다. ``lead`` 를 주면 멈추는 말 앞에 「<lead> — 」 로
    무엇이 틀렸나를 붙인다(「--until 은 반복의 끝 날이다」)."""
    head = f"{lead} — " if lead else ""
    word = (text or "오늘").strip().lower()
    if word in DAY_WORDS:
        return today + _timedelta(days=DAY_WORDS[word])
    if WEEKDAY_WORD.search(word):
        raise Stop(EXIT_ARGS, "args", f"{head}요일로 말한 날은 손이 고르지 않는다: {text!r}. 다음: 말한 맥락으로 어느 날인지 정해 YYYY-MM-DD 로 "
                                      f"준다 — {today_word()} · 날짜 표: {weeks_word(today)}", stepped=True)
    got = _real_date(word)
    if got is None:
        raise Stop(EXIT_ARGS, "args", f"{head}날은 {DAY_HELP} 가운데 하나로 준다: {text!r}. 다음: 그 꼴로 다시 준다({today_word()})", stepped=True)
    return got


# ── 서울 시각 · 날짜의 꼴 ───────────────────────────────────────────────────
# 일정 · 회의실이 주고받는 시각 — 일정의 show --free 가 낸 start · end 를 회의실의 free · preview 가 그대로 받는다. 받는 꼴과 답의 꼴이
# 한 벌이라 여기 하나만 둔다
SEOUL = _timezone(_timedelta(hours=9), "KST")      # 서울은 일광 절약이 없어 +09:00 고정이다 — 윈도의 zoneinfo 는 tzdata 없이 서울을 모른다
STAMP_FORM = "%Y-%m-%d %H:%M"                      # 서울 벽시계 — 받는 꼴이자 답의 start · end 꼴
STAMP_HELP = "YYYY-MM-DD HH:MM(서울)"
DATE_FORM = re.compile(r"\d{4}-\d{2}-\d{2}")       # 날짜는 이 꼴만 — fromisoformat 은 「20261120」 · 「2026-W47-5」 도 받는다


def _real_date(word: str) -> _date | None:
    """``YYYY-MM-DD`` 꼴의 있는 날 — 꼴이 아니거나 없는 날(2026-13-45 · 2026-02-30)이면 None."""
    if not DATE_FORM.fullmatch(word):
        return None
    try:
        return _date.fromisoformat(word)
    except ValueError:
        return None


def today_word() -> str:
    """멈추는 말에 싣는 오늘 — 모델이 「내일」 · 「다음 주 금요일」 을 제 셈으로 날짜로 바꿀 때 기댈 자리."""
    today = _datetime.now(SEOUL).date()
    return f"오늘은 {today.isoformat()} {WEEKDAYS[today.weekday()]}요일"


def date_of(text: str | None, lead: str = "날은") -> _date:
    """사람이 준 날짜 — 있는 날의 ``YYYY-MM-DD`` 만. 아니면 Stop(인자) — 말은 ``lead``(「--since 는」 처럼 무엇이 틀렸나) · 받는 꼴 · 오늘을
    든다. 날 말(오늘 · 내일)까지 받는 자리는 ``day_of``."""
    got = _real_date((text or "").strip())
    if got is None:
        raise Stop(EXIT_ARGS, "args", f"{lead} 있는 날의 YYYY-MM-DD 로 준다: {text!r}. 다음: {DAY_COUNT}({today_word()})", stepped=True)
    return got


WORD_STAMP = re.compile(r"(.+?)\s+(\d{1,2}:\d{2})")   # 「<날 말> HH:MM」 — 「내일 15:00」


def stamp_of(text: str | None) -> _datetime:
    """서울 벽시계 ``YYYY-MM-DD HH:MM`` 이나 「<날 말> HH:MM」(오늘 · 내일 · 모레) → 서울 시간대가 붙은 시각. 요일 말이 든 시각은 날을 고르지
    않고 Stop(인자)으로 날짜 표를 돌려준다(``day_of``). 그 밖에 꼴이 아니면 Stop(인자) — 말이 받는 꼴을 든다."""
    word = (text or "").strip()
    try:
        return _datetime.strptime(word, STAMP_FORM).replace(tzinfo=SEOUL)
    except ValueError as exc:
        m = WORD_STAMP.fullmatch(word)
        if m:
            today = _datetime.now(SEOUL).date()
            try:
                if m.group(1).lower() in DAY_WORDS or WEEKDAY_WORD.search(m.group(1)):
                    return _datetime.combine(day_of(m.group(1), today), _datetime.strptime(m.group(2), "%H:%M").time(), SEOUL)
            except ValueError:
                pass
        tomorrow = _datetime.now(SEOUL).date() + _timedelta(days=1)
        raise Stop(EXIT_ARGS, "args", f"시각은 {STAMP_HELP} 나 「<날 말> HH:MM」(「내일 15:00」) 꼴로 준다: {text!r}. 다음: 「3시」 · 「오후 3시」 "
                                      f"같은 말은 안 받는다 — {today_word()}이니 24 시로 준다(내일 오후 3시면 「{tomorrow.isoformat()} 15:00」 · "
                                      "「내일 15:00」)", stepped=True) from exc


def stamp(t: _datetime) -> str:
    """시각 → 서울 벽시계 ``YYYY-MM-DD HH:MM`` — ``stamp_of`` 가 받는 꼴 그대로라 답의 시각을 다음 명령(일정 · 회의실)에 그대로 준다."""
    return t.astimezone(SEOUL).strftime(STAMP_FORM)


# ── 빈 틈 셈 ──────────────────────────────────────────────────────────────
def gaps_of(busy, lo: _datetime, hi: _datetime, need: _timedelta) -> list[tuple[_datetime, _datetime]]:
    """``lo`` ~ ``hi`` 안에서 ``need`` 이상 비는 때를 (시작, 끝) 차례로 낸다. ``busy`` 는 바쁜 구간 ``(시작, 끝)`` 들이다 — 차례 ·
    겹침 · ``lo`` ~ ``hi`` 밖으로 삐져나감은 아무래도 된다(그 안으로 잘라 시작 차례로 겹친다). 시각은 다 시간대가 붙은 것이다."""
    out, at = [], lo
    for a, b in sorted((max(a, lo), min(b, hi)) for a, b in busy):
        if b <= a:
            continue
        if a - at >= need:
            out.append((at, a))
        at = max(at, b)
    if hi - at >= need:
        out.append((at, hi))
    return out


# ── 손가락의 표 ───────────────────────────────────────────────────────────
# 한 건을 다루는 손(일정 · 회의실)이 함께 쓰는 표의 칸과 거름 — 출발 × 바꿀 것 × 끝. 끝(End)과 거르는 차례(fingers)는 손마다 다르다:
# 일정의 끝은 「미리 보기의 key 를 받나」, 회의실의 끝은 「바꿀 것을 받나」를 들고, 거르는 차례도 그 뜻을 따라 갈린다
KEY_LENGTH = 16                                    # 확인 열쇠(보인 판의 해시)의 길이 — 16진 글자


@dataclass(frozen=True)
class Start:
    """출발 하나 — 앱의 화면 · 창 하나."""
    word: str        # 사람 말
    screen: str      # 그 화면이 무엇인가 — --help 의 지도
    takes: str = ""  # 그 출발을 고르는 인자 — 빈 글자면 아무것도 안 주면 이 출발이다

    @property
    def dest(self) -> str:
        """출발을 고르는 인자의 argparse 이름(``flag_dest``)."""
        return flag_dest(self.takes)


@dataclass(frozen=True)
class Change:
    """바꿀 것 하나 — 손가락 하나."""
    flags: tuple             # ((인자, argparse 의 덧값), …)
    starts: tuple            # 받는 출발
    word: str                # 사람 말 — 「 — 」 앞이 이름이다
    elsewhere: str = ""      # 받지 않는 출발에서 그 일을 어디서 하나 — 명령이 멈추며 댄다
    need: tuple = ()         # 이 손가락이 꼭 드는 출발
    unmeasured: tuple = ()   # 받되 회사에서 그 판을 아직 안 잰 출발 — --help 가 △ 로 표시하고 손이 사람에게 알린다

    @property
    def name(self) -> str:
        """바꿀 것의 이름 — 사람 말에서 「 — 」 앞."""
        return self.word.split(" — ")[0]


@dataclass(frozen=True)
class NotYet:
    """아직 없는 손가락 하나 — 회사에서 안 잰 화면 동작이라 짓지 않았다. 인자가 있으면 받아 두었다가 세션 전에 멈추며 어디서 하나를 댄다."""
    word: str                # 무엇을 못 하나
    where: str               # 사람이 어디서 하나
    flags: tuple = ()        # ((인자, argparse 의 덧값), …) — 모델이 짐작해 줄 만한 인자. 비면 --help 의 지도에만 선다
    again: str = ""          # 거듭 주면 이 손가락을 바란 것으로 읽는 바꿀 것(표의 열쇠 · 그 인자는 거듭을 적는 Action 으로 받는다)


class Again(argparse.Action):
    """한 번만 받는 칸 — 거듭 주면 ``<dest>_again`` 을 세워 ``refuse_not_yet`` 이 그 손가락(``NotYet.again``)을 바란 것으로 읽게 한다.
    argparse 기본은 뒤 값만 남겨 앞 값을 말없이 버린다."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            setattr(namespace, f"{self.dest}_again", True)
        setattr(namespace, self.dest, values)


def add_table_args(parser, starts: dict, changes: dict | None = None, not_yet: dict | None = None, *, metavar: str | None = None) -> None:
    """하위 명령 하나에 표의 인자를 세운다 — 출발을 고르는 인자(``metavar`` 는 그 값의 이름) · 바꿀 것의 인자 · 아직 없는 손가락의
    인자(받아 두었다가 세션 전에 멈춘다). 바꿀 것을 안 받는 끝은 ``changes`` · ``not_yet`` 을 안 준다. 안 준 인자는 다 None 이다(``given``)."""
    for s in starts.values():
        if s.takes:
            parser.add_argument(s.takes, default=None, help=f"출발 — {s.word}", **({"metavar": metavar} if metavar else {}))
    for rows, lead in ((changes or {}, ""), (not_yet or {}, "아직 없다 — ")):
        for row in rows.values():
            for flag, extra in row.flags:
                parser.add_argument(flag, **{"default": None, "help": lead + row.word, **extra})


def flag_dest(flag: str) -> str:
    """인자의 argparse 이름 — ``--add-to`` → ``add_to``."""
    return flag.lstrip("-").replace("-", "_")


def given(args, row) -> bool:
    """표의 줄(``Change`` · ``NotYet``)의 인자 가운데 하나라도 받았나."""
    return any(getattr(args, flag_dest(f), None) is not None for f, _ in row.flags)


def fingerprint(view) -> str:
    """보인 판의 열쇠 — 판 전체(JSON 으로 옮길 것)의 해시. 같은 판이면 늘 같은 글자이고, 무엇이든 달라지면 달라진다."""
    blob = json.dumps(view, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:KEY_LENGTH]


def refuse_not_yet(args, not_yet: dict, changes: dict) -> None:
    """아직 없는 손가락을 받았으면 사람이 어디서 하나를 대며 Stop(인자) — 거듭 준 칸(``NotYet.again``)도 그 손가락을 바란 것이다."""
    for n in not_yet.values():
        again = bool(n.again) and getattr(args, f"{flag_dest(changes[n.again].flags[0][0])}_again", False)
        if given(args, n) or again:
            raise Stop(EXIT_ARGS, "args", f"「{n.word}」 손가락은 아직 없다. 다음: {n.where}", stepped=True)


def pick_start(args, starts: dict) -> str:
    """부른 명령의 출발 — 출발을 고르는 인자 가운데 받은 것, 없으면 인자 없는 출발. 둘 이상 받았으면 Stop(인자)."""
    picked = [k for k, s in starts.items() if s.takes and getattr(args, s.dest, None) is not None]
    if len(picked) > 1:
        raise Stop(EXIT_ARGS, "args", f"출발은 하나다 — {' · '.join(starts[k].takes for k in picked)} 가운데 하나만 준다. 다음: 다룰 한 건의 "
                                      "인자 하나로 다시 부른다", stepped=True)
    return picked[0] if picked else next(k for k, s in starts.items() if not s.takes)


def refuse_foreign(args, changes: dict, start: str, word: str) -> None:
    """그 출발이 안 받는 손가락을 받았으면 그 일을 어디서 하나를 대며 Stop(인자)."""
    for c in changes.values():
        if given(args, c) and start not in c.starts:
            raise Stop(EXIT_ARGS, "args", f"「{word}」에는 「{c.name}」 손가락이 없다. 다음: {c.elsewhere}", stepped=True)


def refuse_end(starts: dict, ends: dict, start: str, end: str) -> None:
    """그 출발에 없는 끝이면 Stop(인자) — 이 출발의 끝과 출발을 고르는 인자를 댄다. 끝(``ends`` 의 값)의 꼴은 손마다 제 것이고 여기는 그
    ``starts`` · ``word`` 칸만 읽는다."""
    if start not in ends[end].starts:
        here = " · ".join(k for k, e in ends.items() if start in e.starts)
        raise Stop(EXIT_ARGS, "args", f"「{starts[start].word}」에서는 {end}({ends[end].word})를 못 한다 — 이 출발의 끝: {here}. 다음: 출발을 "
                                      f"바꾸거나({' · '.join(s.takes or k for k, s in starts.items())}) 끝을 바꾼다", stepped=True)


def refuse_missing(args, changes: dict, start: str, word: str, have=lambda c: False) -> None:
    """그 출발이 꼭 드는 손가락이 빠졌으면 Stop(인자). ``have(줄)`` 이 참이면 다른 인자가 그 줄을 채운 것이다."""
    missing = [c.flags[0][0] for c in changes.values() if start in c.need and not given(args, c) and not have(c)]
    if missing:
        raise Stop(EXIT_ARGS, "args", f"「{word}」에는 {' · '.join(missing)} 가 든다. 다음: 그 값을 더해 다시 부른다", stepped=True)


NOT_YET_HEAD = "아직 없는 손가락 (인자를 주면 세션 전에 사람이 어디서 하나를 대며 종료 2 로 멈춘다)"   # --help 지도의 그 절 머리


class MapHelp(argparse.RawDescriptionHelpFormatter):
    """--help 에서 argparse 의 인자 목록을 뺀다 — 인자는 지도(epilog)가 한 번만 든다."""

    def add_argument(self, action):
        """인자 줄을 안 싣는다."""


def start_usage(starts, value: str) -> str:
    """쓰임 줄의 출발 자리 — ``starts``(``Start`` 들) 가운데 값을 받는 출발의 인자와 그 값의 꼴(``value``). 새로 짓는 출발은 인자가 없어 대괄호로 묶는다."""
    takes = " | ".join(f"{s.takes} {value}" for s in starts if s.takes)
    return f"[{takes}] " if takes else ""


def map_head(thing: str) -> str:
    """--help 지도의 첫 줄 — 한 건을 다루는 손(``thing`` — 일정 · 예약 · 문서)의 출발 × 바꿀 것 × 끝."""
    return f"지도 — 출발 하나 × 바꿀 것 아무 조합 × 끝 하나. 한 번 부름이 {thing} 한 건을 한 번 다룬다"


# 「바꿀 것」 줄의 출발별 표시 — 꼭 든다 · 받되 안 쟀다 · 받는다 · 없다. 머리(changes_head)와 줄(change_lines)이 이 한 벌을 쓴다
MARK_NEED, MARK_UNMEASURED, MARK_TAKES, MARK_NONE = "●", "△", "○", "—"


def changes_head(unmeasured_word: str = "") -> str:
    """--help 지도의 「바꿀 것」 절 머리 — 표시의 뜻. ``unmeasured_word`` 를 주면 △(받되 그 말) 표시가 든다(``change_lines`` 의 같은 인자)."""
    marks = ([f"{MARK_NEED} 꼭 든다", f"{MARK_TAKES} 받는다"] + ([f"{MARK_UNMEASURED} 받되 {unmeasured_word}"] if unmeasured_word else [])
             + [f"{MARK_NONE} 없다"])
    return f"바꿀 것 ({' · '.join(marks)})"


def when_help(shown: str) -> str:
    """--help 머리의 날 · 시각 말 한 줄 — 받는 꼴과, 손이 읽은 때를 답의 어느 칸(``shown`` — 「when 으로」)으로 사람이 바로잡게 보이나."""
    return f"  날은 {DAY_HELP} · 시각은 \"<날> HH:MM\"(「내일 15:00」) — 답의 {shown} 사람이 바로잡게 보인다"


def change_lines(changes: dict, names: list, width: int, unmeasured_word: str = "") -> list[str]:
    """--help 지도의 「바꿀 것」 줄 — 손가락마다 출발별 표시(● 꼭 든다 · △ 받되 안 쟀다 · ○ 받는다 · — 없다)와 사람 말, 그 아래 — 의
    자리 · △ 의 자리. 아래 두 자리는 같은 말을 한 줄에 손가락을 모아 낸다(△ 는 안 잰 출발이 같은 손가락끼리)."""
    lines, elsewhere, unmeasured = [], {}, {}
    for c in changes.values():
        marks = " ".join(f"{k}{MARK_NEED if k in c.need else MARK_UNMEASURED if k in c.unmeasured else MARK_TAKES if k in c.starts else MARK_NONE}"
                         for k in names)
        lines.append(f"  {' · '.join(f for f, _ in c.flags):<{width}} {marks}   {c.word}")
        if c.elsewhere:
            elsewhere.setdefault(c.elsewhere, []).append(c.flags[0][0])
        if c.unmeasured:
            unmeasured.setdefault(tuple(c.unmeasured), []).append(c.flags[0][0])
    lines += [f"  {MARK_NONE} 의 자리({' · '.join(flags)}): {text}" for text, flags in elsewhere.items()]
    lines += [f"  {MARK_UNMEASURED} 의 자리({' · '.join([*flags, *starts])}): {unmeasured_word}" for starts, flags in unmeasured.items()]
    return lines


def not_yet_lines(not_yet: dict, changes: dict, width: int) -> list[str]:
    """--help 지도의 「아직 없는 손가락」 줄 — 부르는 인자(거듭이면 「인자 거듭」)와 무엇을 · 어디서."""
    def flags(n: NotYet) -> str:
        return f"{changes[n.again].flags[0][0]} 거듭" if n.again else " · ".join(f for f, _ in n.flags)
    return [f"  {flags(n):<{width}} {n.word} — {n.where}" for n in not_yet.values()]
