"""문서를 받아 띄우고 그 창을 닫은 뒤 글자 · 표 · 쪽 그림을 뽑는다 — 뽑는 일은 형제 스킬 drm-office-read 의 손이 한다.

온 한 판은 ``read_document`` 가 ``ReadResult`` 로 낸다. 이미 받아 둔 파일에서만 뽑는 길(``extract_text`` · ``laid_tables_text``)도 여기 있다. 읽다 진 판은 받은 파일의 경로와 창이
어떻게 됐나를 예외의 말에 싣는다."""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

from ecm_base import (ACROBAT, AgentError, DEFAULT_READER, EcmError, HandAnswer, NO_KEEP_FLAG, Opened, PLAIN_EXT, PLAIN_PAGE_TAG, POWERSHELL_DASHES,
    READER_GATE_FLAG, READER_UNREADABLE, READ_TIMEOUT, ReadError, ReadResult, SCAN_SHOT_GLOB, TABLES_BUILDER, TEXT_EXT, Ticket, VIEW_FOLDER,
    powershell, run_hand)
from ecm_server import Ecm
from ecm_agent import Agent, received_for
from ecm_gate import check_readable
from ecm_windows import WINDOW_WORD, close_window, launched_app, open_document, reader_peek, viewer_of, window_word


# 글자를 뽑는 손이 시한을 넘긴 말 — {0} 초. 읽기만 하는 손이라 문서함에 남긴 것이 없다
READ_CUT = ("읽는 손이 {0:.0f} 초 안에 글자를 못 내 끊었다 — 문서가 아주 크거나 오피스가 멈췄다(읽기만 했다 · 잠그거나 올린 것은 없다). 다음: 같은 read 에 "
            "--outline 을 붙여 구조부터 보고, 필요한 것만 --pages · --sheets · --slides 로 골라 읽는다. 그것도 끊기면 사람에게 이 말을 전한다")


# 받은 파일을 앱이 「권한 없음」으로 못 연 답의 낱말 — 파수 열람 권한은 이 로그온의 평소 Edge EP 로그인이 세우고, 그 로그인은 문서함 웹
# 세션과 따로 풀린다. 한 번 선 로그인은 그 로그온에서 다시 안 묻는 문(ordinary_said)을 지나도 여기서 진다
AGENT_DENIED = ("액세스 권한이 없습니다", "access denied", "Access is denied")
AGENT_DENIED_NEXT = ("다음: 평소 EP 로그인이 풀렸을 수 있다 — 사람에게 알리고 평소 Edge 에서 EP 에 다시 로그인한 뒤 같은 명령을 한 번 더 돌린다. "
                     "그래도 같은 말이면 그 문서의 열람 권한을 올린 이에게 묻게 한다")


@dataclass(frozen=True)
class Extracted:
    """읽는 손 한 판이 낸 것 — 글자 · 그 손의 한 줄 · 글 곁의 평문 파일(꼬리 → 바이트) · 판독한 쪽 그림(이름 → 바이트)."""
    text: str
    summary: str
    plain: dict
    shots: dict


def reader_path() -> pathlib.Path:
    """글자를 뽑는 손(read-drm.ps1)의 자리 — 환경변수 ``ECM_DRM_READER``, 비었으면 ``DEFAULT_READER``."""
    return pathlib.Path(os.environ.get("ECM_DRM_READER", "").strip() or DEFAULT_READER).expanduser()


def extract_text(path: pathlib.Path, *, picks: tuple[str, ...] = (), shots: bool = False) -> Extracted:
    """받은 파일을 drm-office-read 의 읽는 손에 넘겨 그 한 판이 낸 것(``Extracted``)을 낸다. 손이 놓은 파일은 임시 폴더째 바로 지운다 — 그
    전에 글자 · 평문 파일(``read_reader_plain`` — 워드 · 엑셀)을, ``shots`` 면(판독을 부른 고름) 쪽 그림(``reader_shots``)까지 담는다.

    ``-NoKeep`` 을 준다 — 읽는 손이 제 자리에 한 벌 더 남기면 등급 문을 안 지나는 사본이 생긴다. ``picks`` 는 읽는 손의 고름 인자
    (``pick_args`` 가 짓는다) 그대로다."""
    reader = reader_path()
    if not reader.exists():
        raise ReadError(f"글자를 뽑는 손이 없다: {reader} — 스킬 drm-office-read 가 깔렸는지 본다", stepped=True)
    out_dir = pathlib.Path(tempfile.mkdtemp(prefix="ecm-read-"))
    try:
        answer = powershell(reader, str(path), "-OutDir", str(out_dir), NO_KEEP_FLAG, READER_GATE_FLAG, *picks, timeout=READ_TIMEOUT)
        text_file, summary = reader_text_file(answer, path, out_dir)
        return Extracted(text_file.read_text(encoding="utf-8-sig"), summary, read_reader_plain(out_dir, path.name),
                         reader_shots(out_dir) if shots else {})
    except subprocess.TimeoutExpired:
        raise ReadError(READ_CUT.format(READ_TIMEOUT), stepped=True) from None
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


def reader_text_file(answer: HandAnswer, path: pathlib.Path, out_dir: pathlib.Path) -> tuple[pathlib.Path, str]:
    """읽는 손 한 판의 끝을 가려 (``out_dir`` 에 놓인 읽을 글 파일, 그 손의 한 줄)을 낸다 — 받는 꼴이 아니라는 줄이거나 글을 못 냈으면
    ``ReadError``."""
    lines = [l for l in answer.text.splitlines() if l.strip()]
    summary = next((l for l in lines if l.startswith("[")), "")
    texts = sorted(out_dir.glob(f"*{TEXT_EXT}"))
    if summary.startswith(READER_UNREADABLE):
        raise ReadError(f"이 꼴({path.suffix})은 읽는 손이 글자로 뽑지 않는다 — 화면에서 보려면 open 으로 연다", stepped=True)
    if answer.code != 0 or not texts:
        why = summary or (lines[-1] if lines else answer.err[-300:])
        if any(word in why for word in AGENT_DENIED):
            raise ReadError(f"읽는 손이 글자를 못 냈다 — {why.rstrip('. ')}. {AGENT_DENIED_NEXT}", stepped=True)
        raise ReadError(f"읽는 손이 글자를 못 냈다 — {why or '까닭 없음'}")
    return texts[0], summary


def reader_shots(out_dir: pathlib.Path) -> dict:
    """읽는 손이 ``out_dir`` 에 낸 판독한 쪽 그림 — 이름 → 바이트. 판독 글의 「(쪽 그림 이름)」 이 그 이름이다."""
    return {p.name: p.read_bytes() for p in sorted(out_dir.glob(SCAN_SHOT_GLOB)) if p.is_file()}


def plain_sides(folder: pathlib.Path, stem: str) -> list[pathlib.Path]:
    """폴더에서 「<stem><꼬리>」 꼴의 평문 곁 파일 — 꼬리는 평문 확장자(``PLAIN_EXT``), 워드 쪽 고름이면 그 앞에 쪽 꼬리(``PLAIN_PAGE_TAG``).
    이름이 꼭 그 꼴인 것만 — 온 판 장의 이름은 고른 장(「<장 이름>.picked…」)의 앞머리라 넓게 고르면 고른 장의 평문까지 걸린다."""
    kinds = "|".join(re.escape(ext.lower()) for ext in PLAIN_EXT.values())
    page = r"\d+".join(re.escape(part) for part in PLAIN_PAGE_TAG.split("{0}", 1))
    exact = re.compile(re.escape(stem) + rf"(?:{page})?(?:{kinds})", re.IGNORECASE)
    return sorted(p for p in folder.iterdir() if exact.fullmatch(p.name) and p.is_file())


def read_reader_plain(out_dir: pathlib.Path, name: str) -> dict:
    """읽는 손이 ``-OutDir`` 의 글 곁에 둔 평문 파일(``plain_sides``) — 받은 파일 이름 뒤의 꼬리(「.xlsx」 · 쪽 고름이면 「.p2.docx」 꼴)마다
    꼬리 → 바이트. 없으면 빈 것이다(덱 · 구조 한 장 · 칸 한도에 잘린 엑셀은 안 놓는다)."""
    return {p.name[len(name):]: p.read_bytes() for p in plain_sides(out_dir, name)}


def pick_args(sheets: str = "", slides: str = "", max_cells: int | None = None, pages: str = "", *, range_: str = "",
              outline: bool = False, ocr: bool = False, tables: str = "") -> tuple[str, ...]:
    """read 의 고름(``--sheets`` · ``--range`` · ``--slides`` · ``--pages`` · ``--tables`` · ``--max-cells`` · ``--outline`` · ``--ocr``)을 읽는 손의 인자로 —
    엑셀 시트는 이름을 / 로 잇고(시트 이름에 못 드는 글자다 · 이름은 앞뒤 빈칸까지 그대로 넘긴다), 시트 안 범위는 「시트!A1 주소」를 / 로
    이은 글 그대로, 파워포인트 장 · 워드 쪽 · 워드 표(읽을 글 「표 목록」의 번호)는 번호를 쉼표로 잇는다. 구조만(-Outline) · 스캔본 쪽 판독(-Ocr)은 깃발 하나다 — 판독에 쪽이
    없는 것 같은 어긋남은 읽는 손이 가른다."""
    def named(names: str) -> str:   # 줄표로 시작하는 값은 PowerShell 이 인자 이름으로 읽을 수 있다 — 앞의 / 는 손이 빈 이름으로 버린다
        return "/" + names if names.startswith(POWERSHELL_DASHES) else names
    out: tuple[str, ...] = ()
    if sheets:
        out += ("-Sheets", named(sheets))
    if range_.strip():
        out += ("-Range", named(range_.strip()))
    if slides.strip():
        out += ("-Slides", slides.strip())
    if pages.strip():
        out += ("-Pages", pages.strip())
    if tables.strip():
        out += ("-Tables", tables.strip())
    if max_cells is not None:
        out += ("-MaxCells", str(max_cells))
    if outline:
        out += ("-Outline",)
    if ocr:
        out += ("-Ocr",)
    return out


def read_document(ecm: Ecm, agent: Agent, object_id: str, *, allow_picker: bool = False,
                  ai_ok: bool = False, picks: tuple[str, ...] = (), shots: bool = False, gated: bool = False) -> ReadResult:
    """보안등급을 보고(``check_readable``) → 열고 → 에이전트가 띄운 창을 닫고 → 받은 파일에서 글자를 뽑아 ``ReadResult`` 를 낸다.
    ``picks`` · ``shots`` 는 ``extract_text`` 에 그대로 넘긴다(고름 · 판독한 쪽 그림도 담나). ``gated`` 는 그 열쇠의 등급 문을 이 판에서 이미
    지났다는 표지다(``read_key`` — 받기 전에 같은 문을 두 번 안 묻는다).

    닫는 것이 먼저다 — 오피스가 그 파일을 쥐고 있으면 읽는 손이 파일 머리를 못 읽는다. Reader 는 파일을 안 쥐어, pdf 창을 못 닫은 판은
    그렇다고 이르고 읽기를 잇는다(``close_opened``). 받은 파일은 그 자리에 남는다. 받기가 실패해도 받는 자리에 이 문서의 새 파일이 섰으면
    그 창을 닫고 같은 예외를 낸다(``close_landed`` — ``front`` 는 받기 전에 본 Reader 의 앞 탭).
    """
    if not gated:
        check_readable(ecm, object_id, ai_ok=ai_ok)
    before = agent.received(VIEW_FOLDER)
    front = ""                 # 받기 전에 본 Reader 의 탭들 — Reader 가 띄울 파일일 때만 본다(손 하나를 띄우는 값이 든다)
    asked: Ticket | None = None   # 받으러 간 문서의 표 — 받기가 진 뒤 받는 자리에 선 파일이 이 문서의 것인가를 가린다

    def peek(ticket: Ticket, progid: str) -> None:
        nonlocal front, asked
        asked = ticket
        if viewer_of(progid) == ACROBAT:
            front = reader_peek()

    try:
        opened = open_document(ecm, agent, object_id, allow_picker=allow_picker, before_receive=peek)
    except AgentError as exc:
        closed = close_landed(agent, before, front, asked)
        if not closed:
            raise
        raise type(exc)(f"{exc} — {closed}", stepped=exc.stepped) from exc
    window = close_opened(opened, front)
    try:
        got = extract_text(opened.path, picks=picks, shots=shots)
    except ReadError as exc:
        unread = ReadError(f"{exc} — 받은 파일: {opened.path} · 창: {window_word(window)}", stepped=getattr(exc, "stepped", False))
        unread.received = str(opened.path)
        raise unread from exc
    return ReadResult(got.text, got.summary, opened, window, got.plain, got.shots)


def close_opened(opened: Opened, front: str) -> str:
    """받아 연 문서의 창을 닫고 그 형편을 낸다(``ReadResult.window``) — pdf 보기 창을 못 닫은 판은 멈추지 않고 못 닫은 까닭의 글을 낸다. Reader
    가 띄운 채로도 받은 파일은 읽히고, 그 탭은 장부에 남아 다음 닫기가 닫는다. 오피스는 그 파일을 쥐므로 예외를 그대로 올린다."""
    app = viewer_of(opened.progid)
    try:
        return close_window(opened.path, app, before=front)
    except (EcmError, OSError) as exc:
        if app != ACROBAT:
            raise
        why = (str(exc).splitlines() or [""])[0]   # 뒤 줄은 닫는 손의 JSON 이다
        return f"못 닫았다({why}) — 읽기에는 걸리지 않는다. 떠 있으면 다 본 뒤 사람이 닫는다(장부에 남아, 그 탭이 앞에 서면 다음 닫기가 닫는다)"


def close_landed(agent: Agent, before: set[pathlib.Path], front: str = "", ticket: Ticket | None = None) -> str:
    """받기가 실패했는데 보기 받는 자리에 ``before`` 에 없던 파일이 하나 섰으면 그 창을 닫고 닫은 형편의 말을 낸다 — 에이전트는 파일을
    받아 띄운 뒤에 답을 못 줄 수 있다. 둘 넘게 섰거나 하나여도 받으러 간 문서(``ticket``)의 것이 아니면(``received_for``) 사람이 문서함
    화면에서 그 사이 연 것일 수 있어 안 닫고 그 이름을 댄다. 선 파일이 없으면 빈 글자."""
    landed = sorted(agent.received(VIEW_FOLDER) - before)
    if len(landed) > 1:
        return f"받는 자리에 파일이 여럿 섰다({', '.join(p.name for p in landed)}) — 어느 것이 이 부름의 것인지 몰라 안 닫았다. 다 봤으면 사람이 닫는다"
    if not landed:
        return ""
    path = landed[0]
    if ticket is not None and not received_for(landed, ticket):
        return f"받는 자리에 선 {path.name} 은 이름에 이 문서의 열쇠가 없어 안 닫았다 — 사람이 그 사이 연 문서일 수 있다"
    try:
        window = WINDOW_WORD[close_window(path, viewer_of(launched_app(path.suffix, "")), before=front)]
    except (EcmError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        window = f"못 닫았다 — {exc}"
    return f"받는 자리에 선 {path.name} 의 창: {window}"


def laid_tables_text(kept: pathlib.Path, plain: pathlib.Path, tables: str) -> str:
    """짓는 손을 한 번 띄워 남긴 평문에서 고른 표의 글을 받는다 — 진 판은 그 손의 끝 줄을 실어 ``ReadError``."""
    out = pathlib.Path(tempfile.mkdtemp(prefix="ecm-tables-")) / f"tables{TEXT_EXT}"
    try:
        answer = run_hand([sys.executable, "-X", "utf8", str(TABLES_BUILDER), "tables", str(plain), "--text", str(out),
                           "--tables", ",".join(re.findall(r"\d+", tables)), "--pages-from", str(kept)], timeout=READ_TIMEOUT)
        if answer.code != 0 or not out.is_file():
            why = answer.err.splitlines()
            raise ReadError(f"남긴 평문에서 표를 못 받았다 — {why[-1] if why else f'종료 {answer.code}'}")
        return out.read_text(encoding="utf-8-sig")
    except subprocess.TimeoutExpired:
        raise ReadError(READ_CUT.format(READ_TIMEOUT), stepped=True) from None
    finally:
        shutil.rmtree(out.parent, ignore_errors=True)
