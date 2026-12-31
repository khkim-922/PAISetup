"""문서를 읽으라는 말에 남긴 글로 답할지 · 새로 받아 뽑을지 · 놓인 평문의 표를 뜰지를 고르고 답을 찍는다.

부르는 명령 — ``read``. 지난 판의 열쇠는 지금 판으로 옮긴 뒤 고르고, 어느 길이든 등급 문을 지난다."""

from __future__ import annotations

import json
import pathlib
import re
import sys
from dataclasses import dataclass

from ecm_base import ArgsError, EXIT_OK, EcmError, PLAIN_EXT, ReadError, ReadResult
from ecm_server import Ecm
from ecm_agent import Agent
from ecm_login import OrdinaryMissing, ordinary_said
from ecm_versions import CURRENT_READ, ReadKey, current_of, superseded
from ecm_gate import check_readable, gated, read_gate, received_gated
from ecm_windows import _describe_open, window_word
from ecm_extract import extract_text, laid_tables_text, pick_args, plain_sides, read_document
from ecm_kept import Kept, NO_SUMMARY, SHOTS_KEPT_WORD, keep_plain, keep_shots, keep_text, kept_picked, kept_text, picked_suffix, plain_kept_words
from ecm_args import prechecked
import ep_session


CURRENT_STOP_WORD = "받은 열쇠 {given} 는 지난 판이라 지금 판 {now} 를 받으려다 멈췄다 — {word}"


@dataclass(frozen=True)
class ReadRoute:
    """read 한 판이 어느 길로 답하나 — 인자와 남긴 글자에서 한 번 셈한다(``read_route``). 명령 틀(에이전트가 드나 — 손가락 표의 ``agent``)과
    명령 몸(어느 손인가 — ``cmd_read``)이 이 하나를 함께 쓴다. 그 사이 에이전트가 받은 파일을 비우면 읽는 손이 파일이 없다고 진다 — 다시
    받는 길로 몰래 넘어가지 않는다."""
    picks: tuple[str, ...]          # 읽는 손의 고름 인자(``pick_args``) — 비면 온 판
    kept: Kept | None               # 남긴 온 판 글자 — ``--fresh`` 거나 없으면 None
    laid: pathlib.Path | None       # 표만 고른 읽기가 받을 남긴 평문 .docx(``laid_plain``)
    picked: Kept | None             # 같은 고름으로 남긴 고른 글자(``kept_picked``) — ``--fresh`` 거나 없으면 None
    received: pathlib.Path | None   # 고른 읽기가 다시 받지 않고 읽을 받은 파일 — 남긴 글자가 가리키는 것이 아직 있으면

    @property
    def needs_agent(self) -> bool:
        """이 길이 문서를 새로 받나 — 받으면 문서함 에이전트가 든다. 남긴 글자로 답하거나 남은 받은 파일 · 남긴 평문에서 고른 것만 읽으면 안 든다."""
        if not self.picks:
            return self.kept is None
        return self.laid is None and self.picked is None and self.received is None


def read_route(args) -> ReadRoute:
    """read 의 인자와 남긴 글자로 길을 셈한다 — 남긴 글자는 한 번 찾아 한 번 읽는다(``kept_text``). 고름(``pick_args`` 의 깃발 — 구조만 ·
    판독도)은 읽는 손의 인자로 옮긴다. 표 번호의 꼴이 틀리면 세션 앞에서 ``ArgsError``."""
    if args.tables.strip() and not TABLES_PICK.fullmatch(args.tables):
        raise ArgsError(f"--tables 는 표 번호를 쉼표로 잇는다(읽을 글 「표 목록」의 번호 · 범위는 번호를 낱낱이 적는다) — 받은 것: {args.tables!r}")
    picks = pick_args(args.sheets, args.slides, args.max_cells, args.pages, range_=args.range, outline=args.outline, ocr=args.ocr,
                      tables=args.tables)
    needs_file = args.json   # 부르는 손이 받을 것은 파일이다 — 에이전트가 비웠으면 다시 받는다
    kept = None if args.fresh else kept_text(args.object_id)
    if needs_file and kept is not None and still_received(kept.received) is None:
        kept = None
    laid = laid_plain(args, picks, kept)
    picked = None if args.fresh or laid is not None else kept_picked(args.object_id, picks)
    if needs_file and picked is not None and still_received(picked.received) is None:
        picked = None
    received = still_received(kept.received) if picks and laid is None and picked is None and kept is not None else None
    return ReadRoute(picks, kept, laid, picked, received)


def laid_plain(args, picks: tuple[str, ...], kept: Kept | None) -> pathlib.Path | None:
    """표만 고른 읽기(``--tables`` 하나)가 다시 받지 않고 답할 남긴 평문 ``.docx`` — 남긴 온 판 글자(``kept``) 곁에 앞 읽기의 ``keep_plain`` 이
    둔 것이 있으면 그 자리, 다른 고름이 섞였거나 없으면 None(읽는 손에 ``-Tables`` 로 넘긴다). 쪽까지 고르면 그 쪽의 평문이 따로라 여기서
    안 받는다."""
    if kept is None or not args.tables.strip() or picks != pick_args(tables=args.tables):
        return None
    plain = kept.path.with_name(kept.path.stem + PLAIN_EXT["Word"])
    return plain if plain.is_file() else None


def cmd_read(args, ecm: Ecm) -> int:
    """문서의 글자를 말한다 — 길(``read_route``)마다의 손으로: 표만 고른 읽기는 남긴 평문에서(``read_laid_tables``), 고름은
    같은 고름으로 남긴 장이 있으면 그것으로, 아니면 ``read_picked``, 남긴 글자가 있으면 그것으로(``read_from_kept``), 아니면 새로 받아(``read_fresh``).
    길을 고르기 전에 준 열쇠가 지난 판이면 지금 판의 열쇠로 옮기고(``current_route``) 답 머리에 그렇다고 이른다 — ``--this-version`` 이면 준 판
    그대로 읽고 읽은 뒤에 지난 판이라고 이른다. ``--json`` 이면 끝 줄에 다른 손이 읽을 받은 파일의 자리를 JSON 으로 낸다."""
    route = prechecked(args, read_route)
    if not args.this_version:
        route = current_route(ecm, args, route)
    code, path = EXIT_OK, ""
    try:
        code = read_by(ecm, args, route)
    except ReadError as exc:             # 글자가 안 나와도 파일은 왔다 — ``--json`` 으로 부른 손이 쓰는 것은 파일이다
        if not args.json or not exc.received:
            raise
        path = exc.received
    if args.json:
        kept = None if path else kept_picked(args.object_id, route.picks) if route.picks else kept_text(args.object_id)
        print(json.dumps({"name": ecm.doc_state(args.object_id).title, "object_id": args.object_id,
                          "path": path or (str(kept.received) if kept else "")}, ensure_ascii=False))
    return code


def read_by(ecm: Ecm, args, route: ReadRoute) -> int:
    """가린 길(``route``)의 손 하나를 부른다."""
    if route.laid is not None:
        return read_laid_tables(ecm, args, route.kept, route.laid)
    if route.picked is not None:
        return read_from_kept(ecm, args, route.picked, picked=True)
    if route.picks:
        return read_picked(ecm, args, route.picks, route.received)
    if route.kept is not None:
        return read_from_kept(ecm, args, route.kept)
    return read_fresh(ecm, args)


def current_route(ecm: Ecm, args, route: ReadRoute) -> ReadRoute:
    """받은 열쇠의 길(``route``)을 지금 판의 길로 옮긴다 — 지난 판 열쇠면 ``args.object_id`` 를 지금 판의 열쇠로 바꾸고 그 열쇠의 남긴 장으로
    길을 다시 셈한다(남긴 장은 열쇠로 찾으니 지금 판의 장을 잡는다). ``args.read_head`` 에 답 머리의 판 줄을, ``args.gated`` 에 문을 지난 열쇠를
    둔다. 판이 같으면 받은 길 그대로다. 옮겼으면 판 줄을 곧바로 내고(``read_head`` 는 비운다) — 지금 판을 받다 멈추면 그 멈춘 말이 사람이 준 적
    없는 열쇠를 대니, 옮겼다는 줄이 그 앞에 서야 한다."""
    picked = read_key(ecm, args.object_id, ai_ok=args.ai_ok)
    args.read_head, args.gated = picked.head, picked.gated
    if picked.key == args.object_id:
        return route
    print(picked.head)
    args.read_head, args.object_id = "", picked.key
    moved = read_route(args)
    if moved.needs_agent and not route.needs_agent:   # 명령 틀은 받은 열쇠의 길로만 평소 로그인을 물었다
        missing, word = ordinary_said()
        if missing:
            raise OrdinaryMissing(CURRENT_STOP_WORD.format(given=picked.gated, now=picked.key, word=word))
        if word:
            print(word, file=sys.stderr)
    return moved


def read_key(ecm: Ecm, object_id: str, *, ai_ok: bool) -> ReadKey:
    """받은 열쇠로 읽을 판을 가린다 — 등급 문(``check_readable``)을 먼저 지난 뒤 「보기(최신버전)」 걸음(``current_key``)으로 지금 판을 묻는다.

    차례의 까닭: 그 걸음은 받기 첫 걸음(``OpenContents-service&view``)과 같은 서비스 · 같은 꼴이라(서버가 열람으로 세는지 안 쟀다 — SOURCES
    「회사에서 잴 것」) 묻는 문서는 그 걸음 하나 없이 멈춰야 한다. 옛 열쇠의 속성 화면은 지금 판의 화면이라(SOURCES 「옛 열쇠 → 지금 판」) 받은
    열쇠의 문이 지금 판의 등급을 본다 — 판이 다르면 읽는 손이 지금 판의 열쇠로 문을 한 번 더 지난다.

    못 가리면: 세션이 없거나 끊겼으면(``SessionMissing`` · ``SessionExpired``) 그대로 올린다 — 종료 3 이 세션을 다시 세워 같은 명령을 돌리고, 끊긴
    세션으로 받은 열쇠를 읽어도 어차피 못 읽는다. 그 밖(답에 열쇠가 없다 · 서버가 거절했다 · 늦었다)은 받은 열쇠를 그대로 읽고 머리에 그 까닭을
    댄다 — 판을 못 가린 것이 읽기를 막을 까닭은 아니다."""
    check_readable(ecm, object_id, ai_ok=ai_ok)
    return current_of(ecm, object_id, CURRENT_READ)


def read_from_kept(ecm: Ecm, args, kept: Kept, *, picked: bool = False) -> int:
    """남긴 글자로 답한다 — 문서는 받지 않는다. 등급 문(``read_gate``)을 먼저 지난다 — 남긴 뒤 기밀 · 핵심기술이 된 문서를 막는다. 그
    뒤에 판 머리(``tell_version``)를 이른다 — 지난 판의 남긴 글자를 지금 판으로 읽지 않게. ``picked`` 는 고른 읽기의 장인가다."""
    read_gate(ecm, args)
    tell_version(ecm, args)
    tell_kept(kept, as_file=args.as_file, object_id=args.object_id, picked=picked)
    return EXIT_OK


def read_fresh(ecm: Ecm, args) -> int:
    """문서를 새로 받아 글자를 뽑아 말한다(``read_document`` → ``tell_read``)."""
    got = read_document(ecm, Agent.from_env(), args.object_id, allow_picker=args.allow_picker, ai_ok=args.ai_ok, gated=gated(args))
    tell_version(ecm, args)
    tell_read(got, args.object_id, as_file=args.as_file)
    return EXIT_OK


def read_picked(ecm: Ecm, args, picks: tuple[str, ...], received: pathlib.Path | None) -> int:
    """고른 시트 · 장만 읽어 말한다. ``received`` (``ReadRoute.received``)가 있으면 등급 문을 지난 뒤 그 파일에서 읽고(다시 받지 않는다 · 창이
    안 뜬다), 없으면 새로 받아 읽는다. 고른 글자는 온 판의 남긴 글자를 덮지 않고 곁의 고름마다 한 장(``picked_suffix``)에 남긴다. 읽는 손이 글
    곁에 평문 파일을 놓았으면 그 장 곁에 같은 이름으로 남기고(``keep_plain``) 그 자리를 이른다. 판독(``--ocr``)이면 읽는 손이 낸 쪽
    그림을 그 장 곁의 폴더에 남기고(``keep_shots``) 그 자리를 이른다 — 판독 글의 수치 · 고유명사를 대조할 그림이다."""
    if received is not None:
        read_gate(ecm, args)
        got = extract_text(received, picks=picks, shots=args.ocr)
        text, summary, plain, shots = got.text, got.summary, got.plain, got.shots
        head = reread_head(summary, received)
    else:
        fetched = read_document(ecm, Agent.from_env(), args.object_id, allow_picker=args.allow_picker, ai_ok=args.ai_ok, picks=picks,
                                shots=args.ocr, gated=gated(args))
        text, summary, received, plain, shots = fetched.text, fetched.summary or NO_SUMMARY, pathlib.Path(fetched.opened.path), fetched.plain, fetched.shots
        head = read_head(fetched, summary)
    tell_version(ecm, args)
    path = keep_text(text, summary, received, args.object_id, suffix=picked_suffix(picks))
    head += plain_kept_words(keep_plain(plain, path), None if args.outline else received, args.object_id)   # 구조 한 장은 평문을 안 놓는 판이다
    if shots:
        head += "\n" + SHOTS_KEPT_WORD.format(path=keep_shots(shots, path))
    _tell_text(f"{head}\n고른 것만 읽었다({' '.join(picks)}) — 온 판의 남긴 글자는 그대로다", text, path, as_file=args.as_file, picked=True)
    return EXIT_OK


TABLES_PICK = re.compile(r"[\s,]*\d+(?:[\s,]+\d+)*[\s,]*")   # 읽는 손(-Tables)이 받는 꼴 — 쉼표나 빈칸으로 가른 번호
LAID_TABLES_WORD = "남긴 평문에서 표를 받았다(문서를 다시 받지 않았다 · 앱도 안 떴다): {plain}"


def read_laid_tables(ecm: Ecm, args, kept: Kept, plain: pathlib.Path) -> int:
    """고른 표를 남긴 평문에서 받아 말한다 — 등급 문을 지난 뒤 drm-office-read 의 짓는 손(``TABLES_BUILDER`` 의 ``tables`` 갈래)에 맡긴다.
    표의 쪽은 남긴 글자의 표 목록에서 잇는다. 고른 글자는 온 판의 남긴 글자를 덮지 않고 곁의 고름마다 한 장(``picked_suffix``)에 남긴다."""
    read_gate(ecm, args)
    text = laid_tables_text(kept.path, plain, args.tables)
    received = kept.received or plain
    head = "\n".join([f"[표] {received.name} — 고른 표 {args.tables.strip()}", LAID_TABLES_WORD.format(plain=plain)])
    tell_version(ecm, args)
    path = keep_text(text, head.splitlines()[0], received, args.object_id, suffix=picked_suffix(pick_args(tables=args.tables)))
    _tell_text(f"{head}\n고른 것만 읽었다(-Tables {args.tables.strip()}) — 온 판의 남긴 글자는 그대로다", text, path, as_file=args.as_file, picked=True)
    return EXIT_OK


def tell_version(ecm: Ecm, args) -> None:
    """읽기 답의 판 머리 — 지난 판을 일부러 읽은 판(``--this-version``)이면 읽은 뒤에 지난 판인가를 묻고(``tell_superseded``), 그 밖은
    ``current_route`` 가 둔 머리(``args.read_head``)가 있으면 그 줄을 낸다."""
    if args.this_version:
        tell_superseded(args.object_id, *superseded_version(ecm, args.object_id))
    elif args.read_head:
        print(args.read_head)


def superseded_version(ecm: Ecm, object_id: str) -> tuple[str, str, str]:
    """준 열쇠가 지난 판이면 (지금 판의 열쇠, 그 판 · 못 읽으면 ?, 빈 글자), 못 가렸으면 (빈 글자, 빈 글자, 까닭), 지금 판이면 빈 글자 셋.
    ``superseded`` 와 같이 읽기 · 올리기가 끝난 뒤의 물음이라 판을 못 읽어도 올리지 않는다 — 올리면 이미 받은 글자가 안 찍힌다."""
    now, why = superseded(ecm, object_id)
    if not now:
        return "", "", why
    try:
        return now, ecm.version(now) or "?", ""
    except EcmError:
        return now, "?", ""


def tell_superseded(object_id: str, now: str, version: str, why: str) -> None:
    """읽은 뒤의 판 머리 한 줄 — 준 열쇠의 판 그대로 읽은 판(``--this-version``)에서, 준 열쇠가 지난 판이면 그렇다고 지금 판의
    열쇠와 함께 말한다. 지금 판이면 말이 없다."""
    if now:
        print(f"⚠ 준 열쇠 {object_id} 는 지난 판이다 — 아래는 그 지난 판의 글자다. 지금 판의 열쇠는 {now}(판 {version}) — "
              f"사람에게 어느 판을 읽었는지 말하고, 지금 판이 필요하면 read {now}")
    elif why:
        print(f"⚠ {why}")


def _tell_text(head: str, text: str, path: pathlib.Path, *, as_file: bool, picked: bool = False) -> None:
    """머리와 글자를 낸다 — 한 답(``ep_session.OUT_BYTES``)에 드는 글자는 화면에, 안 드는 글자는(``as_file`` 이면 짧아도) 남긴
    파일의 경로만. 화면에 찍으면 통째로 실리거나 잘리고, 파일이면 모델이 나눠 읽고 찾는다. ``picked`` 면 고른 읽기의 장이다 — 고름까지
    같아야 이 파일로 답하니 그렇게 이른다."""
    again = (f"이 {'고른 글을' if picked else '문서를'} 다시 보려면 같은 열쇠{' · 같은 고름으' if picked else ''}로 read 를 부른다"
             "(다시 받지 않고 이 파일로 답한다)")
    whole = f"{head}\n글자를 남겼다: {path} — {again}\n---\n{text}\n"
    if as_file or len(whole.encode("utf-8")) > ep_session.OUT_BYTES:
        print(head)
        print(f"글자 {len(text)} 자는 파일에 있다: {path} — 머리 두 줄과 --- 아래가 글자다. 앞에서부터 나눠 읽거나 낱말로 찾아 필요한 "
              "대목만 본다(통째로 읽지 않는다). 워드 · PDF 의 표는 본문에 「[표 N · 쪽 P · 행 × 열]」 한 줄로 서고, 글 앞 「표 목록」의 번호로 "
              f"read --tables N,M 을 부르면 그 표만 받는다. {again}")
        return
    print(whole, end="")


def tell_read(got: ReadResult, object_id: str, *, as_file: bool = False) -> None:
    """읽은 결과로 답한다 — 글자를 늘 파일로 남기고(``keep_text``) 읽는 손이 곁에 놓은 평문 파일(``got.plain``)도 그 곁에 남긴 뒤
    (``keep_plain``) 그 파일들과 머리(``read_head``)를 ``_tell_text`` 의 갈래로 낸다."""
    summary = got.summary or NO_SUMMARY
    path = keep_text(got.text, summary, pathlib.Path(got.opened.path), object_id)
    received = pathlib.Path(got.opened.path)
    _tell_text(read_head(got, summary) + plain_kept_words(keep_plain(got.plain, path), received, object_id), got.text, path, as_file=as_file)


def reread_head(summary: str, received: pathlib.Path) -> str:
    """남은 받은 파일에서 다시 읽은 답의 머리 — 읽는 손의 한 줄과 다시 받지 않았다는 것 · 그 파일 · 뜨는 명령."""
    return "\n".join([summary or NO_SUMMARY, f"받은 파일에서 다시 읽었다(문서를 다시 받지 않았다 · 창도 안 떴다): {received} — "
                                         f"{received_gated(received)}"])


def read_head(got: ReadResult, summary: str) -> str:
    """새로 받아 읽은 답의 머리 — 읽는 손의 한 줄 · 받은 파일 · 기본 앱 · 창."""
    return "\n".join([summary, *_describe_open(got.opened, gated=True), f"창: {window_word(got.window)}"])


def tell_kept(kept: Kept, *, as_file: bool = False, object_id: str = "", picked: bool = False) -> None:
    """남겨 둔 글자로 답한다 — 받은 파일이 아직 있나 본 뒤(``still_received``) 말한다(``kept_words``). ``object_id`` 를 주면 평문을 안 남긴
    엑셀에 다시 읽는 명령을 그 열쇠로 댄다(``plain_kept_words``). ``picked`` 는 고른 읽기의 장인가다."""
    sides = plain_sides(kept.path.parent, kept.path.stem)
    kept_words(kept.head + plain_kept_words(sides, kept.received, object_id), kept.text, kept.path, still_received(kept.received), as_file=as_file,
               picked=picked)


def still_received(received: pathlib.Path | None) -> pathlib.Path | None:
    """남긴 글자가 가리키는 받은 파일이 아직 디스크에 있으면 그 자리 — 에이전트가 비웠으면 None."""
    return received if received is not None and received.is_file() else None


def kept_words(head: str, text: str, path: pathlib.Path, received: pathlib.Path | None, *, as_file: bool, picked: bool = False) -> None:
    """남긴 글자로 한 답의 말 — 문서를 받지 않았다는 것과 다시 받아야 하는 자리. ``received`` 는 아직 있는 받은 파일이다."""
    if received is not None:   # 에이전트가 아직 안 비웠다 — 그림은 그 파일로 뜨고, 앞서 뜬 것이면 뜨는 손이 알아본다
        visuals = (f"받은 파일이 남아 있다: {received} — {received_gated(received)}(앞서 뜬 그림이면 앱을 안 띄운다). 글자가 이상하면 --fresh "
                   "로 다시 받는다")
    else:
        visuals = "표 · 그림을 떠야 하거나(받은 파일이 있어야 한다) 글자가 이상하면 --fresh 로 다시 받는다"
    note = f"남긴 글자다 — 문서를 다시 받지 않았다(창도 안 떴다). 다음: {visuals}"
    _tell_text(f"{head}\n{note}", text, path, as_file=as_file, picked=picked)
