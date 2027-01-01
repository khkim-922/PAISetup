"""사람이 말한 디자인 · 지면(메일 · 웹 · 장표) · 다이얼 · 문서 · 판 번호 · 그림 손질을 서버가 낸 목록에 대어 하나로 정하고, 못 정하면 가까운 후보나 맞는 꼴을 들어 멈춘다 — 문서를 지우기 전에 받는 열쇠도 여기서 짓는다.

바깥에 닿지 않는다 — 서버의 읽기 답(디자인 목록 · 문서함 줄 · 고침 틀 · 받은 판)을 받아 그 칸을 읽고, 명령의 손이 갈래를 고를 상태를
낸다. 사람에게 할 말은 짓지 않는다(손의 몫). 사람 말을 slug 로 옮기는 일(「퓨처엠 인터널」 →
``futurem-internal``)은 여기서 안 한다 — 서버 목록에 사람 이름표가 없어, 모델이 ``designs`` 를 보고 고른다. 목록에 없는 값은 가까운
후보를 든 ``Stop``(종료 2)이다.

첨부 그림의 자리 — ``파일@after=<그 판의 블록 하나에만 든 글자>``(``split_seat`` · ``seat_files``).

그림 손질 한 줄의 꼴 — ``<그림 번호>:<손질>[,<손질>…]``. 손질은 ``width=<px>`` · ``width=<N>%``(지금 폭에 견준다) · ``height=<px>`` ·
``remove`` · ``after=<그 판의 블록 하나에만 든 글자>``(``after`` 는 맨 끝에 — 그 뒤 글자가 다 찾을 글자다).
"""

from __future__ import annotations

import difflib
import hashlib
import re

from stop import EXIT_CONFIG, EXIT_FAIL, Stop

DEFAULT_MODE = "mail"              # 아뜰리에의 「문서형태」 — 메일 본문으로 실을 지면. 브라우저에서 열 판은 web(「웹페이지」)
DECK_MODE = "deck"                 # 아뜰리에의 「장표형태」 — A4 가로 장을 한 장씩 넘기는 지면. 서버가 같은 판을 PDF 로도 낸다
DECK_TALL_MODE = "deck-tall"      # 그 장을 세로로 — 아래로 이어 읽는 지면. 추천이 내용을 보고 짚거나 사람이 고른다
MODE_SEP = "-"                     # 모드 낱말의 몸통과 단을 잇는 글자 — atelier `config.MODE_SEP`
AUTO_MODE = "auto"                 # 추천이 고른 지면을 따른다 — 화면의 「알아서 끝까지」와 같은 길. 첨부로 붙일 판에 쓴다
# 추천 줄의 지면 칸 → 모드 — atelier `app/config.py` 의 `MODE_NAMES` 를 뒤집은 손사본(SOURCES.md 「빌린 것」)
ADVICE_PAGE = {"웹": "web", "메일": "mail", "장표": DECK_MODE, "세로장표": DECK_TALL_MODE}
AUTO_FALLBACK = "web"              # 추천이 지면을 안 짚었을 때 — auto 는 브라우저로 여는 판에 쓰니 웹페이지다
NEAR_MAX = 5                       # 목록에 없는 이름에 보일 가까운 후보 수
NEAR_CUTOFF = 0.4                  # 가까운 후보로 칠 닮음(difflib 비율)의 바닥
# 추천 줄 — atelier `app/static/app.js` 의 `adviceRows` 의 손사본(SOURCES.md 「빌린 것」).
# 저쪽 지시문 · 정규식이 바뀌면 여기도 고친다
ADVICE_ROW = re.compile(r"^\s*추천\s*[:：]\s*([^|｜]+?)\s*[|｜]\s*(?:(" + "|".join(map(re.escape, ADVICE_PAGE))
                        + r")\s*[|｜]\s*)?(.+?)\s*$")
ADVICE_DIAL = re.compile(r"^\s*변형\s*[:：]\s*(\S+)", re.M)   # 추천이 글을 보고 정한 원문구조 — 저쪽 `autoDial` 과 같은 줄이다
# 고친 뒤 확인의 줄 — 「확인|경고: <부탁 — 판정> | <근거>」. 저쪽 `recheckDraw` 의 손사본
RECHECK_ROW = re.compile(r"^\s*(확인|경고)\s*:\s*(.+?)\s*\|\s*(.+)$", re.M)
STAMP_NOTE = re.compile(r"\n\*\*\[?Atelier[’']s Note\]?\*\*\s*\n(.*)\Z", re.S | re.I)   # 지은 AI 의 말에서 사람에게 하는 칸 — 저쪽 `stampSplit`
CELL = re.compile(r"\s\|\s(?![^「]*」)")   # 그 칸의 가름 — 「 」 안의 막대는 옮겨 온 글자다
SEATED_FIGURE = re.compile(rb'\bdata-atelier-fig="(\d+)"')   # 지면에 앉은 그림의 표식 — atelier `assemble.fig_tag`
FIGURE_SPEC = re.compile(r"^\s*(\d+)\s*:\s*(.+?)\s*$", re.S)
SIZE_WORD = re.compile(r"^(width|height)\s*=\s*(\d+)\s*(%?)$")
AFTER_WORD = "after="
SEAT_MARK = "@" + AFTER_WORD       # --attach 의 그림 자리 — 「파일@after=<그 블록에만 든 글자>」(경로의 「:」 와 안 부딪친다)
REMOVE_WORD = "remove"
SHOWN_WIDTH = (re.compile(r'\swidth="(\d+)"'), re.compile(r"[;\s\"]width:\s*(\d+)px"))   # 판의 그림 태그가 보이는 폭 — 속성 · style
KEY_LEN = 8                        # 지우기 열쇠의 글자 수
# 지면을 어떻게 골랐나 — `page_mode` 의 둘째 값. 손이 말로 옮긴다
PAGE_ASKED, PAGE_BY_ADVICE, PAGE_FALLBACK, PAGE_NAMED = "", "advice", "fallback", "named"
# 지우기 부름의 상태 — `discard_state` 의 첫 값
DISCARD_GO, DISCARD_PREVIEW, DISCARD_STALE = "go", "preview", "stale"


def slugs_of(designs: list[dict]) -> list[str]:
    """디자인 줄들의 slug."""
    return [str(d.get("slug")) for d in designs if d.get("slug")]


def advice_pick(reply: str, designs: list[dict]) -> tuple[str, str, str]:
    """추천 답에서 (디자인, 지면, 까닭) 을 고른다 — 목록에 있는 첫 줄. 지면(`ADVICE_PAGE` 의 이름)은 없으면 빈 글자.

    목록에 있는 디자인 줄이 하나도 없으면 온 답을 든 `Stop`(서버)."""
    slugs = set(slugs_of(designs))
    row = next((m for m in map(ADVICE_ROW.match, reply.splitlines()) if m and m.group(1).strip() in slugs), None)
    if row is None:
        raise Stop(EXIT_FAIL, f"추천을 디자인 하나로 못 읽었다 — 온 답:\n{reply}",
                   "designs 로 목록을 보고 --design 으로 짚어 다시 짓거나, 원문을 다듬어 다시 돌린다")
    return row.group(1).strip(), row.group(2) or "", row.group(3)


def advice_dial(reply: str, words: dict[str, str]) -> str:
    """추천 답이 정한 원문구조의 열쇠 — 서버의 낱말 표(열쇠 → 이름표)에 대어 집는다. 안 정했거나 모르는 말이면 빈 글자(서버의 시작값으로 선다)."""
    said = ADVICE_DIAL.search(reply)
    return next((key for key, name in words.items() if said and name == said.group(1)), "")


def not_landed(reply: str, settled: list[str]) -> list[str]:
    """고친 뒤 확인의 답에서 아직 안 섰다는 줄과 새로 생긴 고장 줄 — ``settled`` 는 더 할 일이 없는 판정 낱말(`/api/status` 의 `recheck_settled`)이다.
    판정은 줄 끝에 온다."""
    done = re.compile("(?:" + "|".join(r"\s*".join(map(re.escape, w.split())) for w in settled) + r")\s*$")
    return [f"{what} — {why.strip()}" for kind, what, why in RECHECK_ROW.findall(reply) if kind == "경고" or not done.search(what)]


def decided(stamp: str, head: str) -> list[tuple[str, str]]:
    """지은 AI 가 사람에게 묻지 않고 정한 것 — (정한 것, 다르게 하려면 보낼 부탁) 들. ``head`` 는 그 줄을 여는 말(`/api/status` 의 `set_head`)이다."""
    note = STAMP_NOTE.search(stamp.replace("\r\n", "\n"))
    if not note or not head:
        return []
    lines = re.findall(rf"^\s*(?:[-*]\s+)?{re.escape(head)}\s*[—:-]?\s*(.+)$", note.group(1), re.M)
    cells = [[cell.replace("**", "").replace("`", "").strip() for cell in CELL.split(line)] for line in lines]
    return [(row[0], row[1] if len(row) > 1 else "") for row in cells]


def promise(page: str, mode: str, why: str, situation: str) -> dict:
    """렌더에 실을 추천의 말 — 추천이 짚은 지면으로 지을 때만 까닭과 읽은 상황이 함께 간다. 다른 지면으로 지으면 그 지면의 말이 아니라 빈 dict."""
    if not why or ADVICE_PAGE.get(page) != mode:
        return {}
    return {"promise": why, **({"situation": situation} if situation else {})}


def mode_cell(mode: str, words: dict, *, motion: bool, safe: bool) -> str:
    """지면에 움직임 끔 · 세이프모드를 얹은 모드 낱말 — 서버의 낱말 표(`/api/status` 의 `mode_words`)에서 집는다. 세이프모드는 움직임도 끈다.
    움직임이 본디 없는 지면은 받은 그대로고, 그 지면에 없는 세이프모드면 `Stop`(설정)."""
    cells = words.get(mode) or {}
    if safe and not cells.get("safe"):
        raise Stop(EXIT_CONFIG, f"{mode} 지면에는 세이프모드가 없다", "--safe-mode 를 빼거나, 세이프모드가 있는 문서형태(--mode mail)로 짓는다")
    if safe:
        return cells["safe"]
    return mode if motion or not cells.get("live") else cells["still"]


def near(word: str, names: list[str]) -> list[str]:
    """``word`` 에 가까운 이름들 — 글자를 품은 것이 먼저, 그다음 닮음 순으로 ``NEAR_MAX`` 개까지."""
    low = word.lower()
    held = [n for n in names if low in n.lower() or n.lower() in low]
    alike = difflib.get_close_matches(low, [n.lower() for n in names], n=NEAR_MAX, cutoff=NEAR_CUTOFF)
    by_low = {n.lower(): n for n in names}
    return list(dict.fromkeys(held + [by_low[a] for a in alike]))[:NEAR_MAX]


def design_slug(word: str, designs: list[dict]) -> str:
    """짚은 slug 가 디자인 목록에 있으면 그것(대소문자 · 앞뒤 빈칸은 가리지 않는다) — 없으면 가까운 후보를 든 `Stop`(설정)."""
    slugs = slugs_of(designs)
    by_low = {s.lower(): s for s in slugs}
    slug = by_low.get(word.strip().lower())
    if slug:
        return slug
    close = near(word.strip(), slugs)
    raise Stop(EXIT_CONFIG, f"디자인 {word} 가 이 서버의 목록에 없다 — "
                            + (f"가까운 것: {' · '.join(close)}" if close else "가까운 것도 없다"),
               "designs 로 목록을 보고 사람 말에 맞는 slug 를 골라 --design 으로 다시 준다. 못 고르겠으면 후보를 사람에게 보인다")


def page_mode(mode: str, page: str, advised: bool) -> tuple[str, str]:
    """(렌더 모드, 어떻게 골랐나) — ``auto`` 는 추천이 짚은 지면(``PAGE_BY_ADVICE``) · 추천이 지면을 안 짚었거나(``PAGE_FALLBACK``)
    디자인을 짚어 추천을 안 받았으면(``PAGE_NAMED``) ``AUTO_FALLBACK``, 그 밖은 받은 그대로(``PAGE_ASKED``)."""
    if mode != AUTO_MODE:
        return mode, PAGE_ASKED
    if page in ADVICE_PAGE:
        return ADVICE_PAGE[page], PAGE_BY_ADVICE
    return AUTO_FALLBACK, PAGE_FALLBACK if advised else PAGE_NAMED


def is_deck(mode: str) -> bool:
    """문서함 줄의 모드 낱말이 장표인가 — 낱말은 몸통에 단을 「-」 로 이어 붙인다(``mail-safe``). 몸통으로 가린다."""
    return (mode or "").split(MODE_SEP, 1)[0] == DECK_MODE


def dial_word(word: str, words: dict[str, str]) -> str:
    """다이얼 낱말(열쇠나 화면 이름표)을 서버의 낱말 표(`/api/status` 의 `dial.words` — 열쇠 → 이름표)에 대어 열쇠로 — 없으면 `Stop`(설정)."""
    for key, name in words.items():
        if word.strip() in (key, name):
            return key
    raise Stop(EXIT_CONFIG, f"다이얼 {word} 를 이 서버가 모른다 — 받는 것: "
                            + " · ".join(f"{k}({n})" for k, n in words.items()),
               "사람 말에 맞는 하나를 골라 --dial 로 다시 준다")


def doc_row(rows: list[dict], doc: str) -> dict:
    """문서함 줄에서 그 문서 — 없으면 가까운 이름을 든 `Stop`(설정)."""
    row = next((r for r in rows if r.get("id") == doc), None)
    if row is None:
        close = near(doc, [str(r.get("id")) for r in rows])
        raise Stop(EXIT_CONFIG, f"아뜰리에 문서함에 그 문서가 없다: {doc}"
                                + (f" — 가까운 것: {' · '.join(close)}" if close else ""),
                   "make · docs 가 낸 문서 이름을 그대로 준다")
    return row


def mine(rows: list[dict]) -> tuple[list[dict], int]:
    """(내가 지은 문서 줄, 남의 문서 수) — 내 것은 서버가 이 자격에 지우기를 여는(`deletable`) 문서다."""
    own = [r for r in rows if r.get("deletable")]
    return own, len(rows) - len(own)


def version_of(row: dict, version: int | None) -> int:
    """받을 판 번호 — 안 주면 최신. 판이 없는 문서 · 없는 번호 · 걷힌 판이면 `Stop`(설정)."""
    rows = row.get("versions") or []
    if not rows:
        raise Stop(EXIT_CONFIG, f"그 문서에는 선 판이 없다: {row.get('id')}", "make 가 낸 문서 이름인지 본다")
    n = len(rows) if version is None else version
    if not 1 <= n <= len(rows) or rows[n - 1].get("removed"):
        live = [str(v.get("n")) for v in rows if not v.get("removed")]
        raise Stop(EXIT_CONFIG, f"그 문서에 v{n} 판이 없다(걷혔거나 없는 번호) — 있는 판: {' · '.join(live)}",
                   f"docs \"{row.get('id')}\" 로 판 줄을 보고 번호를 다시 준다")
    return n


def fig_ops(specs: list[str], page: dict) -> list[dict]:
    """그림 손질 줄들을 그 판의 고침 틀(`/api/fix/page` 의 답)에 대어 그림 문의 ``fig_ops`` 로 — 그림 하나에 항목 하나.

    그림 문이 이 판에서 안 열면 `Stop`(서버 — 까닭은 서버 말 그대로), 꼴이 틀리거나 · 없는 그림 · 문이 못 떼는 그림 · 같은 그림
    두 번 · 폭을 모르는 견줌 · 블록 하나로 안 맞는 글자면 `Stop`(설정)."""
    if not page.get("fig_door"):
        raise Stop(EXIT_FAIL, f"이 판은 그림 문이 안 연다 — {page.get('fig_door_why') or '까닭을 안 댔다'}",
                   "그 말을 사람에게 전하고, 그림 손질을 fix --ask 의 말로 주거나 open 으로 화면에서 하게 한다")
    ops, seen = [], set()
    for spec in specs:
        fid, words = parse_figure(spec)
        if fid in seen:
            raise Stop(EXIT_CONFIG, f"그림 {fid} 을 두 번 짚었다", "한 그림의 손질은 --figure 한 줄에 쉼표로 묶는다")
        seen.add(fid)
        ops.append(figure_op(fid, words, page))
    return ops


def parse_figure(spec: str) -> tuple[int, list[str]]:
    """손질 한 줄 → (그림 번호, 손질 낱말들) — ``after=`` 는 맨 끝이라 그 뒤 글자를 쉼표째 한 낱말로 둔다. 꼴이 틀리면 `Stop`(설정)."""
    m = FIGURE_SPEC.match(spec)
    if not m:
        raise Stop(EXIT_CONFIG, f"그림 손질의 꼴이 아니다: {spec}",
                   "「<그림 번호>:width=600」 · 「2:width=150%」 · 「2:remove」 · 「2:after=<그 블록의 글자>」 꼴로 준다")
    head, has_after, after = m.group(2).partition(AFTER_WORD)
    words = [w.strip() for w in head.split(",") if w.strip()]
    if has_after:
        words.append(AFTER_WORD + after.strip())
    return int(m.group(1)), words


def figure_op(fid: int, words: list[str], page: dict) -> dict:
    """그림 하나의 손질 낱말들 → 그림 문의 항목 하나(id · width · height · after · remove)."""
    sizes = {int(s["id"]): s for s in page.get("fig_sizes") or [] if str(s.get("id", "")).isdigit()}
    if fid not in sizes:
        raise Stop(EXIT_CONFIG, f"이 문서에 그림 {fid} 이 없다 — 있는 그림: {' · '.join(map(str, sizes)) or '없음'}",
                   "fix <문서> 를 손질 없이 불러 그림 형편을 보고 번호를 다시 준다")
    if fid in set(map(int, page.get("fig_fixed") or [])):
        raise Stop(EXIT_CONFIG, f"그림 {fid} 은 이 판에서 그림 문이 못 뗀다", "그 손질은 fix --ask 의 말로 준다")
    op = {"id": fid}
    for word in words:
        if word == REMOVE_WORD:
            op["remove"] = True
        elif word.startswith(AFTER_WORD):
            op["after"] = block_after(word[len(AFTER_WORD):], page.get("blocks") or [])
        elif m := SIZE_WORD.match(word):
            side, value, share = m.group(1), int(m.group(2)), m.group(3)
            if share:
                base = shown_width(page, fid) if side == "width" else int(sizes[fid].get("height") or 0)
                if not base:
                    raise Stop(EXIT_CONFIG, f"그림 {fid} 의 지금 {side} 를 몰라 {value}% 로 못 잰다",
                               f"{side}=<px> 로 준다")
                value = round(base * value / 100)
            op[side] = value
        else:
            raise Stop(EXIT_CONFIG, f"모르는 손질이다: {word}", "width · height · remove · after 가운데로 준다")
    if op.get("remove") and "after" in op:
        raise Stop(EXIT_CONFIG, f"그림 {fid} 을 빼면서 옮길 수는 없다", "둘 가운데 하나만 준다")
    return op


def shown_width(page: dict, fid: int) -> int:
    """그 판에서 그림이 보이는 폭(px) — 정한 폭이 있으면 그것, 아니면 판의 그림 태그가 보이는 폭(속성 · style), 모르면 0."""
    size = next((s for s in page.get("fig_sizes") or [] if str(s.get("id")) == str(fid)), {})
    if size.get("width"):
        return int(size["width"])
    tag = re.search(rf'<img\b[^>]*\bdata-atelier-fig="{fid}"[^>]*>', page.get("html") or "")
    if not tag:
        return 0
    for shape in SHOWN_WIDTH:
        if m := shape.search(tag.group(0)):
            return int(m.group(1))
    return 0


def block_after(snippet: str, blocks: list[dict]) -> int:
    """그 글자가 든 블록 하나의 번호(빈칸은 하나로 접어 견준다) — 없거나 여럿이면 `Stop`(설정)."""
    fold = lambda text: " ".join(str(text).split())
    want = fold(snippet)
    hits = [b for b in blocks if want and want in fold(b.get("text", ""))]
    if len(hits) != 1:
        shown = " · ".join(f"「{fold(b.get('text', ''))[:30]}」" for b in hits[:3])
        raise Stop(EXIT_CONFIG, f"「{want}」 가 든 블록이 {len(hits)} 개다" + (f" — {shown}" if hits else ""),
                   "그 판의 블록 하나에만 든 더 긴 글자로 after= 를 다시 준다")
    return int(hits[0]["id"])


def split_seat(word: str) -> tuple[str, str]:
    """``--attach`` 한 칸 「파일[@after=글자]」 를 (파일 경로, 그림이 앉을 블록의 글자 — 없으면 빈 글자)로 가른다."""
    path, mark, snippet = word.partition(SEAT_MARK)
    if mark and not snippet.strip():
        raise Stop(EXIT_CONFIG, f"「{word}」 의 {SEAT_MARK} 뒤에 블록 글자가 없다", "파일@after=<그 블록에만 든 글자> 꼴로 다시 준다")
    return path.strip(), snippet.strip()


def seat_files(files: list[dict], snippets: list[str], page: dict) -> None:
    """글자를 짚은 첨부에 그 판의 블록 번호를 ``at`` 으로 단다(제자리). 그림이 아닌 첨부에 자리를 주면 `Stop`(설정)."""
    for f, snippet in zip(files, snippets):
        if not snippet:
            continue
        if not str(f.get("type") or "").startswith("image/"):
            raise Stop(EXIT_CONFIG, f"{f['name']} 은 그림이 아니라 자리를 못 준다({SEAT_MARK[1:]} 는 그림만)",
                       "자리 없이 첨부하면 보충 원문으로 서고, 그림만 파일@after=<글자> 로 앉힌다")
        f["at"] = block_after(snippet, page.get("blocks") or [])


def carried(found: dict, apart: bool, without: list[str]) -> tuple[dict, list[str]]:
    """(렌더에 실을 칸, 함께 갈 남긴 말) — 찾은 지난 글(``found``)의 남긴 말에서 이번에 뺄 것(``without`` — 말의 열쇠)을 던다. 다른 글이라
    했으면(``apart``) 그 표만 싣는다. 목록에 없는 열쇠면 `Stop`(설정)."""
    words = {w["id"]: w["text"] for w in found.get("words") or []}
    unknown = [key for key in without if key not in words]
    if unknown:
        raise Stop(EXIT_CONFIG, f"남긴 말에 그 열쇠가 없다: {', '.join(unknown)}",
                   "about --source-file <원문> 이 내는 남긴 말 줄의 첫 칸을 --without 에 준다")
    if not found.get("last"):
        return {}, []
    if apart:
        return {"again": {"apart": True}}, []
    go = [text for key, text in words.items() if key not in without]
    return {"kept": go, "again": {"kind": found.get("kind") or ""}}, go


def lost_figures(sent: int, raw: bytes) -> int:
    """원문과 잠긴 첨부에서 보낸 그림(``sent``) 가운데 받은 판에 안 앉은 수 — 모델이 자리 줄을 지우면 아뜰리에는 그 그림을 아무 데도 안 놓는다."""
    return max(sent - len(set(SEATED_FIGURE.findall(raw))), 0)


def figure_state(page: dict) -> tuple[list[tuple[str, bool, int, bool, int]], bool, str]:
    """고침 틀의 그림 형편 — ([(그림 번호, 지면에 섰나, 보이는 폭, 폭을 정했나, 정한 높이)], 그림 문이 여나, 안 열면 그 까닭).

    보이는 폭은 `shown_width`(모르면 0), 높이 0 은 안 정함."""
    on = set(map(str, page.get("fig_on_page") or []))
    rows = [(str(s.get("id")), str(s.get("id")) in on, shown_width(page, s.get("id")), bool(s.get("width")),
             int(s.get("height") or 0))
            for s in page.get("fig_sizes") or []]
    return rows, bool(page.get("fig_door")), str(page.get("fig_door_why") or "")


def discard_key(row: dict) -> str:
    """문서 · 판 수 · 최신 판 시각에서 짓는 지우기 열쇠 — 미리 본 뒤 판이 늘거나 바뀌면 열쇠가 스스로 낡는다."""
    versions = row.get("versions") or [{}]
    seed = f"{row.get('id')}|{len(versions)}|{versions[-1].get('created', '')}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:KEY_LEN]


def discard_state(row: dict, given: str) -> tuple[str, str]:
    """(지우기 부름의 상태, 지금 열쇠) — 맞는 열쇠면 ``DISCARD_GO``, 안 줬으면 ``DISCARD_PREVIEW``, 낡은 열쇠면 ``DISCARD_STALE``.

    이 자격에 지우기가 안 열린 문서(내가 짓지 않았다)면 `Stop`(설정)."""
    if not row.get("deletable"):
        raise Stop(EXIT_CONFIG, f"내가 지은 문서가 아니라 못 지운다: {row.get('id')}", "지은 사람에게 화면에서 지우게 한다")
    key = discard_key(row)
    if given == key:
        return DISCARD_GO, key
    return (DISCARD_STALE if given else DISCARD_PREVIEW), key
