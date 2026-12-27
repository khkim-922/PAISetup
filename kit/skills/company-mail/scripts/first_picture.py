"""웹페이지의 첫 화면 · 장표의 첫 장을 찍어 PNG 로 낸다 — 파일을 안 열어도 무엇인지 보이게 메일 본문에 설 그림이다.

부르는 꼴::

    import first_picture
    png = first_picture.shoot(send, "web", html)     # 부르는 쪽이 쥔 브라우저 탭으로 찍는다

``send(명령, 값)`` 은 브라우저 탭 하나에 개발자 도구 규약(CDP)의 명령을 보내 그 답(사전)을 받는 줄이다. 브라우저를 띄우고 닫는 일은 그 줄을
쥔 쪽이 하고, ``limit_s`` 를 넘기면 끊는다 — 이 스킬의 명령은 곁의 ``quiet_edge.tab``, 제 브라우저를 도는 앱은 그 탭의 줄을 넘긴다. 줄이 다르다고 그림이 달라지지 않게
크기 · 매체 · 기다림을 여기 한 자리가 든다. 부르는 쪽의 탭은 이 그림 한 장에 쓰고 버린다.
"""

from __future__ import annotations

import base64
import json
import re
from typing import NamedTuple


class View(NamedTuple):
    """형태 하나를 보는 화면 — 폭 · 높이(px) · 매체(``screen`` · ``print``) · 바깥 글꼴과 그림을 기다리는 시한(초)."""
    width: int
    height: int
    media: str
    wait_s: int


# 형태 → 그 첫 그림의 화면. 장표는 인쇄 매체로 연다 — 화면 매체의 장표는 장을 여백 · 넘기는 줄과 함께 늘어놓고, 인쇄 매체는 장을
# 여백 없이 쌓아 첫 화면이 곧 첫 장이다. 그 크기는 장 하나(A4 297 × 210 mm 를 96 dpi 로 편 값 — 세로 장은 뒤집는다)다. 시한을 넘기면 안 찍는다 — 회사 망은
# 바깥 것이 안 오기도 한다. 장표는 함께 붙는 PDF 가 기다리는 만큼 기다린다 — 짧으면 PDF 는 섰는데 그림만 빠진다
VIEWS = {"web": View(1280, 800, "screen", 10), "deck": View(1123, 794, "print", 30)}
# 세로 장표가 제 방향을 말하는 자리 — 아뜰리에가 문서의 <html> 에 단다
TALL_DECK = re.compile(r"""<html\b[^>]*\sdata-deck-page\s*=\s*["']?tall\b""", re.I)
ANSWER_S = 10        # 지면을 기다린 뒤 나머지 명령이 다 답하는 데 넉넉한 틈 — 넘으면 지면의 스크립트가 탭을 붙든 것이다
SCALE = 2            # 점은 두 배로 촘촘히 찍는다 — 배율을 키운 화면에서도 글자가 안 흐리다
SETTLE_S = 0.4       # 다 온 뒤 늦은 스타일이 자리 잡는 틈

# 글을 넣고 다 올 때까지 기다리는 한 걸음 — 다 왔으면 참, 시한을 넘기면 거짓. 다 왔나는 글을 넣기 시작한 뒤 단 load 로 듣는다 —
# readyState 는 바깥 스타일이 오는 중에도 complete 이고, 먼저 단 손은 document.open 이 걷는다. 글꼴은 자리를 잡으며 부르기 시작해 남은
# 시한만큼 더 기다린다 — 안 기다리면 대신 선 글꼴로 줄이 달리 꺾인다
_LOAD = """(async html => {
  const late = new Promise(done => setTimeout(done, %d, false));
  document.open();
  const loaded = new Promise(done => addEventListener("load", () => done(true), {once: true}));
  document.write(html); document.close();
  const whole = await Promise.race([loaded, late]);
  document.documentElement.offsetWidth;
  await Promise.race([document.fonts.ready, late]);
  await new Promise(done => setTimeout(done, %d));
  return whole;
})(%s)"""


def view_of(form: str, html: str) -> View:
    """그 지면의 첫 그림의 화면 — 세로 장표면 장표의 화면을 뒤집은 것이다."""
    view = VIEWS[form]
    return view._replace(width=view.height, height=view.width) if form == "deck" and TALL_DECK.search(html) else view


def limit_s(form: str) -> int:
    """그 형태를 찍는 데 줄 수 있는 가장 긴 시간(초) — 끝없이 도는 스크립트는 지면 안의 시한도 세우므로, 탭을 쥔 쪽이 이때 끊는다."""
    return VIEWS[form].wait_s + ANSWER_S


def shoot(send, form: str, html: str) -> bytes:
    """HTML 글 → 그 형태(``VIEWS`` 의 열쇠)의 첫 그림 PNG. 시한 안에 다 안 오면 ``TimeoutError``, 줄이 끊기면 그 줄의 예외가 그대로다."""
    view = view_of(form, html)
    send("Emulation.setDeviceMetricsOverride", {"width": view.width, "height": view.height, "deviceScaleFactor": SCALE, "mobile": False})
    # 등장 움직임이 끝난 꼴로 찍는다
    send("Emulation.setEmulatedMedia", {"media": view.media, "features": [{"name": "prefers-reduced-motion", "value": "reduce"}]})
    send("Emulation.setScrollbarsHidden", {"hidden": True})
    said = send("Runtime.evaluate", {"expression": _LOAD % (view.wait_s * 1000, SETTLE_S * 1000, json.dumps(html)), "awaitPromise": True,
                                     "returnByValue": True, "timeout": view.wait_s * 1000})
    if said.get("result", {}).get("value") is not True:
        raise TimeoutError("지면이 시한 안에 다 안 왔다")
    return base64.b64decode(send("Page.captureScreenshot", {"format": "png"})["data"])
