"""서버에 저장을 보내기 앞뒤를 지킨다 — 앞에서는 이 손이 다룰 수 있는 문서인가를 가리고, 뒤에서는 다시 읽어 바란 대로 됐나와 딴 칸이 안 흔들렸나를 본다.

앞의 문(``document_gate``)과 딴 칸 보기(``watch`` · ``drifted``)는 속성 화면을 저장하는 두 일(권한 · 속성)이 쓴다 — 저장 몸이 그 화면의 칸을 다 다시 싣기 때문이다. 다시 읽기
(``read_back``)는 등록 · 올리기 · 편집취소도 쓴다."""

from __future__ import annotations

from collections.abc import Callable

from ecm_base import EcmError, Grant, PropertyPage
from ecm_server import Ecm


# 속성 저장이 안 바꿔야 하는 칸 — 보낸 뒤 다시 읽어 흔들렸나 본다. 권한 저장은 이름도 안 바꾼다(속성 저장은 이름을 바꾼다)
SAVE_WATCHED = ("ecm_security_level", "ecm_open_flag", "ecm_folder_id", "MS_OWNER_NAME")


# 확인 열쇠가 안 맞을 때의 말 — 권한 · 속성 저장과 팀즈 보내기가 함께 쓴다
SAVE_KEY_STALE = "확인 열쇠가 이 판과 다르다 — 미리 보기를 다시 돌려 사람에게 보인 뒤 그 열쇠로 보낸다"


def document_gate(ecm: Ecm, object_id: str, what: str) -> tuple[PropertyPage, list[Grant]]:
    """속성 화면의 저장을 손으로 보내도 되는 꼴의 문서인가를 가르고 (속성 화면, 지금 권한 명단)을 낸다 — 이 손이 잰 꼴이 아니면 그
    까닭과 ``what``(권한 · 속성)을 대며 ``EcmError``. 권한 · 속성 패스의 미리 보기와 보내기가 다 이 문을 지난다."""
    page = ecm.property_page(object_id)
    why = page.unmeasured()
    if why:
        raise EcmError(f"이 문서의 {what}은 손으로 안 바꾼다 — {why}", stepped=True)
    return page, ecm.roles(object_id, page.value("MS_DOC_ID"))


def watch(page: PropertyPage, fields) -> dict[str, str]:
    """저장을 보내기 전에 지켜볼 칸의 지금 값을 쥔다."""
    return {f: page.value(f) for f in fields}


def drifted(again: PropertyPage, kept: dict[str, str]) -> list[str]:
    """보낸 뒤 다시 읽은 속성 화면에서 쥐어 둔 값과 달라진 칸 — 쥔 차례대로."""
    return [f for f in kept if again.value(f) != kept[f]]


def stop_on_drift(drift: list[str], head: str) -> None:
    """보낸 뒤 흔들린 칸이 있으면 ``head`` 로 시작하는 말로 멈춘다 — 사람이 화면에서 바로 되돌린다."""
    if drift:
        raise EcmError(f"{head}({', '.join(drift)})이 바뀌었다 — ECM 화면의 「컨텐츠 속성」에서 바로 되돌린다", stepped=True)


def read_back(read: Callable, sent: str, look: str):
    """보낸 뒤의 다시 읽기 하나 — 지면 까닭이 끊긴 세션이어도 보냈다는 말(``sent_but_unread_word``)의 ``EcmError`` 로 낸다. 세션 종료 값으로
    내면 부르는 쪽이 세션을 다시 세워 같은 명령을 한 번 더 돌린다."""
    try:
        return read()
    except EcmError as exc:
        raise EcmError(sent_but_unread_word(sent, exc, look), stepped=True) from exc


def sent_but_unread_word(sent: str, why: object, look: str) -> str:
    """바꾸는 요청을 보낸 뒤 다시 읽다 졌을 때의 말 — 보냈다는 것 · 진 까닭 · 다시 보내지 말고 무엇을 볼지. 「실패」로만 들리면 같은 것을 또
    보내거나 안 바뀐 것으로 안다."""
    return f"{sent} — 그 뒤 다시 읽어 확인하다 졌다({why}). 다시 보내지 않는다 — {look} 본다"
