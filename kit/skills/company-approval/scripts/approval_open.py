"""결재 문서 하나를 어떤 창으로 띄우나를 고른다 — 함을 안 대면 결재하기 · 배포받은 문서에 있나 보아 결재 창이나 접수 창으로, 임시저장이면 고치는 창으로, 아니면 보기 창으로 열고, 그 창에서 누르실 것과 찾아본 함을 말하며, Edge 를 실제로 여는 것은
`iams` 가 한다. 창 안의 단추는 누르지 않는다 — 결재 · 반려 · 상신 · 접수는 사람이 한다.

부르는 꼴 — 입구(approval.py)가 ``run(app, args, start)`` 하나를 부른다: app 은 세션을 쥔 ``iams.App``, args 는 입구의 argparse 값,
start 는 None. 답은 dict(JSON 하나로 찍힌다). 멈출 때는 ``ep_command.Stop``.

짜임 — 손(``run``)이 손가락을 엮는다: 함 고르기(``box_for``) → 창 주소(바탕 ``iams.window``) → 띄우기(``iams`` 의 ``browser`` · ``launch``).
문서 열쇠의 꼴 · 앱 안의 주소 · 결재함의 기간 · 문서 창의 주소 · SSO 넘김 주소 · Edge 띄우기는 바탕 ``iams`` 가 든다 — 쓰기 손이 저장한 뒤 같은 길로 창을 연다.

- 창의 단추는 주소의 ``_MENU_ACTION_`` 이 가른다 — 그 줄이 온 함의 화면이 여는 값 그대로(표 ``approval_table.BOXES`` 의 ``menu`` · ``by_type``).
  결재하기 함은 APPROVAL(참조 줄이면 REFERENCE), 결재진행 함도 APPROVAL, 배포받은 문서는 DISTRIBUTION, 임시저장은 고치는 창(``/iams/request.ex`` · SAVE),
  나머지는 보기만 하는 창이다. ``--box`` 를 안 주면 결재하기 함 · 배포받은 문서 함(기본 기간 — 오늘까지 한 달)에 그 열쇠(넷 다)의 줄이 있나를
  먼저 보고, 없으면 문서의 상태로 고른다(임시저장이면 고치는 창 · 아니면 보기 창). 어디까지 봤나는 답의 ``looked`` 가 댄다
- 사람의 브라우저에는 앱의 세션 쿠키가 없다 — 앱 주소를 SSO 넘김 화면의 ``redir_url`` 로 싸서 연다. 사내 세션이 사는 Edge 에서는 그 창이
  로그인 없이 서고, 평소 Edge 는 손으로 치는 로그인 화면에 떨어진다(``iams.OPENED_WORDS`` 가 사람에게 그 말을 한다 · 출처 글 「창을 띄우는 자리」).
  창 안의 단추는 결재 앱의 동작이라 이 손이 재지 않는다
"""

from __future__ import annotations

from datetime import date

from ep_command import EXIT_ARGS, Stop

import approval_table as table   # 표(BOXES) — 입구를 싣지 않는다
import iams            # 바탕 — 문서 열쇠 · 앱 안의 주소 · 결재함의 기간 · SSO 넘김 주소 · Edge 띄우기
DRAFTS = "drafts"
TODO = "todo"
PROGRESS = "progress"
RECEIVED = "received"
LOOK = (TODO, RECEIVED)                   # --box 없이 열 때 그 문서가 있나 보는 함 — 창에 사람이 누를 단추가 서는 함


# ── 함 고르기 ─────────────────────────────────────────────────────────────
def row_in(app, box_name: str, key: dict) -> tuple[dict | None, str]:
    """함 하나의 목록에서 그 문서(열쇠 넷이 다 같은 줄)의 줄과 어디까지 봤나의 말 — 없으면 (None, 말). 기간을 꼭 받는 함은 그 함의 기본 기간만 본다."""
    one = table.BOXES[box_name]
    span = iams.period(one, None, None, date.today())
    want = iams.key_of(key)
    seen = f"{box_name}({span[0]} ~ {span[1]})" if span else box_name
    for row in iams.box_rows(app, one, span):
        if iams.key_of(row) == want:
            return row, seen
    return None, seen


def box_for(app, args, key: dict) -> tuple[str, dict | None, list]:
    """창을 고를 함 · 그 함의 줄 · 어디까지 봤나(함과 기간). ``--box`` 를 줬으면 그 함 — 함의 줄에 따라 창이 갈리는 함(``by_type`` — 결재하기의
    참조 줄)이면 그 줄을 찾아 함께 낸다. 안 줬으면 창이 갈리는 함(``LOOK`` 의 차례 — 결재하기 · 배포받은)에 그 문서가 있나 보고, 없으면 문서
    보기 화면의 상태로 고른다(임시저장 → drafts · 그 밖 → 보기 창, 함 이름 빈 글자)."""
    if args.box:
        if not table.BOXES[args.box].get("by_type"):
            return args.box, None, []
        row, seen = row_in(app, args.box, key)
        return args.box, row, [seen]
    looked = []
    for name in LOOK:
        row, seen = row_in(app, name, key)
        looked.append(seen)
        if row is not None:
            return name, row, looked
    seed = iams.doc_row(app.page(iams.at(iams.VIEW, key)))
    if seed is None:
        raise Stop(EXIT_ARGS, "args", f"앱이 문서 {args.doc} 을 안 냈다 — 없거나 이 사람이 못 여는 것이다. 다음: box 의 id 를 다시 본다", stepped=True)
    return (DRAFTS if seed.get("RESULT_STATUS") == "SAVED" else ""), None, looked


# ── 손 ───────────────────────────────────────────────────────────────────
PRESS = {TODO: "결재 · 반려(참조 줄이면 참조 의견)는 사람이 그 창에서 누른다", DRAFTS: "고치고 상신하는 일은 사람이 그 창에서 한다",
         PROGRESS: f"결재하기 함과 같은 꼴로 연 창이다 — 어떤 단추가 서는지는 {table.UNMEASURED}. 단추가 서면 사람이 누른다",
         RECEIVED: "접수는 사람이 그 창에서 누른다"}
VIEW_ONLY = "이 창은 보기만 한다 — 결재 · 참조 의견이면 --box todo, 배포받은 문서의 접수면 --box received, 임시저장 고치기면 --box drafts 로 다시 띄운다"


def missed(args, box_name: str) -> str:
    """본 함에 그 문서의 줄이 없었을 때의 말 — 짚은 함에 없었나 · 임시저장이라 고치는 창으로 열었나 · 보기 창으로 열었나로 갈린다."""
    if args.box:
        return "그 함에 없었다. 창은 그 함의 꼴로 열었지만 차례가 아닌 문서면 누를 단추가 안 설 수 있다 — 사람에게 그렇게 이른다"
    if box_name == DRAFTS:
        return "없었다. 임시저장 문서라 고치는 창으로 열었다"
    return "없었다. 그보다 오래된 줄이면 --box 로 함을 짚어 다시 띄운다"


def run(app, args, start) -> dict:
    """open — 문서 하나의 창. 열쇠 → 함 고르기 → 창 주소 → SSO 넘김 주소 → 띄우기. ``start`` 는 안 쓴다(입구가 손 셋을 같은 꼴로 부른다)."""
    key = iams.doc_of(args.doc)
    box_name, row, looked = box_for(app, args, key)
    path = iams.window(table.BOXES[box_name] if box_name else None, key, row)
    url = iams.browser(path)
    where = iams.launch(url)
    out = {"state": "opened", "id": iams.key_of(key), "box": box_name or None, "window": iams.APP_ROOT + path, "url": url,
           "where": where, "press": PRESS.get(box_name, VIEW_ONLY)}
    if looked:
        out["looked"] = f"그 열쇠의 줄을 본 함: {' · '.join(looked)}" + ("" if row is not None else f" — {missed(args, box_name)}")
    return out
