"""지은 한 장을 제 이름의 자리에 하나만 남기고, 사람의 화면에 띄우고 할 말 한 줄을 낸다 — 다시 지은 것이 옛것을 갈고, 메일 링크가 열리는 로그인 Edge 가 먼저고, 안 되면 이 PC 의 기본 브라우저다. 아무 데도 안 보낸다."""

from __future__ import annotations

import contextlib
import pathlib
import webbrowser

import store
from edge import open_tab

FORMS = (".html", ".pdf")          # 한 장이 서는 꼴 — 우리 양식 · 아뜰리에가 앉힌 판


def keep(place: pathlib.Path, page: bytes, form: str) -> pathlib.Path:
    """한 장을 `place` 의 이름에 그 꼴(`form`)로 두고, 같은 이름으로 먼저 선 다른 꼴은 걷는다. 먼저 것이 열려 있어 못 갈면 그렇다고 하고 멈춘다. 내는 것 — 둔 자리."""
    out = place.with_suffix(form)
    try:
        store.replace(out, page)
    except PermissionError:             # 종이 보는 프로그램(Acrobat)은 연 파일을 잠근다
        raise SystemExit(f"못 두었다: 먼저 지은 {out.as_posix()} 가 열려 있다\n다음: 메일은 그대로 보내고, 그 파일을 닫으신 뒤 다시 맡겨 주시라고 말씀드린다") from None
    for old in FORMS:
        if old != form:
            with contextlib.suppress(PermissionError):      # 사람이 열어 둔 파일이다
                place.with_suffix(old).unlink(missing_ok=True)
    return out


def show(path: pathlib.Path) -> str:
    """지은 한 장을 띄운다 — 메일 링크가 열리는 로그인 Edge 가 먼저고, 안 되면 이 PC 의 기본 브라우저다. 내는 것 — 할 말 한 줄. 자리는 못 띄웠을 때만 든다."""
    uri = path.resolve().as_uri()
    done = open_tab(uri) is not None or webbrowser.open(uri)
    return "화면에 띄웠다" if done else f"화면에는 못 띄웠다 — 이 자리를 열어 보시라고 말씀드린다: {path.as_posix()}"
