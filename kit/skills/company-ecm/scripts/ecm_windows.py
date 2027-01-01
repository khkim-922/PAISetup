"""받은 문서를 이 PC 의 앱 창으로 띄우고, 그 창만 닫는다 — 어느 앱으로 여나, 사람이 연 문서와 탭을 어떻게 안 건드리나가 여기서 정해진다.

부르는 명령 — ``open`` · ``default-app``. 창을 닫는 일은 PowerShell 손(``close_view.ps1`` · ``close_acrobat.ps1``)이 하고, 여기는 그 손을 띄워 답을 가른다. Reader 는 손이 띄운
탭을 장부(``READER_LEDGER``)에 적어 두고 그 탭만 닫는다."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
from collections.abc import Callable

import default_app
import ecm_mail
from ecm_base import (ACROBAT, ACROBAT_CLOSE_SCRIPT, CLOSE_EXIT, CLOSE_SCRIPT, EXIT_OK, EcmError, HandAnswer, NO_INSTANCE, OFFICE_OF_PROGID, Opened,
    POWERSHELL_DASHES, READER_LEDGER, READER_NAME_SEP, Ticket, WINDOW_WAIT, powershell)
from ecm_server import Ecm
from ecm_agent import Agent
from ecm_versions import CURRENT_OPEN, current_of
from ecm_gate import RECEIVED_SHOWN, received_gated


# pdf 보기 앱의 ProgId 앞머리 — 기본 앱 손이 pdf 에 쓰는 ProgId 들(default_app.PROGIDS)의 첫 마디. 그 손이 쓴 앱을 닫는 손이 모르면
# read 가 보기 창을 남긴다
ACROBAT_PROGID_HEADS = tuple(sorted({progid.split(".")[0].lower() + "." for progid in default_app.PROGIDS[".pdf"]}))


def office_of(progid: str) -> str:
    """ProgId → 닫는 손이 붙을 오피스 앱 이름(Word · Excel · PPT). 오피스가 아니면 빈 글자."""
    low = progid.lower()
    return next((app for head, app in OFFICE_OF_PROGID.items() if low.startswith(head)), "")


def viewer_of(progid: str) -> str:
    """ProgId → 보기 창을 닫는 손이 붙을 앱 이름 — 오피스 셋에 Acrobat(Reader 포함)을 더한다. 닫을 줄 모르면 빈 글자."""
    return office_of(progid) or (ACROBAT if progid.lower().startswith(ACROBAT_PROGID_HEADS) else "")


def launched_app(ext: str, chosen: str) -> str:
    """그 확장자를 연 앱의 ProgId — 에이전트는 셸 연결로 띄우므로 Windows 가 푸는 앱(``resolved_progid``)이 뜬다. UserChoice 값
    (``chosen``)은 Windows 가 안 받아들인 채 남아 있을 수 있어 못 풀 때만 쓴다."""
    return default_app.resolved_progid(ext) or chosen


def open_document(ecm: Ecm, agent: Agent, object_id: str, *, allow_picker: bool = False,
                  before_receive: Callable[[Ticket, str], None] | None = None) -> Opened:
    """문서 하나를 에이전트로 받아 연다 — 열기 전에 그 확장자의 기본 앱을 세운다. ``before_receive`` 는 받을 파일을 안 뒤 · 받기 전에
    (열기 표, 그 파일을 열 앱의 ProgId)로 한 번 불린다(받기 전의 화면을 볼 자리).

    기본 앱을 사람이 골라야 하면 ``DefaultAppNeeded`` 로 멈춘다. ``allow_picker`` 면 멈추지 않고 열어, 사람이 Windows 의
    고르는 창에서 고르게 둔다(사람에게 그 일을 먼저 알린 뒤에만 준다). 연 앱은 받은 뒤에 묻는다 — 고르는 창에서 고른 것도 든다.
    """
    ticket = ecm.view(object_id)
    try:
        ensured = default_app.ensure(ticket.ext)
        progid, written = ensured.progid, ensured.written
    except default_app.DefaultAppNeeded:
        if not allow_picker:
            raise
        progid, written = "", False
    chosen = progid or default_app.state(ticket.ext).progid
    if before_receive:
        before_receive(ticket, launched_app(ticket.ext, chosen))
    path = agent.download_view(ticket, link=ecm.view_link(ticket.object_id, ticket.doc_id),
                               mail=lambda: ecm_mail.holding(ecm, ticket.object_id))
    return Opened(path, launched_app(ticket.ext, chosen), written)


CLOSE_SPARE = 60    # 닫는 손이 창을 기다리는 시한 밖에 더 주는 초
PEEK_TIMEOUT = 60   # 받기 전에 Reader 의 탭만 보는 손 한 판의 시한(초)
CLOSE_CUT_STEP = (" — 문서 창이 닫혔는지 모른다(닫기만 하는 손이라 저장하거나 올린 것은 없다). 앱이 멈춰 있으면 사람이 본 뒤 같은 명령을 "
                  "다시 부른다")


def close_window(path: pathlib.Path, app: str, *, wait: float = WINDOW_WAIT, before: str = "") -> str:
    """에이전트가 띄운 그 문서만 닫는다 — 그 앱에 남은 문서가 없을 때만 앱을 끈다. closed · not-found · not-front(Acrobat 에서 사람의
    pdf 가 앞 탭이라 이번 pdf 를 장부에 남겼다 — 그 탭이 앞에 서면 다음 닫기가 닫는다) · not-office 를 낸다."""
    if not app:
        return "not-office"
    return _close(path, app, wait, require_clean=False, before=before)[0]


def _close(path: pathlib.Path, app: str, wait: float, require_clean: bool, before: str = "") -> tuple[str, dict]:
    """그 문서만 닫는다 — 저장하지 않는다. ``require_clean`` 이면 저장 안 된 고침이 있을 때 안 닫고 "dirty" 를 낸다. ``before`` 는
    받기 전에 본 Reader 의 앞 탭(``reader_peek``)이다."""
    if app == ACROBAT:     # 보기 전용 — 저장할 것이 없다
        return _close_reader_tabs(path, wait, before)
    args = ["-Path", str(path), "-App", app, "-WaitSeconds", str(int(wait)), *(["-RequireClean"] if require_clean else [])]
    return _close_state(_close_hand(CLOSE_SCRIPT, *args, timeout=wait + CLOSE_SPARE, step=CLOSE_CUT_STEP))


def _close_hand(script: pathlib.Path, *args: str, timeout: float, step: str = "") -> HandAnswer:
    """닫는 손 한 판 — 시한을 넘기면 끊었다는 ``EcmError``. ``step`` 은 그 말에 붙일 다음 걸음이다 — 못 닫아도 읽기를 잇는 pdf 는 비운다
    (부르는 쪽이 제 말을 붙인다)."""
    try:
        return powershell(script, *args, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise EcmError(f"창 닫는 손이 {timeout:.0f} 초 안에 안 끝나 끊었다{step}", stepped=bool(step)) from None


def _close_state(answer: HandAnswer) -> tuple[str, dict]:
    """닫는 손의 끝 → (창의 상태, 손이 낸 JSON). 표(``CLOSE_EXIT``) 밖의 종료 값이면 ``EcmError``."""
    if answer.code in CLOSE_EXIT:
        return CLOSE_EXIT[answer.code], answer.said
    raise EcmError(f"창 닫는 손이 실패했다(종료 {answer.code}): {answer.words}")


def reader_peek() -> str:
    """받기 전에 떠 있는 Reader 의 인스턴스 · 탭 자리들 · 앞 탭 제목(「인스턴스|자리들|제목」 · 닫는 손의 ``-Peek``) — 닫을 때
    ``-Before`` 로 넘기면 손이 받기 전에 없던 탭 하나가 앞에 선 것을 이번 pdf 로 받는다(Reader 는 pdf 의 문서 제목을 파일 이름 대신
    띄운다). 손이 실패하면 빈 글자다 — 그때 닫는 손은 파일 이름으로만 받는다."""
    try:
        answer = powershell(ACROBAT_CLOSE_SCRIPT, "-Peek", timeout=PEEK_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    out = answer.out.splitlines()
    return out[-1] if answer.code == 0 and out and READER_NAME_SEP in out[-1] else ""


def _close_reader_tabs(path: pathlib.Path, wait: float, before: str = "") -> tuple[str, dict]:
    """Reader 에서 이번 pdf 와 앞 판에 모델이 띄운 탭(장부)을 닫는다 — 닫는 손이 앞 탭이 모델 것인 동안 닫고 사람의 탭에서 멈춘다.
    장부는 탭을 든다(「제목<TAB>탭 자리」 · 자리를 못 가리면 제목 — 꼴은 손의 머리말이 원본). 이번 pdf 는 손을 띄우기 전에 파일 이름으로
    장부에 적고(손이 도중에 멈춰도 남는다), 손이 낸 남은 탭 · 인스턴스로 장부를 다시 쓴다 — 손이 이번 탭을 받았으면 그 탭이 파일 이름
    자리에 든다."""
    instance, owned = reader_ledger()
    owned = list(dict.fromkeys([*owned, path.name]))
    write_reader_ledger(instance, owned)
    names = READER_NAME_SEP.join(owned)
    if names.startswith(POWERSHELL_DASHES):   # 줄표로 시작하는 값은 PowerShell 이 인자 이름으로 읽을 수 있다 — 앞의 가르는 글자는 손이 빈 이름으로 버린다
        names = READER_NAME_SEP + names
    answer = _close_hand(ACROBAT_CLOSE_SCRIPT, "-Path", str(path), "-WaitSeconds", str(int(wait)), "-Names", names,
                         "-Instance", instance, *(["-Before", before] if before else []), timeout=wait + CLOSE_SPARE)
    settle_reader_ledger(owned, path, answer.said)
    return _close_state(answer)


def settle_reader_ledger(owned: list[str], path: pathlib.Path, said: dict) -> None:
    """닫는 손이 낸 남은 탭 · 인스턴스(``said`` 의 ``left_names`` · ``instance``)로 장부를 다시 쓴다 — 손에 넘긴 이름(``owned``) 밖에서
    손이 도는 동안 다른 부름이 장부에 더한 이름은 이 손이 모르는 것이라 남기고, 손이 제목으로 받은 이번 pdf 의 파일 이름은 걷는다. 손이
    남은 탭을 안 냈으면(실패) 장부를 안 건드린다."""
    if "left_names" not in said:
        return
    known = {*owned, *([path.name] if said.get("title") else [])}
    added = [name for name in reader_ledger()[1] if name not in known]
    write_reader_ledger(str(said.get("instance", NO_INSTANCE)), list(dict.fromkeys([*map(str, said["left_names"]), *added])))


def reader_ledger() -> tuple[str, list[str]]:
    """모델이 Reader 에 띄운 pdf 의 장부(``READER_LEDGER``) — (묶인 인스턴스 — 닫는 손이 낸 열쇠 그대로, 아직 못 닫은 이름들).
    장부가 없거나 못 읽으면 (``NO_INSTANCE``, [])."""
    try:
        got = json.loads(pathlib.Path(READER_LEDGER).expanduser().read_text(encoding="utf-8"))
        return str(got["instance"]), [str(name) for name in got["names"]]
    except (OSError, ValueError, KeyError, TypeError):
        return NO_INSTANCE, []


def write_reader_ledger(instance: str, names: list[str]) -> None:
    """장부를 통째로 다시 쓴다 — 이름이 없으면 장부를 지운다. 반쯤 쓴 장부가 안 남게 곁에 쓰고 바꿔 단다."""
    place = pathlib.Path(READER_LEDGER).expanduser()
    if not names:
        place.unlink(missing_ok=True)
        return
    draft = place.with_name(place.name + ".tmp")
    draft.write_text(json.dumps({"instance": instance, "names": names}, ensure_ascii=False), encoding="utf-8")
    os.replace(draft, place)


WINDOW_WORD = {"closed": "닫았다", "not-found":f"{WINDOW_WAIT:.0f} 초 안에 못 찾았다 — 떠 있으면 사람이 닫는다",
               "not-front": "사람의 pdf 가 앞 탭이라 키를 안 보냈다 — 이 pdf 는 장부에 남아 그 탭이 앞에 서면 다음 닫기가 닫는다",
               "not-office": "닫을 줄 아는 앱(오피스 · Acrobat)이 아니라 안 닫았다 — 다 봤으면 사람이 닫는다"}


def window_word(window: str) -> str:
    """창을 닫은 형편(``close_opened`` 의 답)의 말 — 낱말이면 ``WINDOW_WORD`` 의 말, 못 닫은 까닭의 글이면 그 글 그대로."""
    return WINDOW_WORD.get(window, window)


def _describe_open(opened: Opened, *, gated: bool, object_id: str = "") -> list[str]:
    """받은 파일과 기본 앱의 두 줄 — 받은 파일 줄은 등급 문을 지났나(``gated``)에 따라 그 파일을 drm-office-read 로 열어도 되나를 든다."""
    app = f"기본 앱 {opened.progid or '사람이 고르는 창'}" + (" (이번에 적었다)" if opened.app_written else "")
    after = received_gated(opened.path) if gated else RECEIVED_SHOWN.format(object_id=object_id)
    return [f"받은 파일: {opened.path} — {after}", app]


def cmd_open(args, ecm: Ecm) -> int:
    """문서를 받아 화면에 띄우고 받은 파일 줄을 말한다(등급 문을 안 지난 사람의 창이다). 준 열쇠가 지난 판이면 지금 판을 띄우고 그렇다고 먼저
    이른다(``current_of``) — ``--this-version`` 이면 준 판을 띄운다. 지금 판 묻기는 등급 문을 안 기다린다: 이 창은 문을 안 지나고, 그 걸음과 같은
    꼴의 받기 요청을 어차피 보낸다."""
    key = args.object_id
    if not args.this_version:
        moved = current_of(ecm, key, CURRENT_OPEN)
        if moved.head:
            print(moved.head)
        key = moved.key
    opened_words(open_document(ecm, Agent.from_env(), key, allow_picker=args.allow_picker), key)
    return EXIT_OK


def opened_words(opened: Opened, object_id: str) -> None:
    """화면에 띄운 문서의 말 — 받은 파일 줄(등급 문을 안 지났다)과 기본 앱."""
    print("\n".join(_describe_open(opened, gated=False, object_id=object_id)))


def cmd_default_app(args, ecm: None) -> int:
    """확장자의 기본 앱 상태와 이 PC 의 해시 셈을 읽어 말한다 — 쓰지 않는다."""
    ext = default_app.normalize(args.ext)
    now, check = default_app.state(ext), default_app.preflight()
    default_app_words(ext, now, default_app.resolved_progid(ext), default_app.pick_progid(ext), check)
    return EXIT_OK


def default_app_words(ext: str, now, resolved: str, pick: str, check) -> None:
    """기본 앱 상태의 말 — 지금 고름 · Windows 가 푸는 앱 · 고를 앱 · 해시 셈이 맞은 수."""
    print(f"{ext} — 지금 {now.progid or '안 정해짐'}{f' ({now.where})' if now.where else ''} · Windows 가 푸는 앱 "
          f"{resolved or '없음'} · 고를 앱 {pick or '없음'}")
    print(f"이 PC 의 해시 계산 — Windows 가 적은 {check.total} 개 중 {check.matched} 개가 같다")
