"""스킬 company-ecm 의 얇은 명령 — 형제 스킬 ep-login 의 받는 손으로 사내 세션을 맞춘 뒤 곁의 ECM 손(``ecm.py``)을 부른다.

부르는 꼴::

    python -X utf8 <이 스킬>/scripts/company_ecm.py <명령> [인자…]   # 명령 · 인자는 곁의 ecm.py 의 것 그대로(--help)

인자는 세션보다 먼저 ``ecm.checked_args`` 로 한 번만 가린다 — ``--help`` · 틀린 인자 · 서버 없이 가릴 수 있는 틀린 값은 세션 없이
끝난다. 세션이 드는 명령은 받는 손의 바퀴(``ep_session.session_first``)로 세션 파일을 맞춰 가린 인자로 ``ecm.run`` 을 돈다 — 읽기만
하는 명령은 남은 세션 파일부터, 잠그거나 올리거나 권한을 바꾸는 명령은 늘 받는 손부터다(어느 명령이 세션이 들고 바꾸는가는
``ecm.FINGERS`` 의 ``session`` · ``mutating``). 문서함 에이전트를 부르는 명령은 그 앞에 이 로그온의 평소 EP 로그인을 묻는다.

내는 것: 종료 값과 표준 오류의 말은 ``ecm.py`` 의 것 그대로다(범례는 ``ecm.py --help``). 받는 손이 세션을 못 세우면 바탕
``ep_command.no_session`` 의 말과 값으로 내고, ECM 넘김만 이 손의 말이다.

환경변수 — ``ecm.py`` 가 읽는 것(``ECM_URL`` · ``ECM_AGENT_URL`` …)은 그 머리말이, 받는 손의 대역(``EP_SESSION_HAND``)은 ``ep_session.py`` 가 든다
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


class SessionGone(Exception):
    """ecm.py 가 EXIT_SESSION 으로 끝났다 — session_first 의 expired 로 옮기는 신호. 메시지는 그 판의 ecm.py 가 표준 오류에 내려던 말이다."""


ECM_HANDOFF_WORD = "EP 로그인은 섰는데 받는 손이 ECM 넘김을 화면 없이 못 따라갔다 — 다시 로그인할 일은 아니다(스킬 ep-login 이 탭 하나를 잠깐 연다)"
NO_ORDINARY_WORD = ("이 로그온에 평소 Edge 의 EP 로그인이 없다 — 이 PC 의 문서함 에이전트는 그 로그인이 있어야 문서를 연다. 다음: 스킬 ep-login 의 "
                    "입구를 ecm 으로 부른 뒤(login.sh ecm — 사용자의 평소 Edge 에서 EP 로그인이 선다) 같은 명령을 다시 돌린다")
ORDINARY_UNSURE_WORD = "이 로그온의 평소 EP 로그인이 섰는지는 모른다 — 문서가 안 열리면 사용자가 평소 Edge 에서 EP 에 로그인한 뒤 같은 명령을 다시 돌린다"
SESSION_REFUSED_WORD = "ECM 이 세션을 안 받았다"


def main(argv: list[str]) -> int:
    """명령 한 판 — 인자를 한 번 가리고, 세션이 드는 줄이면 받는 손의 바퀴(``session_first``)로 세션을 맞춰 ``ecm.run`` 을 돈다."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))   # -I 로 돌면 이 폴더가 sys.path 에 없다
    ecm = importlib.import_module("ecm")
    ecm.ep_command.utf8_out()
    try:
        args = ecm.checked_args(argv)      # --help · 틀린 인자 · 서버 없이 가릴 수 있는 틀린 값은 세션 없이 여기서 끝난다
    except ecm.REPORTED as exc:
        return ecm.report(exc)
    finger = ecm.FINGERS[args.command]
    if not finger.session:
        return ecm.run(args)
    ep = ecm.ep_session
    if ecm.uses_agent(finger, args) and not ordinary_ready(ep):
        print(NO_ORDINARY_WORD, file=sys.stderr)
        return ecm.EXIT_SESSION
    try:
        return ep.session_first(lambda file: run_held(ecm, args, file), ("ecm",), expired=(SessionGone,),
                                file_first=not finger.mutating)
    except ep.NoSession as exc:
        return tell_no_session(ecm, exc.got)
    except SessionGone as exc:
        print(exc, file=sys.stderr)
        return ecm.EXIT_SESSION


def run_held(ecm, args: argparse.Namespace, file) -> int:
    """세션 파일 ``file`` 로 ``ecm.run`` 을 한 판 돈다(준 ``--session`` 이 이긴다). ECM 이 세션을 안 받으면(``EXIT_SESSION``) 그 판이 표준
    오류에 내려던 말을 실어 ``SessionGone`` 으로 올린다 — 받는 손의 바퀴가 새 파일로 한 번 더 도는 신호다. 말을 담아 두는 까닭: 안 담으면
    낡은 세션 파일로 돈 첫 판의 「세션이 끊겼다」 말이 다시 받아 선 판의 답 곁에 남아, 선 명령을 끊긴 것으로 읽게 한다."""
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            result = ecm.run(argparse.Namespace(**{**vars(args), "session": args.session or str(file)}))
    except BaseException:
        sys.stderr.write(said.getvalue())
        raise
    if result == ecm.EXIT_SESSION:
        raise SessionGone(said.getvalue().strip() or f"{SESSION_REFUSED_WORD}. {ecm.ep_command.NEXT_EP_LOGIN}")
    sys.stderr.write(said.getvalue())
    return result


def ordinary_ready(ep) -> bool:
    """이 로그온에 평소 EP 로그인이 있다고 볼 수 있나 — 형제 스킬 ep-login 의 읽기만 하는 답(``ep_session.ordinary_login``)을 받는다.
    섰다 → 참. 없다 → 거짓(문서함 에이전트를 부르기 전에 멈춘다). 해 봤다 · 가릴 수 없다(못 읽고 로그온 열쇠도 없다) · 못 가렸다 → 참이되 사람이 할 일을 한 줄 말한다 — 끝없이
    「입구부터」를 안 내게. 이 명령은 입구를 대신 부르지 않는다(하위 에이전트 안에서도 창을 안 띄운다)."""
    state = ep.ordinary_login()
    if state == ep.ORDINARY_MISSING:
        return False
    if state != ep.ORDINARY_STOOD:
        print(ORDINARY_UNSURE_WORD, file=sys.stderr)
    return True


def tell_no_session(ecm, got) -> int:
    """받는 손이 세션을 못 세운 갈래(``got.code``)를 사람에게 할 말과 종료 값으로 옮긴다 — ECM 넘김은 이 손의 말과 ``EXIT_SESSION``,
    나머지(로그인 끊김 · Edge 없음 · 받는 손의 고장)는 바탕 ``ep_command.no_session`` 의 말과 값이다."""
    if got.code == ecm.ep_session.ECM_HANDOFF:
        print(f"{ECM_HANDOFF_WORD}. {ecm.ep_command.NEXT_EP_LOGIN}", file=sys.stderr)
        return ecm.EXIT_SESSION
    stop = ecm.ep_command.no_session(got)
    print(stop, file=sys.stderr)
    return stop.code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
