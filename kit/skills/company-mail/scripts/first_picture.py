"""웹페이지의 첫 화면이나 장표의 첫 장을 그림(PNG)으로 찍는다 — 그림의 크기, 글꼴과 그림이 오기를 몇 초 기다리나, 카드 · 표가 안 잘리게 아래 끝을 어디로 잡나가 여기서 정해지고, 브라우저를 띄우는 것은 `quiet_edge`, 찍은 그림을 메일에 세우는
것은 `mail_picture` 가 한다.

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
import time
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
ANSWER_S = 10        # 지면을 다 기다린 뒤 나머지 찍기에 더 주는 시간(초) — 넘으면 지면의 스크립트가 탭을 붙든 것이다
SCALE = 2            # 그림의 점을 몇 배로 촘촘히 찍나 — 배율을 키운 화면에서도 글자가 안 흐리다
SETTLE_S = 0.4       # 지면이 다 온 뒤 늦은 스타일을 기다리는 틈(초)
STILL_S = 2          # 움직이는 지면이 멎기를 기다리는 시한(초) — 쉼 없이 움직이는 지면은 여기서 찍는다
END_SPAN = (0.5, 1.4)    # 웹 그림의 아래 끝을 고르는 폭(화면 높이의 몇 배) — 이 안에 끊기는 것 없는 자리가 없으면 화면 높이에서 자른다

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

# ``%d`` 까지 한 번 내려갔다 온다 — 스크롤해야 나타나는 것이 빈 자리로 안 찍힌다
_WAKE = """(async far => {
  for (const y of [far - innerHeight, 0]) {
    scrollTo({top: y, left: 0, behavior: "instant"});
    await new Promise(done => setTimeout(done, 60));
  }
})(%d)"""

# 화면 아래쪽에 붙박인 띠를 감춘다 — 화면 높이와 다른 데서 끝나는 그림에서는 글 한가운데를 덮는다. svg 의 속은 그림의 내용이라 안 본다
_HIDE_BAR = """(() => {
  const walk = e => {
    const s = getComputedStyle(e);
    if (s.display === "none" || e.matches("svg")) return;
    if (s.position !== "fixed") { for (const c of e.children) walk(c); return; }
    if (e.getBoundingClientRect().top > innerHeight / 2) e.style.setProperty("visibility", "hidden", "important");
  };
  walk(document.body);
})()"""

# 지면에 놓인 것의 세로 자리(px) — ``things`` 는 가운데서 끊기면 안 되는 것(글줄 · 카드 · 표 · 그림)의 [위, 아래], ``edges`` 는 폭을 다
# 채운 바탕의 위 · 아래 끝(단락의 가장자리라 끊기는 것이 아니다), ``titles`` 는 제목의 아래 끝이다
_LAYOUT = """(() => {
  const W = innerWidth, H = innerHeight, things = [], edges = [], titles = [];
  const add = r => { if (r.width > 0 && r.height > 0) things.push([r.top, r.bottom]); };
  const boxed = s => s.backgroundColor !== "rgba(0, 0, 0, 0)" || s.backgroundImage !== "none" || s.boxShadow !== "none"
    || parseFloat(s.borderBottomWidth) > 0;
  const words = (e, r) => {
    for (const n of e.childNodes) if (n.nodeType === 3 && n.data.trim()) {
      const lines = document.createRange(); lines.selectNodeContents(n);
      if (r.height <= H / 2) add(r); else for (const line of lines.getClientRects()) add(line);
    }
  };
  const walk = e => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), wide = r.width >= W * 0.95;
    if (s.position === "fixed" || s.display === "none") return;
    if (e.checkVisibility({opacityProperty: true, visibilityProperty: true})) {
      if (e.matches("img, svg, canvas, video, table, iframe")) {
        if (wide && s.position === "absolute") return;
        add(r);
        if (!e.matches("table")) return;
      }
      if (e.matches("h1, h2, h3, h4, h5, h6")) titles.push(r.bottom);
      if (boxed(s) && wide) edges.push(r.top, r.bottom);
      else if (boxed(s) && r.height <= H) add(r);
      words(e, r);
    }
    for (const c of e.children) walk(c);
  };
  walk(document.body);
  return {things, edges, titles};
})()"""
BREATH = 32          # 마지막 것 아래에 남기는 숨(px) — 제목이 이 안에 있으면 제목 바로 뒤다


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
    return _still(send, view.width, _end(send, view) if form == "web" else view.height)


def _end(send, view: View) -> int:
    """웹 그림의 아래 끝(px)을 지면에서 재어 낸다 — 지면이 답을 안 주면 화면 높이다. 재기 전에 지면을 깨우고 아래 띠를 감춘다."""
    low, high = (round(view.height * share) for share in END_SPAN)
    send("Runtime.evaluate", {"expression": _WAKE % high, "awaitPromise": True})
    send("Runtime.evaluate", {"expression": _HIDE_BAR})
    said = send("Runtime.evaluate", {"expression": _LAYOUT, "returnByValue": True})
    layout = said.get("result", {}).get("value")
    return _clean_cut(layout, view.height, low, high) if layout else view.height


def _clean_cut(layout: dict, want: int, low: int, high: int) -> int:
    """``low`` ~ ``high`` 에서 아무것도 안 끊기는 자리 가운데 ``want`` 에 가장 가까운 것 — 없으면 ``want``. ``layout`` 은 ``_LAYOUT`` 의 답이다.
    빈 띠마다 단락의 가장자리를 먼저 고르고, 제목 바로 뒤의 빈 띠에서는 안 끝낸다 — 제목만 덩그러니 남는다."""
    spots = []
    for top, bottom in _gaps(layout["things"], high):
        if any(top - BREATH < y <= top + 1 for y in layout["titles"]):
            continue
        edges = [y for y in layout["edges"] if max(top, low) <= y <= bottom]
        spots += edges or [max(top + min(BREATH, (bottom - top) / 2), low if bottom >= low else 0)]
    return int(min((y for y in spots if low <= y <= high), key=lambda y: abs(y - want), default=want) + 0.5)


def _gaps(things: list, high: int) -> list[tuple[float, float]]:
    """맨 위부터 ``high`` 까지에서 아무것도 안 놓인 띠들의 (위, 아래)."""
    gaps, end = [], 0
    for top, bottom in sorted(thing for thing in things if thing[0] < high):
        if top > end + 1:
            gaps.append((end, top))
        end = max(end, bottom)
    return [*gaps, (end, high)] if end < high else gaps


def _still(send, width: int, height: int) -> bytes:
    """맨 위부터 ``height`` 까지의 PNG — 잇달아 찍은 두 장이 같으면 멎은 것이다. 끝내 안 멎으면 ``STILL_S`` 에 찍힌 것을 낸다."""
    shot = {"format": "png", "captureBeyondViewport": True, "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": 1}}
    until, last, data = time.monotonic() + STILL_S, None, send("Page.captureScreenshot", shot)["data"]
    while data != last and time.monotonic() < until:
        last, data = data, send("Page.captureScreenshot", shot)["data"]
    return base64.b64decode(data)
