"""봇의 아이콘 — 모델이 그린 SVG 한 장을 Teams 앱이 받는 그림 둘로 뽑아 봇의 자료 폴더에 둔다.

부르는 꼴::

    got = draw(svg, bot)  # 그린 SVG 파일로 만든다 — None 이면 곁의 기본 그림이다. 뽑은 그림 둘의 자리(Icons)를 낸다
    got = drawn(bot)      # 만들어 둔 그림 둘의 자리 — 없으면 None. ``bot`` 은 전용 봇의 id, 안 주면 비서의 것이다

받는 SVG 는 ``viewBox="0 0 192 192"`` 이고 바탕 하나에 ``id="back"`` 이 붙는다. 바탕을 빼고 남은 그림의 테두리가 작은 선 아이콘이 된다 — 두 장을 따로 안 그려
색 그림과 선 그림이 어긋나지 않는다. 꼴이 다르면 Refused, 못 뽑았으면 Failed 이고 앞서 만든 그림은 그대로다. 그림은 메일 스킬이 내준 창 없는 Edge 로 뽑는다.
"""

from __future__ import annotations

import base64
import json
import pathlib
import shutil
import sys
from typing import NamedTuple
from xml.etree import ElementTree

import bot_settings as S
import teams_graph as G
import teams_rooms as R
from bot_run import Failed
from bot_skills import SKILLS

sys.path.append(str(SKILLS / "company-mail" / "scripts"))
import quiet_edge  # noqa: E402

BASIC = pathlib.Path(__file__).resolve().parent.parent / "assets"
COLOR, LINE = "face-color.png", "face-outline.png"
COLOR_PX, LINE_PX = 192, 32          # Teams 앱 파일이 받는 크기
BOX = f"0 0 {COLOR_PX} {COLOR_PX}"
LIMIT_S = 30
SHAPE = f'아이콘은 <svg viewBox="{BOX}"> 하나이고, 192 × 192 를 다 덮는 바탕에 id="back" 을 붙인다'
NOT_DRAWN = "아이콘 그림을 뽑지 못했습니다. 기본 그림을 쓰시려면 그렇게 말씀해 주세요"
PAGE = "<style>*{margin:0} svg{display:block;width:100vw;height:100vh}</style>"
# 선 그림은 흰 선과 투명한 바탕뿐이어야 한다. 굵기는 그림 안의 배율과 상관없이 화면의 점으로 잰다
LINED = ("<style>#back{display:none} svg *{fill:none!important;stroke:#fff!important;stroke-width:1.6px!important;stroke-dasharray:none!important;"
         "opacity:1!important;stroke-opacity:1!important;vector-effect:non-scaling-stroke}</style>")


class Icons(NamedTuple):
    color: pathlib.Path
    line: pathlib.Path


def _places(bot: str) -> Icons:
    return Icons(*(G.home() / S.of_bot(bot, name) for name in (COLOR, LINE)))


def drawn(bot: str = "") -> Icons | None:
    places = _places(bot)
    return places if all(p.exists() for p in places) else None


def _read(svg: pathlib.Path) -> str:
    try:
        text = svg.read_text(encoding="utf-8-sig")
        root = ElementTree.fromstring(text)
    except (OSError, ValueError, ElementTree.ParseError) as e:
        raise R.Refused(f"SVG 를 못 읽었다({e}) — {SHAPE}") from None
    if not root.tag.endswith("}svg") or root.get("viewBox") != BOX or not any(x.get("id") == "back" for x in root.iter()):
        raise R.Refused(SHAPE)
    return text


def _shot(send, page: str, px: int) -> bytes:
    send("Emulation.setDeviceMetricsOverride", {"width": px, "height": px, "deviceScaleFactor": 1, "mobile": False})
    send("Runtime.evaluate", {"expression": f"document.documentElement.innerHTML = {json.dumps(page)}"})
    return base64.b64decode(send("Page.captureScreenshot", {"format": "png"})["data"])


def draw(svg: pathlib.Path | None, bot: str = "") -> Icons:
    places = _places(bot)
    if svg is None:
        shutil.copyfile(BASIC / COLOR, places.color)
        shutil.copyfile(BASIC / LINE, places.line)
        return places
    page = PAGE + _read(svg)
    try:
        with quiet_edge.tab(LIMIT_S) as send:
            send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
            color, line = _shot(send, page, COLOR_PX), _shot(send, page + LINED, LINE_PX)
    except (quiet_edge.NoEdge, OSError, RuntimeError) as e:
        raise Failed(NOT_DRAWN, str(e)) from None
    places.color.write_bytes(color)
    places.line.write_bytes(line)
    return places
