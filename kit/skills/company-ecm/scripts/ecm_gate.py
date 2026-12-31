"""기밀 · 핵심기술 · 등급을 못 읽은 문서를 대화에 들이기 전에 멈추고, 사람에게 물은 뒤에만 연다 — 읽기 · 편집 열기 · 고치기 · 올리기 미리 보기가 다 이 문을 지난다.

받은 파일을 떠도 된다는 말과 그 명령은 문을 지난 답에만 붙는다(``received_gated``). 안 지난 답은 그 파일을 열지 말라고 이른다(``RECEIVED_SHOWN``)."""

from __future__ import annotations

import pathlib
import shlex

from ecm_base import (ASK_BEFORE_AI, CAPTURE_PAGES, CAPTURE_SLIDES, Classified, GATE_RECEIVE, NO_KEEP_FLAG, POWERSHELL_SHOWN, READER_APPS,
    READER_GATE_FLAG, Security, SecurityUnread)
from ecm_server import Ecm


RECEIVED_SHOWN = ("사람이 보는 창이라 등급 문을 안 지났다: 이 파일은 스킬 drm-office-read 로 열지 않는다 — 글자 · 표 · 그림이 필요하면 "
                  "read {object_id} 로 받는다")


def gate(security: Security | None, *, ai_ok: bool, stopped: str, unread: str = "") -> Security | None:
    """등급 문의 판정 하나 — 문서의 글자 · 그림을 대화로 들이는 손가락(읽기 · 편집 열기 · 고치기 · 올리기 미리 보기)이 다 이것을
    지난다. 기밀 · 핵심기술 문서면 ``Classified``, 등급을 못 읽었으면(``security`` 가 None) ``SecurityUnread`` 로 멈추고, 그 말이
    멈춘 자리(``stopped``)와 사람에게 물을 것(``ASK_BEFORE_AI``)을 든다. ``unread`` 는 못 읽은 까닭이다.

    ``ai_ok`` 는 사람이 그 문서를 AI 로 보내도 된다고 답한 뒤에만 준다 — 그때는 묻는 문서도 넘긴다(못 읽은 판은 None)."""
    if security is None:
        if ai_ok:
            return None
        raise SecurityUnread(f"보안등급을 못 읽어({unread or '속성 화면에 등급 칸이 없다'}) {stopped}. {ASK_BEFORE_AI}")
    if security.ask_before_ai and not ai_ok:
        what = " · ".join(w for w, on in ((security.name, security.classified), ("핵심기술", security.core)) if on)
        raise Classified(f"{what} 문서라 {stopped}. {ASK_BEFORE_AI}")
    return security


def check_readable(ecm: Ecm, object_id: str, *, ai_ok: bool = False, stopped: str = GATE_RECEIVE) -> Security | None:
    """속성 화면을 읽어(``Ecm.security``) 등급 문(``gate``)을 지난다 — ``Security`` 를 낸다.

    ⚠ 받는 요청보다 먼저 부른다 — 받은 뒤 막으면 감긴 파일이 이미 PC 에 와 있다."""
    try:
        security = ecm.security(object_id)
    except SecurityUnread as exc:
        return gate(None, ai_ok=ai_ok, stopped=stopped, unread=str(exc))
    return gate(security, ai_ok=ai_ok, stopped=stopped)


def gated(args) -> bool:
    """이 판의 열쇠가 등급 문을 이미 지났나(``ecm_read.current_route`` 가 둔 ``args.gated``)."""
    return getattr(args, "gated", "") == args.object_id


def read_gate(ecm: Ecm, args) -> None:
    """남긴 장 · 남은 받은 파일로 답하는 길의 등급 문 — 같은 열쇠의 문을 ``read_key`` 가 이미 지났으면 다시 안 묻는다."""
    if not gated(args):
        check_readable(ecm, args.object_id, ai_ok=args.ai_ok)


def capture_command(path: pathlib.Path) -> str:
    """받은 파일의 표 · 그림을 뜨는 명령 한 줄 — 스킬 drm-office-read 의 그림 뜨기(덱은 장 찍기 · 그 밖은 쪽 · 표 · 엑셀 그림)에 등급 문의
    깃발과 남기지 않기를 붙인다(읽는 손에 주는 까닭과 같다 — 그 스킬의 남긴 자리에 등급 문을 안 지나는 사본이 안 생기게). 덱은 찍을 장만
    비워 둔다 — 어느 장을 볼지는 부르는 쪽이 안다."""
    deck = READER_APPS.get(path.suffix.lower()) == "PPT"
    return " ".join([*POWERSHELL_SHOWN, shlex.quote(str(CAPTURE_SLIDES if deck else CAPTURE_PAGES)), "-Path", shlex.quote(str(path)),
                     *(("-Slides", '"<장>"') if deck else ()), NO_KEEP_FLAG, READER_GATE_FLAG])


def received_gated(path: pathlib.Path) -> str:
    """받은 파일 줄의 뒤(등급 문을 지난 답만) — 에이전트 폴더의 그 파일을 drm-office-read 로 떠도 된다는 말과 그 명령."""
    return f"등급 문을 지났다: 표 · 그림은 {capture_command(path)} 로 뜬다"
