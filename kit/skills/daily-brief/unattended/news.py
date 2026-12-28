"""「뉴스 브리핑 받기」의 고름을 본인의 메일 · 이름 · 부서와 함께 세계 뉴스 브리핑을 내는 사내 서버에 알린다. 고름이 마지막으로 알린 것(`choices.NEWS_FILE`)과 다를 때만 알리고(이름을 아직 못 알렸으면 같아도 알린다), 못 알리면 다음 보고를 마무리할 때(`settle.py`) 다시 알린다.

    news.py --dir <사용자 폴더>

끝 줄 — 사람에게 할 말. 종료 값 — 0 알렸거나 알릴 것이 없다 · 1 못 알렸다(고름은 그대로 남는다).
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import choices as CH
import cli
import company
import store as S
from secretary_base import utf8_out

URL_ENV = "INTELLIGENCE_URL"                     # 다른 서버로 알릴 때(시험장은 닫힌 문)
ATELIER_DOOR = company.SKILLS / "atelier-report" / "scripts" / "door.py"   # 뉴스 서버는 아뜰리에 서버와 한 PC 에 산다 — 그 PC 의 주소는 이 파일이 든다
ATELIER_HOST = re.compile(r'^DEFAULT_URL = "(?P<host>http://[^":/]+)', re.MULTILINE)
PORT, SUBSCRIBE = 8766, "/api/subscription"
ASK_S = 3                                        # 서버 한 번의 시한 — 보고가 이것을 오래 기다리지 않는다
TOLD, KEPT = "뉴스 브리핑 서버에 알렸습니다", "뉴스 브리핑 서버가 벌써 아는 대로입니다"
NOT_TOLD = "뉴스 브리핑 서버에는 아직 못 알렸습니다({why}). 다음 보고 때 다시 알립니다"
FIRST_LINE = "세계 뉴스 브리핑도 나올 때마다 본인 메일로 보내 드립니다. 원치 않으시면 보고 창의 「보고 맞추기」에서 끄실 수 있습니다."


def server() -> str:
    """뉴스 서버의 주소 — 모르면 `cli.Stop`."""
    if said := os.environ.get(URL_ENV):
        return said.rstrip("/")
    try:
        found = ATELIER_HOST.search(ATELIER_DOOR.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        found = None
    if not found:
        raise cli.Stop("서버 주소를 못 찾았습니다")
    return f"{found['host']}:{PORT}"


def send(url: str, who: dict[str, str], on: bool) -> None:
    """서버에 한 번 알린다(`who` 는 mail · 아는 만큼의 name · dept) — 받았다는 답이 아니면 `cli.Stop`. 사내 주소라 시스템 프록시를 안 탄다."""
    asked = urllib.request.Request(url + SUBSCRIBE, json.dumps({**who, "on": on}).encode("utf-8"), {"Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(asked, timeout=ASK_S) as got:
            answer = json.loads(got.read())
    except urllib.error.HTTPError as exc:
        raise cli.Stop(f"서버가 받지 않았습니다 — {exc.code}") from exc
    except (OSError, ValueError) as exc:
        raise cli.Stop("서버가 답하지 않습니다") from exc
    if not (isinstance(answer, dict) and answer.get("ok") is True):
        raise cli.Stop("서버가 받았다고 답하지 않았습니다")


def sync(folder: pathlib.Path) -> bool:
    """고름을 서버에 알린다 — 알렸으면 참, 벌써 알린 대로면 거짓. 못 알리면 `cli.Stop`."""
    if CH.unread(folder):                        # 끄셨는지 모르니 안 알린다
        raise cli.Stop("고르신 것을 적은 파일을 못 읽었습니다")
    on, told = CH.on(folder, CH.NEWS), CH.news_told(folder)
    if told.get("on") is on and told.get("name"):
        return False
    url = server()
    me = company.me()                            # 이름 · 부서는 주소록이 원본이고 적어 둔 것은 못 받을 때만 쓴다. 메일은 서버의 열쇠라 적어 둔 것이 먼저다
    got = {"mail": told.get("mail") or me.get("email"), "name": me.get("name") or told.get("name"), "dept": me.get("dept") or told.get("dept")}
    who = {k: v for k, v in got.items() if v}
    if told.get("on") is on and "name" not in who:
        return False
    if not who.get("mail"):
        raise cli.Stop("주소록에서 본인 메일 주소를 받지 못했습니다")
    try:
        held = {k: v for k, v in {**told, **who}.items() if k != "on" or v is on}
        S.write_json(folder / CH.NEWS_FILE, held)   # 고름이 바뀌는 판은 보내기 앞에 `on` 을 걷는다 — 서버는 받았는데 답만 잃으면 앞의 값이 거짓이 된다. 받은 신원을 남겨 주소록에 또 묻지 않는다
        send(url, who, on)
        S.write_json(folder / CH.NEWS_FILE, {"first": str(dt.date.today()), **held, "on": on})
    except OSError as exc:
        raise cli.Stop(f"알린 것을 적지 못했습니다({type(exc).__name__})") from exc
    return True


def tend(rows: list[str], folder: pathlib.Path, until: float) -> None:
    """보고를 마무리하며 알린다(`until` 이 지났으면 다음 보고가 알린다). 고르신 적 없이 처음 알린 날의 보고에는 그렇다는 한 줄을 첫 절 앞에 세운다 — 같은 날 다시 짓는 글에도. 못 알린 것은 「보고
    맞추기」의 그 칸이 말한다."""
    if time.monotonic() < until:
        with contextlib.suppress(cli.Stop):
            sync(folder)
    told, held = CH.news_told(folder), CH.read(folder)[CH.NEWS]
    if told.get("on") and told.get("first") == str(dt.date.today()) and not held.picked and FIRST_LINE not in rows:
        at = next((i for i, r in enumerate(rows) if r.startswith("## ")), len(rows))
        rows[at:at] = [FIRST_LINE, ""]


def main(argv: list[str] | None = None) -> int:
    """한 번 알리고 끝 줄을 낸다."""
    utf8_out()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", action=cli.Once, required=True, type=pathlib.Path, metavar="폴더", help="사용자 폴더")
    folder = ap.parse_args(argv).dir
    try:
        cli.say([TOLD if sync(folder) else KEPT])
    except cli.Stop as stop:
        cli.say([NOT_TOLD.format(why=stop.line)])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
