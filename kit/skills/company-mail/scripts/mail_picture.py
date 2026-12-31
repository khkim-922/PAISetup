"""아뜰리에 지면의 첫 그림을 글 아래 세우고, 저장한 메일에서 그림이 깨졌나를 보아 알린다 — 못 찍었을 때 그림 없이 잇기, 깨졌을 때의 다음 걸음, 찍은 파일을 열어 보라는 말이 여기 있고, 무엇을 얼마나 크게 찍나는 `first_picture` 가 정한다.

부르는 꼴::

    png = mail_picture.page_picture("web", html)               # 찍어 이 PC 의 정한 자리에 남긴다 — 못 찍으면 None
    body = mail_picture.below(body, "web", title, html, png)   # 글 바로 아래 세운 HTML
    mail_picture.say_landed(box, inbox, unid, png, new=True)   # 저장한 뒤 — 온전한가를 말한다

그림은 덤이라 어느 걸음에서 져도 메일을 막지 않는다 — 진 것을 말하고 잇는다. 끊긴 세션도 그렇다 — 확인은 저장한 뒤라, 멈추면 같은
메일을 다시 저장하게 된다. 어떻게 찍나는 ``first_picture`` 가,
언제 부르나는 부르는 명령(``mail_draft`` · ``to_me``)이 든다.
"""

from __future__ import annotations

import base64
import hashlib
import pathlib

import body_images
import first_picture
import letter
import visible
from mail_kept import save_folder

PICTURE_DIR = "first-picture"  # 찍은 첫 그림을 남기는 자리 — 모델이 열어 본다
PNG_HEAD, PNG_TAIL = 24, 12    # PNG 의 머리(표지와 가로 · 세로까지) · 꼬리(끝 조각)의 바이트 수


def page_picture(form: str, html: str) -> bytes | None:
    """지면의 첫 그림(PNG) — 창 없는 Edge 로 찍고 임시 폴더의 제 자리(``PICTURE_DIR``)에 남긴다. 못 찍으면 그 말을 내고 None."""
    import quiet_edge   # Windows 의 관을 쓰는 조각이라 찍을 때만 싣는다 — 다른 명령은 그 밖의 자리에서도 선다
    try:
        with quiet_edge.tab(first_picture.limit_s(form)) as send:
            png = first_picture.shoot(send, form, html)
    except (quiet_edge.NoEdge, OSError, RuntimeError) as exc:
        print(f"⚠ 첫 그림을 못 찍었다({exc}) — 그림 없이 잇는다")
        return None
    _keep(png, save_folder(PICTURE_DIR))
    return png


def _keep(png: bytes, folder: pathlib.Path) -> None:
    """찍은 그림을 파일로 남기고 그 자리를 낸다 — 비었나 · 깨졌나는 그림을 열어 본 눈만 안다. 이름은 그림의 지문이라 같은 그림은 한 파일이다."""
    path = folder / f"{hashlib.sha256(png).hexdigest()[:12]}.png"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png)
    except OSError as exc:
        print(f"⚠ 찍은 첫 그림을 파일로 못 남겼다({exc}) — 띄운 창에서 사람이 본다")
        return
    print(f"첫 그림: {path} — 열어서 빈 자리 · 깨진 글자 · 덜 뜬 그림이 없나 보고, 이상하면 사람에게 그대로 알린다")


def below(body: str, form: str, title: str, page: str, png: bytes) -> str:
    """글(HTML) 바로 아래 그림을 세운 글. 그림은 ``data:`` 로 싣고, 저장하는 길(새 메일은 저장 요청, 나머지는 웹메일 편집기)이 그 메일의
    본문 조각으로 뗀다."""
    return body + letter.picture_block(form, title, page, "data:image/png;base64," + base64.b64encode(png).decode("ascii"))


def say_landed(box, inbox, unid: str, png: bytes, *, new: bool) -> None:
    """저장한 메일에 그림이 온전히 섰나를 말한다(``landed``) — 저장 답은 그림이 깨져도 참이다. ``new`` 는 새 메일로 저장했나로, 깨졌을 때의
    다음 걸음을 가른다."""
    whole, why = landed(box, inbox, unid, png)
    if whole:
        print("첫 그림: 저장한 메일에 온전히 섰다")
    elif whole is None:
        print(f"⚠ 첫 그림이 온전한지 못 가렸다({why}) — 띄운 창에서 사람이 본다")
    else:
        print("⚠ 첫 그림이 저장한 메일에서 깨졌다 — 이대로 보내면 받는 분께 깨진 그림이 간다. 사람에게 알린다")
        print(f"다음: draft draft {unid} 에 같은 글 · 같은 --picture 를 줘 웹메일 편집 화면으로 다시 넣는다" if new else
              f"다음: draft draft {unid} 에 같은 글만 줘 그림을 걷고 파일만 붙인다")


def landed(box, inbox, unid: str, png: bytes) -> tuple[bool | None, str]:
    """저장한 본문의 그림을 받아 보낸 ``png`` 가 그 안에 온전히 있나 — (참 · 거짓 · 못 가렸으면 None, 못 가린 까닭). 크기가 같고 끝까지 있으면
    그 그림이다. 본문에 ``data:`` 로 남은 그림은 서버가 조각으로 안 뗀 것이라 온전하지 않다."""
    def asked(ask):
        return body_images.refusing(ask, through=(), refuse=(inbox.MailboxError,))
    try:
        sources = visible.parse(asked(box.body)(unid) or "").images
    except body_images.Refused as exc:
        return None, str(exc)
    why = ""
    for src in sources:
        if src.lower().startswith("data:"):
            return False, ""
        try:
            got = asked(box.body_image)(src)
        except body_images.Refused as exc:
            why = str(exc)
            continue
        if got[:PNG_HEAD] == png[:PNG_HEAD] and got[-PNG_TAIL:] == png[-PNG_TAIL:]:
            return True, ""
    return (None, why) if why else (False, "")
