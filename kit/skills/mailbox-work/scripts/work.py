"""업무 파일(work.md)을 쓰고 고치는 명령을 받는다 — 받은 글로 통째로 바꿔 쓰되 앞 판의 절이나 일이 빠졌으면 안 쓰고 되묻고, 답하신 말씀(`answers`)과 고치신 호칭 · 윗분 · 업무 이름(`fixed`)을 얹으며, 메일함을 어느 때까지 읽은
파악인가 · 이번에 채울 빈 줄 · 명령마다 돌려주는 말이 여기서 정해진다. 메일함에는 닿지 않는다.

    python -X utf8 -I work.py where                 사용자 폴더 · 업무 파일의 자리 · 있나 · 마지막으로 쓴 때
    python -X utf8 -I work.py where --json          코드가 읽을 한 줄 — {"folder": 사용자 폴더, "work_file": 업무 파일의 자리, "seen": 메일함을
                                                    어느 때까지 읽었나(「YYYY-MM-DD HH:MM」 — 파일이 없거나 못 읽어 내면 빈 글)}
    python -X utf8 -I work.py write [--in <파일>] [--gone <번호> …]   받은 글 전부로 업무 파일을 바꿔 쓴다(없으면 표준 입력)
    python -X utf8 -I work.py answer "<어느 줄>" "<답>"   「열린 것」(거기 없으면 「일」 · 「끝난 일」 차례)의 그 줄 밑에 사용자의 말씀을 적는다 — 어느 줄은 메일
                                                    번호나 그 줄에만 있는 말, 답이 빈 글이면 적은 것을 거둔다
    python -X utf8 -I work.py fix "<칸>" "<값>"     「사용자」의 한 줄을 사용자가 정하신 값으로 — 값이 빈 글이면 고치신 것을 거둔다. 없는 칸이면 있는 것을 댄다
    python -X utf8 -I work.py fix --area "<이름>" "<새 이름>"   업무 갈래의 이름을 바꾼다 — 있는 이름이면 합치고, 빈 글이면 빼고, 뺀 갈래에 제 이름을 주면 되살린다

받는 것 — `write` 의 글은 업무 파일 전부다(UTF-8 · BOM 있는 UTF-16 · cp949). 절(`## ` 머리)의 이름과 차례는 `lane.md` 「업무 파일」이 든다.
`write` 는 곁의 임시 파일에 다 쓴 뒤 바꿔 끼우고(줄끝 LF), 사용자 폴더가 없으면 만든다.

지키는 것 — 까닭은 `references/DESIGN.md`
    * 앞 판에 있던 절 머리가 받은 글에 없으면 쓰지 않는다
    * 빈 글 · 절 머리가 하나도 없는 글은 쓰지 않는다
    * 앞 판 「일」의 일마다 그 일의 번호가 받은 글 어디에도 없으면 그 일을 대며 되묻는다 — `--gone` 으로 댄 번호만 빠진다
    * 사용자가 직접 고치신 값(`fixed.py` 가 드는 `work-fixed.json`)은 받은 글이 달라도 그 값으로 쓴다
    * 업무 파일과 고치신 값의 파일, 그 임시 파일만 쓴다

종료 값 — 0 됐다 · 1 안 썼다(빈 글 · 절이나 일이 빠졌다 · 그 줄이나 칸을 못 가렸다 · 못 읽었다 · 못 썼다 — 나온 말이 다음 걸음을 댄다) · 2 인자가 틀렸다.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from collections.abc import Sequence
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 바탕 — `-I` 로 돌아도 싣는다
import answers as A  # noqa: E402
import fixed as F  # noqa: E402
import work_facts as W  # noqa: E402
from secretary_base import WORK_FILE, decode, home, read_given, utf8_out  # noqa: E402
from store_base import write_text  # noqa: E402

HEAD = "## "                       # 절 머리 — 앞 판과 견주는 단위
NOTE_OPEN = " ("                   # 절 머리 뒤의 덧말 — 「## 사용자 (짐작 — 확인받지 않음)」. 견주는 것은 그 앞의 절 이름이다
EXIT_OK, EXIT_REFUSED, EXIT_ARGS = 0, 1, 2

WHERE_HAS = ("[업무 파일 — {path} · 마지막으로 쓴 때 {at} · 사용자 폴더 {folder}. 다음: 그 파일의 「본 날 · 본 범위」에서 이어 "
             "파악한다 — 그 뒤 메일이 처음 파악의 폭(석 달쯤)만큼 쌓였거나 사용자가 처음부터 다시 봐 달라시면 처음 파악으로 다시 짓는다.{gaps}]")
GAPS = " 이번에 채울 것 — {what}."
NO_AREAS = "「업무」가 아직 갈래의 줄이 아니다. lane.md 「업무 파일」의 꼴로 가르고 산 일과 날짜의 줄마다 단다"
NO_LABEL = "「사용자」에 {names} 줄이 없다. 찾아 적는다"
WHERE_NONE = "[업무 파일 — 아직 없다({path}) · 사용자 폴더 {folder}. 다음: 처음 파악으로 짓고 write 로 쓴다]"
WHERE_UNREAD = "[업무 파일 — 있는데 못 읽었다({why}): {path} · 사용자 폴더 {folder}. 다음: 그 파일을 쥔 프로그램이 놓은 뒤 다시 부른다 — 처음 파악으로 새로 짓지 않는다]"
WROTE = "[업무 파일 — 적었다: {path} · 절 {n}개{fresh}{kept}]"
EMPTY = "[업무 파일 — 쓰지 않았다: 받은 글이 비었거나 절 머리(「## 」)가 하나도 없다. 앞 판은 그대로다. 다음: 업무 파일 전부를 다시 준다]"
DROPPED = ("[업무 파일 — 쓰지 않았다: 앞 판의 절이 받은 글에 없다 — {names}. 앞 판은 그대로다. 다음: 그 절을 넣어 다시 준다 — 비울 절은 머리를 "
           "두고 「없음」으로 적는다]")
LOST_TASKS = ("[업무 파일 — 쓰지 않았다: 앞 판 「일」의 메일 번호가 받은 글 어디에도 없다. 앞 판은 그대로다. 다음: 빠뜨린 일이면 그 일을 넣고, 끝났거나 "
              "합친 일이면 「끝난 일」이나 합친 덩이에 번호를 두어 다시 준다. 정말 뺄 일이면 write --gone <번호> … 로 대고, 무엇을 왜 뺐는지 "
              "「알릴 것」에 적는다]")
LOST_ROW = "- {title} — 없는 번호 {unid}"
ANSWERED = "[업무 파일 — 적었다: 「{section}」의 「{title}」 → {words}.{earlier} 다음 업무 파악이 그 말씀대로 형편을 고친다]"
EARLIER = " 앞서 하신 말씀 {n}개는 그 위에 그대로 있다."
UNANSWERED = "[업무 파일 — 거뒀다: 「{section}」의 「{title}」에 적은 말씀을 걷었다]"
UNANSWERED_NONE = "[업무 파일 — 걷을 것이 없다: 「{section}」의 「{title}」에 적은 말씀이 없다]"
ANSWER_NONE = "[업무 파일 — 안 적었다: 업무 파일이 아직 없다. 다음: 그 말씀을 이 대화에서 쓰고, 처음 파악을 하실 때 함께 넘긴다]"
ANSWER_LOST = "[업무 파일 — 안 적었다: 「{which}」 줄이 {how}. 다음: 아래에서 그 줄의 메일 번호나 그 줄에만 있는 말로 다시 부른다]"
FAILED = "[업무 파일 — 못 썼다: {why}. 앞 판은 그대로다]"
FIXED = "[업무 파일 — 고쳤다: {what}. 업무 파악을 다시 해도 이 값이 이긴다]"
FIX_NONE = "[업무 파일 — 안 고쳤다: 업무 파일이 아직 없다. 다음: 처음 파악을 하고 다시 한다]"
FIX_NO_AREA = "[업무 파일 — 안 고쳤다: 그 이름의 업무가 없다. 있는 것 — {names}]"
FIX_NO_LABEL = "[업무 파일 — 안 고쳤다: 「사용자」에 「{name}」 줄이 없다. 고칠 수 있는 것 — {names}]"
KEPT_NOTE = " · 직접 고치신 값 {n}개를 지켰다"
NO_INPUT = "[업무 파일 — 쓰지 않았다: 글을 못 읽었다({why})]"
FRESH_NOTE = " · 처음 지었다"
NAME_MARK = "「{name}」"
NAME_SEP = " · "
ERROR_WORD = "{kind}: {exc}"
WRITTEN_AT = "%Y-%m-%d %H:%M"
UNID = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32}(?![0-9A-Fa-f])")
LATEST_MAIL = "가장 늦은 메일"       # 「본 날 · 본 범위」에서 어느 때까지 읽었나를 드는 줄의 이름 — lane.md 「업무 파일」
MOMENT = re.compile(r"(?<![\d/-])(?:(?P<y>\d{4})[-./])?(?P<m>\d{1,2})(?:[-/.]|월\s*)(?P<d>\d{1,2})일?(?![\d/-])(?:\s*\([월화수목금토일]\))?(?:[ T]+(?P<hm>\d{1,2}:\d{2}))?")


# ── 받는 글 ───────────────────────────────────────────────

def lf_lines(text: str) -> str:
    """받은 글의 줄끝을 LF 로 — 업무 파일은 LF 로 쓴다."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


# ── 절 ───────────────────────────────────────────────────────────────────────

def heads(text: str) -> list[str]:
    """절 머리 — 「## 」로 시작하는 줄의 이름(앞뒤 빈칸을 걷는다)."""
    return [line[len(HEAD):].strip() for line in text.splitlines() if line.startswith(HEAD)]


def name_of(head: str) -> str:
    """절 머리의 이름 — 뒤에 붙은 덧말(「 (」부터)을 걷는다. 덧말은 판마다 바뀌어도 같은 절이다."""
    return head.split(NOTE_OPEN, 1)[0].strip()


def sections(text: str) -> dict[str, str]:
    """절 머리 → 그 절의 글(머리 줄부터 다음 머리 앞까지)."""
    got: dict[str, list[str]] = {}
    name = None
    for line in text.splitlines():
        if line.startswith(HEAD):
            name = line[len(HEAD):].strip()
            got[name] = [line]
        elif name is not None:
            got[name].append(line)
    return {k: "\n".join(v).rstrip() for k, v in got.items()}


def is_empty(text: str, new: list[str]) -> bool:
    """쓰지 않을 빈 글인가 — 글이 비었거나 절 머리가 하나도 없다."""
    return not text.strip() or not new


def lost_sections(old_text: str, new: list[str]) -> list[str]:
    """앞 판의 절 머리 가운데 받은 글에 없는 것 — 덧말을 걷은 이름으로 견준다."""
    have = {name_of(h) for h in new}
    missing = [h for h in heads(old_text) if name_of(h) not in have]
    return missing


def body_of(text: str, name: str) -> str:
    """절 하나의 글(머리 줄부터) — 없으면 빈 글."""
    return next((body for head, body in sections(text).items() if name_of(head) == name), "")


def lost_tasks(old_text: str, text: str, gone: Sequence[str]) -> list[tuple[str, str]]:
    """앞 판 「일」의 덩이 가운데 그 일의 번호(덩이의 첫 메일 번호 — lane.md 「업무 파일」)가 받은 글 어디에도 없는 것 — (번호, 그 덩이의 첫 줄).
    빼겠다고 댄 번호(`gone`)는 뺀다. 뒤에 든 근거 번호는 파악마다 갈려 안 견준다."""
    have = {u.upper() for u in UNID.findall(text)} | {u.upper() for u in gone}
    rows = body_of(old_text, W.TASKS).splitlines()
    keyed = [(UNID.search("\n".join(rows[start:end])), A.title(rows[start])) for start, end in A.entries(rows)]
    return [(key[0], title) for key, title in keyed if key and key[0].upper() not in have]


def seen_until(text: str, now: datetime) -> str:
    """메일함을 어느 때까지 읽은 파악인가 — 「본 날 · 본 범위」의 「가장 늦은 메일」 뒤 그 줄에 처음 적힌 때. 그 절의 다른 때는 파악한 날이라 메일의 때로
    읽지 않는다. 못 읽어 내면 빈 글 — 짐작한 때로 이으면 그 앞의 메일이 빠진 줄 아무도 모른다."""
    body = body_of(text, W.SEEN)
    row = body.partition(LATEST_MAIL)[2].split("\n", 1)[0]
    at = next((at for m in MOMENT.finditer(row) if (at := moment(m, now)) and at <= now), None)
    return at.strftime(WRITTEN_AT) if at else ""


def moment(m: re.Match, now: datetime) -> datetime | None:
    """적힌 때 — 해를 안 적은 날은 지금 앞의 가장 가까운 해로, 시각을 안 적은 날은 그날 0시로 읽는다(겹쳐 읽을 뿐 빠지지는 않는다). 달력에 없는 때면 None."""
    hour, minute = map(int, (m["hm"] or "0:00").split(":"))
    try:
        at = datetime(int(m["y"] or now.year), int(m["m"]), int(m["d"]), hour, minute)
        return at if m["y"] or at <= now else at.replace(year=now.year - 1)
    except ValueError:
        return None


# ── 파일 ─────────────────────────────────────────────────────────────────────

def old_version(path: pathlib.Path) -> str | None:
    """업무 파일의 앞 판 — 없으면 None."""
    return decode(path.read_bytes()) if path.is_file() else None


def written_at(path: pathlib.Path) -> datetime | None:
    """업무 파일을 마지막으로 쓴 때 — 없으면 None."""
    return datetime.fromtimestamp(path.stat().st_mtime) if path.is_file() else None


def replace_with(path: pathlib.Path, text: str) -> None:
    """업무 파일을 받은 글로 바꿔 끼운다 — 사용자 폴더가 없으면 만들고, 끝 줄바꿈을 채워 LF 로 쓴다. 못 쓰면 OSError(앞 판은 그대로다)."""
    write_text(path, text if text.endswith("\n") else text + "\n", newline="\n")


# ── 말 ───────────────────────────────────────────────────────────────────────

def names_word(names: list[str]) -> str:
    """절 이름들을 사람 말로 — 「이름」 · 「이름」."""
    return NAME_SEP.join(NAME_MARK.format(name=h) for h in names)


def error_word(exc: BaseException) -> str:
    """못 읽은 · 못 쓴 까닭을 사람 말로 — 오류의 종류와 그 글."""
    return ERROR_WORD.format(kind=type(exc).__name__, exc=exc)


def no_input_line(exc: BaseException) -> str:
    """받은 글을 못 읽어 안 썼다는 끝 줄."""
    return NO_INPUT.format(why=error_word(exc))


def dropped_line(lost: list[str]) -> str:
    """앞 판의 절이 빠져 안 썼다는 끝 줄 — 빠진 절의 이름과 다음 걸음."""
    return DROPPED.format(names=names_word(lost))


def failed_line(exc: BaseException) -> str:
    """쓰다 못 썼다는 끝 줄 — 앞 판은 그대로다."""
    return FAILED.format(why=error_word(exc))


def lost_lines(lost: list[tuple[str, str]]) -> list[str]:
    """앞 판의 일이 빠져 안 썼다는 말 — 다음 걸음과 빠진 일마다 한 줄."""
    return [LOST_TASKS, *(LOST_ROW.format(unid=unid, title=title) for unid, title in lost)]


def where_json(folder: pathlib.Path, path: pathlib.Path) -> str:
    """코드가 읽을 자리 한 줄 — 꼴은 머리말이 든다."""
    try:
        text = old_version(path)
    except OSError:                       # 자리는 안다 — 파일을 못 읽었다는 말은 여는 쪽이 한다
        text = None
    seen = seen_until(text, datetime.now()) if text is not None else ""
    return json.dumps({"folder": str(folder), "work_file": str(path), "seen": seen}, ensure_ascii=False)


def gaps_word(text: str) -> str:
    """앞 판에 비어 있어 이번 파악이 채울 것 — 업무의 갈래, 호칭 · 윗분 줄. 다 있으면 빈 글."""
    got = {name_of(h): body.splitlines()[1:] for h, body in sections(text).items()}
    labels = " ".join(r.split(":")[0] for r in got.get(W.USER, []))
    lost = [x for x in (W.CALL, W.BOSS) if x not in labels]
    what = ([] if any(re.match(W.AREA_ROW, r) for r in got.get(W.AREAS, [])) else [NO_AREAS]) + ([NO_LABEL.format(names=names_word(lost))] if lost else [])
    return GAPS.format(what=" · ".join(what)) if what else ""


def where_line(folder: pathlib.Path, path: pathlib.Path, at: datetime | None) -> str:
    """업무 파일의 자리 한 줄 — 있으면 쓴 때와 이어 파악과 이번에 채울 것, 없으면 처음 파악."""
    if at is None:
        return WHERE_NONE.format(path=path, folder=folder)
    return WHERE_HAS.format(path=path, at=at.strftime(WRITTEN_AT), folder=folder, gaps=gaps_word(old_version(path) or ""))


def wrote_line(path: pathlib.Path, n: int, fresh: bool, kept: int) -> str:
    """쓴 뒤의 끝 줄 — 자리 · 절 수 · 처음 지었나 · 받은 글과 달라 다시 얹은 고치신 값의 수."""
    return WROTE.format(path=path, n=n, fresh=FRESH_NOTE if fresh else "", kept=KEPT_NOTE.format(n=kept) if kept else "")


# ── 명령 손 ──────────────────────────────────────────────────────────────────

def cmd_where(args, folder: pathlib.Path) -> int:
    """자리 대기 — 업무 파일의 자리를 한 줄(또는 코드가 읽을 JSON)로 낸다. 있는데 못 읽으면 그렇다고 대고 1(JSON 은 때만 비운다)."""
    path = folder / WORK_FILE
    try:
        print(where_json(folder, path) if args.json else where_line(folder, path, written_at(path)))
    except OSError as exc:
        print(WHERE_UNREAD.format(why=error_word(exc), path=path, folder=folder))
        return EXIT_REFUSED
    return EXIT_OK


def cmd_write(args, folder: pathlib.Path) -> int:
    """바꿔 쓰기 — 받은 글을 앞 판과 견주어, 절도 일도 빠지지 않았으면 업무 파일을 바꿔 끼운다. 안 쓰면 1."""
    try:
        text = lf_lines(read_given(args.infile))
    except OSError as exc:
        print(no_input_line(exc))
        return EXIT_REFUSED
    new = heads(text)
    if is_empty(text, new):
        print(EMPTY)
        return EXIT_REFUSED
    path = folder / WORK_FILE
    try:
        old_text = old_version(path)
    except OSError as exc:                # 앞 판과 못 견주면 쓰지 않는다
        print(failed_line(exc))
        return EXIT_REFUSED
    lost = lost_sections(old_text, new) if old_text is not None else []
    if lost:
        print(dropped_line(lost))
        return EXIT_REFUSED
    tasks = lost_tasks(old_text, text, args.gone) if old_text is not None else []
    if tasks:
        print("\n".join(lost_lines(tasks)))
        return EXIT_REFUSED
    try:
        own = F.read(folder)
        replace_with(path, F.laid(text, own))
    except (OSError, F.Unreadable) as exc:
        print(failed_line(exc))
        return EXIT_REFUSED
    print(wrote_line(path, len(new), old_text is None, len(own["user"]) + len(own["areas"])))
    return EXIT_OK


def cmd_fix(args, folder: pathlib.Path) -> int:
    """고치기 — 사용자가 정하신 값을 적고 업무 파일에 얹는다. 업무 파일이나 그 갈래 · 그 줄이 없으면 아무것도 안 바꾸고 1."""
    path, value = folder / WORK_FILE, " ".join(args.value.split())
    try:
        text = old_version(path)
        if text is None:
            print(FIX_NONE)
            return EXIT_REFUSED
        own = F.read(folder)
        if args.area:
            F.set_area(own, text, args.name, value)
        else:
            F.set_user(own, text, args.name, value)
        F.write(folder, own)                        # 고치신 값이 먼저다 — 업무 파일을 못 바꿔도 다음 쓰기가 얹는다
        replace_with(path, F.laid(lf_lines(text), own))
    except F.NoSuch as exc:
        print(FIX_NO_AREA.format(names=exc) if args.area else FIX_NO_LABEL.format(name=args.name, names=exc))
        return EXIT_REFUSED
    except (OSError, F.Unreadable) as exc:
        print(failed_line(exc))
        return EXIT_REFUSED
    print(FIXED.format(what=f"{args.name} → {value or '뺌'}"))
    return EXIT_OK


def cmd_answer(args, folder: pathlib.Path) -> int:
    """말씀 적기 — 여쭌 줄이나 일의 줄 하나 밑에 사용자의 말씀을 적는다. 그 줄이 하나로 안 서면 아무것도 안 바꾸고 1."""
    path, words = folder / WORK_FILE, " ".join(args.words.split())
    try:
        text = old_version(path)
        if text is None:
            print(ANSWER_NONE)
            return EXIT_REFUSED
        old = lf_lines(text)
        new, section, title, earlier = A.answered(old, args.which, words, f"{datetime.now():%Y-%m-%d}")
        replace_with(path, new)
    except A.NotOne as exc:
        print("\n".join([ANSWER_LOST.format(which=args.which, how=f"{exc.found}개다" if exc.found else "없다"), *exc.rows]))
        return EXIT_REFUSED
    except OSError as exc:
        print(failed_line(exc))
        return EXIT_REFUSED
    taken = UNANSWERED if new.rstrip("\n") != old.rstrip("\n") else UNANSWERED_NONE
    print(ANSWERED.format(section=section, title=title, words=words, earlier=EARLIER.format(n=earlier) if earlier else "") if words else taken.format(section=section, title=title))
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """명령의 인자 꼴 — 하위 넷(where · write · answer · fix)과 그 인자."""
    ap = argparse.ArgumentParser(description="업무 파일(work.md)의 자리를 대고 받은 글로 바꿔 쓴다 — 메일함에는 닿지 않는다")
    sub = ap.add_subparsers(dest="command", required=True)
    where = sub.add_parser("where", help="사용자 폴더 · 업무 파일의 자리 · 있나 · 마지막으로 쓴 때")
    where.add_argument("--json", action="store_true",
                       help='코드가 읽을 꼴 — {"folder": <사용자 폴더>, "work_file": <업무 파일의 자리>, "seen": <메일함을 어느 때까지 읽었나>} 한 줄만 낸다')
    w = sub.add_parser("write", help="받은 글 전부로 업무 파일을 바꿔 쓴다 — 앞 판의 절이나 일이 빠졌거나 빈 글이면 안 쓴다")
    w.add_argument("--in", dest="infile", help="표준 입력 대신 읽을 파일")
    w.add_argument("--gone", nargs="+", action="extend", default=[], metavar="번호", help="앞 판 「일」에서 정말 뺄 메일 번호 — 안 대고 빠진 번호가 있으면 되묻는다")
    a = sub.add_parser("answer", help="「열린 것」 · 「일」 · 「끝난 일」의 한 줄에 사용자의 말씀을 적는다 — 형편은 다음 업무 파악이 고친다")
    a.add_argument("which", help="그 줄의 메일 번호(32자리)나 그 줄에만 있는 말")
    a.add_argument("words", help="사용자의 말씀 — 빈 글이면 적은 것을 거둔다")
    f = sub.add_parser("fix", help="사용자가 정하신 값을 적는다 — 그 뒤 업무 파악이 달리 읽어도 이 값이 이긴다")
    f.add_argument("--area", action="store_true", help="「사용자」의 줄이 아니라 「업무」 갈래의 이름이다")
    f.add_argument("name", help="「사용자」의 줄 이름(부를 호칭 · 윗분 · 올리는 자리 …) 또는 갈래의 이름")
    f.add_argument("value", help="새 값 — 윗분은 「이름 · 메일 주소 · 직책」")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    """명령 입구 — 표준 출력을 UTF-8 로 잡고 하위 명령을 사용자 폴더와 함께 그 손에 넘긴다."""
    utf8_out()
    args = parser().parse_args(argv)
    return {"where": cmd_where, "write": cmd_write, "answer": cmd_answer, "fix": cmd_fix}[args.command](args, home())


if __name__ == "__main__":
    sys.exit(main())
