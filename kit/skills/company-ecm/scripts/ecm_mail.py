"""문서가 붙어 온 메일을 찾아, 그 메일 화면에서 첨부를 두 번 눌러 받을 채비를 한다 — 문서함 에이전트가 말이 없고 보기 링크로도 못 받았을 때의 마지막 길이다.

부르는 꼴::

    with ecm_mail.holding(ecm, object_id) as note:      # note.url · note.press — ep_session.LinkWindow 에 그대로 준다

메일을 찾고 읽음 표시를 돌려놓는 일은 형제 스킬 company-mail 의 ``note_mail`` 이 한다. 여기는 그 문서의 판마다의 열쇠를 대 준다 — 메일에는 보낼 때의 판이 붙어 있다."""

from __future__ import annotations

import contextlib
import sys
from collections.abc import Iterator

from ecm_base import EcmError, HISTORY_PER_PAGE_MAX, SKILLS_HOME, ep_session
from ecm_server import Ecm

MAIL_SCRIPTS = SKILLS_HOME / "company-mail" / "scripts"


@contextlib.contextmanager
def holding(ecm: Ecm, object_id: str) -> Iterator:
    """그 문서가 붙은 메일의 ``note_mail.Note``. 메일의 첨부는 지금 판을 열므로 지난 판을 받을 때는 안 찾는다. 못 찾으면 까닭을 단 ``EcmError``."""
    try:
        _, rows = ecm.history(object_id, per_page=HISTORY_PER_PAGE_MAX)
    except ValueError as exc:     # 건수 칸이 수가 아닌 답
        raise EcmError(f"판 이력을 못 읽었다({exc})") from exc
    if any(v.current and v.object_id.lower() != object_id.lower() for v in rows):
        raise EcmError("메일의 첨부는 지금 판을 열어 지난 판은 이 길로 못 받는다")
    if str(MAIL_SCRIPTS) not in sys.path:
        sys.path.append(str(MAIL_SCRIPTS))
    try:
        import note_mail
        from mail_stop import Stop
    except ImportError as exc:
        raise EcmError(f"스킬 company-mail 이 곁에 없다({exc})") from exc
    try:
        with note_mail.to_press({object_id, *(v.object_id for v in rows)}, ep_session.session_path()) as note:
            yield note
    except Stop as exc:
        raise EcmError(str(exc)) from exc
