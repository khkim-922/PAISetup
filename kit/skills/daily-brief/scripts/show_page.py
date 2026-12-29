"""지은 HTML 한 장을 사람의 화면에 띄우고 할 말 한 줄을 낸다 — 메일 링크가 열리는 로그인 Edge 가 먼저고, 안 되면 이 PC 의 기본 브라우저다. 아무 데도 안 보낸다."""

from __future__ import annotations

import pathlib
import webbrowser

from edge import open_tab


def show(path: pathlib.Path) -> str:
    """지은 한 장을 띄운다 — 메일 링크가 열리는 로그인 Edge 가 먼저고, 안 되면 이 PC 의 기본 브라우저다. 내는 것 — 할 말 한 줄. 자리는 못 띄웠을 때만 든다."""
    uri = path.resolve().as_uri()
    done = open_tab(uri) is not None or webbrowser.open(uri)
    return "화면에 띄웠다" if done else f"화면에는 못 띄웠다 — 이 자리를 열어 보시라고 말씀드린다: {path.as_posix()}"
