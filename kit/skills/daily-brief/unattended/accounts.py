"""사용자 앞으로 온 메일과 첨부가 보고에서 말없이 빠졌나 세어 「이 보고가 본 데」에 올리지 않은 메일 · 연 첨부의 수 · 못 연 첨부와 까닭 · 훑고 넘긴 메일의 이름을 적고, 못 연 첨부에 기댄 카드에는 메일 글만 보고 적었다고 덧붙인다. 메일 · 결재 · 일정을 어디까지 봤나도 그 절에 적는다. 챙겨 둔 것(`gathered.Ahead` · `desk_words.sights`)과 보고
글만 견준다 — 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import re

import card_rows as R
from brief_inline import UNID_HEX, mails_in, readable
from brief_sections import END_SECTIONS, PASSED, section_span
from gathered import MAILS_MOST, Ahead, Mail, Paper
from mail_lines import bare
from senders import SHUT

SEEN = END_SECTIONS[0]
LEFT_HEAD, SHUT_HEAD, READ_HEAD, WAIT_HEAD, RULES_HEAD = "올리지 않은 메일", "열지 않은 첨부", "연 첨부", "아직 여는 중인 첨부", "바뀐 규정은"
BY_HEAD = "지은 모델"
MAILS_HEAD, NOT_YET = "메일", "챙기다가 멈췄습니다"
MAILS_LOST = " — 읽지 못한 메일이 있습니다"
LEAVES_LOST = "휴가 결재를 다 읽지 못했습니다"
# 카드에 서는 말 — 못 연 첨부 안에서 날이나 숫자가 바뀌어 있어도 이 보고는 모른다
WAIT_POINT = "첨부 「{name}」 — 아직 여는 중이라 메일 글만 보고 적었습니다. 기한이나 숫자가 그 안에서 바뀌었을 수 있습니다"
SHUT_POINT = "첨부 「{name}」 — 못 열어 메일 글만 보고 적었습니다. 기한이나 숫자가 그 안에서 바뀌었을 수 있으니 먼저 열어 봐 주세요"
TOLD_POINT = re.compile(r"^\s*- 첨부 「.+」 — (?:아직 여는 중이라|못 열어) 메일 글만 보고 적었습니다")
TITLE_MOST, PASSED_MOST, SHORT_MOST = 40, 40, 80                 # 제목의 글자 · 이름을 대는 훑고 넘긴 메일의 수 · 못 연 까닭의 글자


def count(rows: list[str], ahead: Ahead, odd: dict[str, dict], made_by: str = "", rules: str = "", settled: frozenset[str] = frozenset()) -> list[str]:
    """빠진 메일과 못 연 첨부, 무엇이 지었나(`made_by` — 알릴 것이 있을 때), 규정을 못 봤다는 말(`rules` — `RULES_HEAD` 로 시작한다)을 그 절에 적는다. 전에 저절로 일정에 넣어 끝난 메일(`settled`)은 빠진 것이 아니다. 모르는 주소의 메일(`odd` — `senders.strange`)은 링크 없이 주소로 댄다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    text = "\n".join(rows)
    left, kin = ([m for m in some if m.unid not in settled] for some in missing(text, ahead))
    files = [(m, d) for m in ahead.mails if m.mine and not m.late for d in m.docs]
    waits = [(m, d) for m in ahead.mails if m.mine for d in m.docs if d.waits]
    shut = [(m, d) for m, d in files if not d.text and not d.waits]
    said_on_cards(rows, [(m, d, WAIT_POINT) for m, d in waits] + [(m, d, SHUT_POINT) for m, d in shut if d.why not in SHUT.values()])
    lines = [f"- {LEFT_HEAD} — " + " · ".join(named(m, odd) for m in left)] if left else []
    lines += [f"- {READ_HEAD} {sum(bool(d.text) for _, d in files)}개 / 받은 것 {len(files)}개"] if files else []
    lines += [f"- {SHUT_HEAD} — " + " · ".join(f"「{d.name}」({named(m, odd)} — {short(d.why)})" for m, d in shut)] if shut else []
    lines += [f"- {WAIT_HEAD} — " + " · ".join(f"「{d.name}」({named(m, odd)})" for m, d in waits) + ". 여는 대로 읽어 다음 보고에 답니다"] if waits else []
    lines += [f"- 메일이 많아 앞의 {ahead.skipped}통은 읽지 못했습니다(새것부터 {MAILS_MOST}통)"] if ahead.skipped else []
    lines += [f"- {rules}"] if rules else []
    lines += [f"- {BY_HEAD} — {made_by}"] if made_by else []
    put_in(rows, lines)
    passed(rows, ahead)
    said = [f"경고: 사용자 앞으로 온 메일 {len(left)}통이 보고에 없다 — " + " · ".join(f"{m.who} 「{title(m)}」 {m.unid}" for m in left)
            + ". 챙기실 것이 있으면 카드로 올리고, 아니면 왜 안 올렸는지 한 줄로 적은 글로 이 명령을 한 번 더 부른다"] if left else []
    if kin:
        said.append("알림: 같은 제목의 다른 메일만 보고에 섰다 — " + " · ".join(f"{m.at} {m.who} 「{title(m)}」 {m.unid}" for m in kin) + ". 여기서 바뀐 것(기한 · 숫자 · 답)이 그 카드에 들었나 본다")
    return said


def looked(rows: list[str], ahead: Ahead, sights: list[tuple[str, str, bool]]) -> None:
    """메일 · 결재 · 일정을 어디까지 봤나를 「이 보고가 본 데」의 첫 갈래들로 적는다 — 0 이어도 선다: 줄이 빠지면 「없다」와 「못 봤다」가 겉으로 같다. 모델이 적은 같은 갈래의 줄은 새것으로 바꾸되, 챙길 때 못 본 것을 모델이
    뒤에 읽고 적었으면 그 줄을 둔다. 챙긴 적이 없는 글(대화에서 바로 쓴 것)은 그대로 둔다. `rows` 를 고친다."""
    start, end = section_span(rows, SEEN)
    if start is None or not ahead.started:
        return
    count = f"{ahead.since} 뒤에 온 메일 {len([m for m in ahead.mails if not m.late])}통을 읽었습니다"
    lost = bool(ahead.why or ahead.skipped)
    mail = [(MAILS_HEAD, (count + MAILS_LOST * lost) if ahead.read else f"못 봄 — {ahead.why or NOT_YET}", ahead.read and not lost)]
    told = rows[start + 1:end]
    lines = []
    for head, words, whole in [*mail, *sights]:
        mine = [r for r in told if re.match(rf"- \**{re.escape(head)}\**\s*(?::|—)", r)]
        lines += mine if mine and not whole else [f"- {head}: {words}"]
        told = [r for r in told if r not in mine]
    first = next((i for i, r in enumerate(told) if r.startswith("- ")), len(told))
    while first and not told[first - 1].strip():
        first -= 1
    rows[start + 1:end] = [*told[:first], *lines, *told[first:]]


def passed(rows: list[str], ahead: Ahead) -> None:
    """「훑고 넘긴 메일」을 챙겨 둔 메일로 센다 — 어느 일에도 소식에도 안 선 것 전부다(「이 보고가 본 데」에만 댄 것도 넘긴 것이다). 모델이 적은 종류의 말은 남기고 이름은 링크 없이 댄다. 새로 온 것이 다 섰으면 그 묶음은 없다. `rows` 를 고친다."""
    start, end = section_span(rows, SEEN)
    stood = {u.upper() for u in re.findall(UNID_HEX, "\n".join(rows if start is None else rows[:start] + rows[end:]))}
    left = [m for m in ahead.mails if m.unid not in stood]
    items = R.group_items(rows, PASSED)
    if not ahead.listed:
        return
    kinds = readable(rows[items[0][0]].partition(" — ")[2]).strip() if items else ""
    if items:
        R.drop_group(rows, PASSED)
    if not left:
        return
    more = [f"  - 그 밖에 {len(left) - PASSED_MOST}통"] if len(left) > PASSED_MOST else []
    R.add_items(rows, PASSED, [[f"- **{PASSED} {len(left)}통**" + (f" — {kinds}" if kinds else ""), *(f"  - {m.who} 「{title(m)}」" for m in left[:PASSED_MOST]), *more]])


def missing(text: str, ahead: Ahead) -> tuple[list[Mail], list[Mail]]:
    """보고에 링크로 안 선 메일(지난 보고가 못 본 첨부가 이제 열린 메일도 센다) — (그 이야기가 아예 안 선 것, 같은 제목의 다른 메일만 선 것). 뒤엣것에 새 사실이 들었나는 모델이 읽는다. 시스템이 보낸 메일은 안 센다 — 결재 알림처럼 제 줄로 서거나, `passed` 가 이름을 댄다."""
    stood = {u.upper() for u in re.findall(UNID_HEX, text)}
    told = {bare(m.title) for m in ahead.mails if m.unid in stood}
    out = [m for m in ahead.mails if m.mine and not m.machine and (not m.late or any(d.text for d in m.docs)) and m.unid not in stood]
    return [m for m in out if bare(m.title) not in told], [m for m in out if bare(m.title) in told]


def said_on_cards(rows: list[str], unseen: list[tuple[Mail, Paper, str]]) -> None:
    """안 열린 첨부(그 메일 · 첨부 · 할 말)가 붙은 메일에 기댄 카드마다 그렇다고 적는다 — 앞서 지을 때 적은 말은 걷고 다시 적는다. `rows` 를 고친다."""
    rows[:] = [r for r in rows if not TOLD_POINT.match(r)]
    for card in reversed(R.cards(rows)):
        linked = set(mails_in("\n".join(rows[card.at:card.end])))
        R.add_points(rows, card, [point.format(name=d.name) for m, d, point in unseen if m.unid in linked])


def named(m: Mail, odd: dict[str, dict]) -> str:
    """그 절에 설 메일 한 통 — 보낸 분과 제목의 링크. 모르는 주소에서 온 것은 주소와 제목만."""
    return f"{m.who} <{odd[m.unid]['address']}> 「{title(m)}」 (`{m.unid}`)" if m.unid in odd else f"{m.who} [{title(m)}](mail:{m.unid})"


def title(m: Mail) -> str:
    """링크에 설 제목 — 링크를 깨는 글자를 걷고 줄인다."""
    name = re.sub(r"[\[\]()`*{}|]", " ", m.title)
    name = " ".join(name.split())
    return name if len(name) <= TITLE_MOST else name[:TITLE_MOST] + "…"


def short(why: str) -> str:
    """못 연 까닭의 첫 마디 — 모델에게 가는 다음 걸음은 떼고, 길면 뒤의 풀이도 뗀다."""
    said = re.split(r" — 다음:|\. 다음:", why)[0].strip()
    said = said if len(said) <= SHORT_MOST else said.split(" — ")[0]
    return (said if len(said) <= SHORT_MOST else said[:SHORT_MOST].rsplit(" ", 1)[0] + "…") or "까닭을 모릅니다"


def put_in(rows: list[str], lines: list[str]) -> None:
    """그 절의 끝에 줄들을 — 앞서 넣은 같은 머리의 줄은 새것으로 바꾼다. 절이 없으면 안 적는다 — 그 절은 보고를 짓는 쪽의 몫이라 없다는 경고가 따로 선다."""
    start, end = section_span(rows, SEEN)
    if start is None:
        return
    old = [i for i in range(start + 1, end) if rows[i].startswith(tuple(f"- {h}" for h in (LEFT_HEAD, SHUT_HEAD, READ_HEAD, WAIT_HEAD, RULES_HEAD, BY_HEAD)))]
    for i in reversed(old):
        del rows[i]
    end -= len(old)
    while end > start + 1 and not rows[end - 1].strip():
        end -= 1
    rows[end:end] = lines


def tell_unread(rows: list[str], head: str, why: str, so: str) -> None:
    """다 못 읽은 것을 「이 보고가 본 데」의 끝에 한 줄로 — 앞서 적은 같은 머리의 줄은 걷고, 다 읽었으면(`why` 가 빈 글) 안 적는다. `rows` 를 고친다."""
    start, end = section_span(rows, SEEN)
    if start is None:
        return
    kept = [r for r in rows[start:end] if not r.startswith(f"- {head}")]
    at = max(i for i, r in enumerate(kept) if r.strip()) + 1
    rows[start:end] = [*kept[:at], *([f"- {head} — {why.rstrip('.')}. {so}"] if why else []), *kept[at:]]
