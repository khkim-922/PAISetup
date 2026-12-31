"""고친 문서를 다음 판으로 올린다 — 미리 보기가 낸 확인 열쇠가 맞을 때만 창을 닫고 편집완료를 누른다.

부르는 명령 — ``preview-checkin`` · ``checkin``. 편집완료 창은 PowerShell 손(``checkin_window.ps1``)이 누른다. 창과 잠금이 어떤 상태인가를 ``CHECKIN_…`` 가운데 하나로 셈하고, 오른 판은
다시 읽어 본다."""

from __future__ import annotations

import pathlib
import shlex
import subprocess
import time
from dataclasses import dataclass

from ecm_base import (AGENT_FILE_SUFFIX, ArgsError, CANCEL_NEXT, CHECKIN_ATTACH_TRIES, CHECKIN_REATTACH_WAIT, CHECKIN_SCRIPT, CHECKIN_WAIT, DocState,
    EXIT_OK, EcmError, FIND_ONLY_DESC, GATE_EDIT, OFFICE_BY_EXT, POLL, POWERSHELL_DASHES, SessionExpired, SessionMissing, Stale, UNCHANGED_WAIT,
    VERSION_POLL, VERSION_WAIT, WINDOW_WAIT, _object_id, powershell, token)
from ecm_server import Ecm
from ecm_agent import checkout_file
from ecm_versions import superseded
from ecm_gate import capture_command, gate
from ecm_windows import _close
from ecm_change import save_window
from ecm_save import sent_but_unread_word


PENDING_TIMEOUT = 60.0      # 편집완료 창을 찾기만 하는 손 한 판의 시한
PRESS_SPARE = 90            # 편집완료 창 손이 창을 기다리는 시한 밖에 더 주는 초

DESC_EMPTY_PREVIEW = "동료가 판 이력에서 읽을 한 줄을 적는다"   # 수정 내용이 빈 판의 말 — 미리 보기
DESC_EMPTY_CHECKIN = "무엇을 고쳤나를 한 줄 적는다"              # 같은 판의 말 — 올리기


# 올리기 손이 문 앞에서 멈출 때의 말 — 아무것도 안 닫았다
CHECKIN_NO_VERSION = "문서 정보에서 지금 판을 못 읽었다 — 다음 판을 가릴 수 없어 올리지 않는다"
CHECKIN_KEY_STALE = ("확인 열쇠가 지금과 다르다 — 미리 본 뒤 문서가 다시 저장됐거나(사람 · change) 판이 바뀌었거나 수정 내용 글이 "
                     "다르다. 아무것도 안 닫았다. preview-checkin 으로 다시 보이고 그 열쇠로 올린다")
CHECKIN_WINDOW_DIRTY = ("창의 문서에 미리 본 뒤 고친 것(저장 안 됨)이 있다 — 아무것도 안 닫았다. preview-checkin 으로 그 판을 저장해 "
                        "다시 보이고 그 열쇠로 올린다")
# 올리기의 상태 — 창을 닫은 뒤와 편집완료 창 손이 끝난 뒤, 셈은 이 가운데 하나를 낸다
CHECKIN_UNSEEN = 2                   # 편집완료 창 손(checkin_window.ps1)의 종료 값 — 시한 안에 그 문서의 창이 안 떴다
CHECKIN_UNCHANGED = "unchanged"      # 고친 것 없이 풀렸다 — 에이전트가 편집완료 창 없이 잠금만 풀었다
CHECKIN_NO_WINDOW = "no-window"      # 문서 창도 편집완료 창도 없다
CHECKIN_PRESS = "press"              # 편집완료 창을 누르러 간다
CHECKIN_OTHERS_LEFT = "others-left"  # 같은 앱에 다른 문서가 남아 편집완료 창이 안 떴다
CHECKIN_UNCOUNTED = "uncounted"      # 같은 앱에 남은 문서를 못 세어 앱을 안 껐고 편집완료 창이 안 떴다
CHECKIN_STILL_LOCKED = "still-locked"   # 편집완료 창이 안 떴고 문서는 아직 잠겨 있다
CHECKIN_SAVED_OPEN = "saved-open"    # 편집완료의 저장은 보냈는데 창이 안 닫혔다
CHECKIN_NOT_PRESSED = "not-pressed"  # 편집완료 창을 누르지 않았다
CHECKIN_PRESSED = "pressed"          # 눌렀고 창이 닫혔다


@dataclass(frozen=True)
class CheckedIn:
    """올리기의 끝 — 앞 판 · 뒤 판(고친 것 없이 풀렸으면 같다) · 고른 판, 판이 올랐으면 새 판의 열쇠(못 받았으면 그 까닭)."""
    version_before: str
    version_after: str
    picked: str            # 편집완료 창에서 고른 판
    new_key: str = ""      # 판이 오른 뒤 지금 판의 열쇠 — 옛 열쇠가 그대로 나오면 빈 글자
    key_why: str = ""      # 새 판의 열쇠를 못 가린 까닭

    @property
    def unchanged(self) -> bool:
        """고친 것 없이 풀려 판이 그대로인가."""
        return self.version_after == self.version_before


@dataclass(frozen=True)
class CheckinPlan:
    """올리기 미리 보기 — 서버를 안 바꾼다. ``token`` 이 확인 열쇠다(문서 · 지금 판 · 수정 내용 · 미리 본 때 디스크의 그 파일 판)."""
    object_id: str
    name: str
    version: str
    desc: str
    path: pathlib.Path
    stamp: tuple[int, int]   # 미리 본 때 그 파일의 (고친 시각 ns, 크기) — 올릴 때 다시 재어 견준다
    saved: bool              # 이 미리 보기가 창의 고침을 저장했나
    closed: bool             # 문서 창이 이미 닫혀 편집완료 창이 떠 있나(사람이 먼저 닫았다)

    @property
    def token(self) -> str:
        """확인 열쇠 — 문서 · 지금 판 · 수정 내용 · 파일 · 미리 본 때 그 파일 판의 지문(``checkin_token``)."""
        return checkin_token(self.object_id, self.version, self.desc, self.path, self.stamp)


def file_stamp(path: pathlib.Path) -> tuple[int, int]:
    """디스크의 그 파일 판 — (고친 시각 ns, 크기). 오피스가 쥔 감긴 파일은 바이트를 못 읽어 시각 · 크기로 잰다."""
    stat = pathlib.Path(path).stat()
    return stat.st_mtime_ns, stat.st_size


def checkin_token(object_id: str, version: str, desc: str, path: pathlib.Path, stamp: tuple[int, int]) -> str:
    """올리기의 확인 열쇠 — 판이 바뀌거나, 그 파일이 다시 저장되거나(사람 · change), 수정 내용 글이 다르면 달라진다."""
    return token("checkin", object_id.lower(), version, desc.strip(), str(pathlib.Path(path).resolve()).lower(), *stamp)


def checkin_pending(object_id: str) -> bool:
    """그 문서의 편집완료 창이 이미 떠 있나 — 사람이 오피스를 먼저 끈 판. 창을 찾기만 하고 누르지 않는다. 손이 못 돌았거나 시한을 넘기면 떠
    있나를 모른다는 ``EcmError``."""
    try:
        got = powershell(CHECKIN_SCRIPT, "-ObjectId", object_id, "-Desc", FIND_ONLY_DESC, "-Current", "0", "-WaitSeconds", "2",
                         "-FindOnly", timeout=PENDING_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise EcmError(f"편집완료 창을 찾는 손이 {PENDING_TIMEOUT:.0f} 초 안에 안 끝나 끊었다 — 그 창이 떠 있는지 모른다(찾기만 하는 손이라 누른 "
                       "것도 올린 것도 없다). 같은 명령을 한 번 다시 부른다", stepped=True) from None
    if got.code not in (0, CHECKIN_UNSEEN):
        raise EcmError(f"편집완료 창을 찾는 손이 못 돌았다(종료 {got.code}) — 그 창이 떠 있는지 모른다(찾기만 하는 손이라 누른 것도 올린 것도 "
                       f"없다): {got.words[-300:].strip()}")
    return got.code == 0


def checkin_inputs(path, object_id: str, desc: str, empty_why: str, docs_root=None) -> tuple[str, str, pathlib.Path]:
    """올리기 · 그 미리 보기의 값 가운데 서버 없이 가릴 수 있는 것 — 문서 열쇠 · 수정 내용 · 그 문서를 편집으로 받은 파일인가.
    (열쇠, 다듬은 수정 내용, 받은 파일)을 낸다. 명령줄은 세션보다 먼저 부른다(``precheck``)."""
    object_id = _object_id(object_id)
    desc = desc.strip()
    if not desc:
        raise ArgsError(f"수정 내용(--desc)이 비었다 — {empty_why}")
    return object_id, desc, checkout_file(path, object_id, docs_root)


def prepare_checkin(ecm: Ecm, path: pathlib.Path, object_id: str, desc: str, *, ai_ok: bool = False,
                    docs_root=None) -> CheckinPlan:
    """올리기를 미리 본다 — 창의 고침을 저장하고(저장 안 된 고침이 있을 때만) 지금 판 · 잠금을 읽어 확인 열쇠를 낸다. 서버를 안
    바꾼다. 문서가 잠겨 있지 않거나(편집이 취소됐다) 남이 잠갔거나 판을 못 읽거나 문서 창도 편집완료 창도 없으면 ``EcmError``.

    창을 건드리기 전에 등급 문(``gate``)을 지난다 — 미리 보기는 고친 자리를 찍어 보이라는 말을 내고, 사람이 ECM 화면에서 편집으로 연
    파일을 이어받은 판은 앞 걸음(``edit_document``)의 문이 없다. 등급은 이미 읽는 속성 화면(``doc_state``)의 것이다."""
    object_id, desc, path = checkin_inputs(path, object_id, desc, DESC_EMPTY_PREVIEW, docs_root)
    state = ecm.doc_state(object_id)
    gate(state.security, ai_ok=ai_ok, stopped=GATE_EDIT)
    refuse_unpreviewable(state)
    if state.locked and not ecm.checked_out_by_me(object_id):
        raise EcmError(f"이 문서는 다른 사람({state.lock_owner or '누군가'})이 편집 중이다 — 이 받은 파일은 앞서 풀린 편집의 것이라 올리지 못한다. "
                       "창은 건드리지 않았다. 그 사람이 편집을 마친 뒤 edit 로 지금 판을 다시 연다", stepped=True)
    saved, closed = save_or_already_closed(path, object_id)
    return CheckinPlan(object_id, AGENT_FILE_SUFFIX.sub("", path.name), state.version, desc, path, file_stamp(path), saved, closed)


def refuse_unpreviewable(state: DocState) -> None:
    """올리기를 미리 볼 수 있는 문서인가 — 지금 판을 못 읽었거나 편집 잠금이 없으면(취소됐거나 이미 올라갔다) ``EcmError``."""
    if not state.version:
        raise EcmError("문서 정보에서 지금 판을 못 읽었다 — 다음 판을 가릴 수 없어 올리기를 미리 보지 않는다")
    if state.locked is False:
        raise EcmError("문서가 편집으로 잠겨 있지 않다 — 편집이 취소됐거나 이미 올라갔다. 고치려면 edit 로 다시 연다", stepped=True)


def save_or_already_closed(path: pathlib.Path, object_id: str) -> tuple[bool, bool]:
    """창의 판을 저장하고 (저장했나, 사람이 이미 닫았나)를 낸다 — 창이 없는데 편집완료 창이 떠 있으면 사람이 먼저 닫은 것이다(디스크의
    판이 올라간다). 창도 편집완료 창도 없으면 저장 손의 ``EcmError`` 그대로, 편집완료 창이 있나를 못 봤으면 두 까닭을 함께 낸다."""
    try:
        return save_window(path), False
    except EcmError as exc:
        try:
            pending = checkin_pending(object_id)
        except EcmError as unseen:
            raise EcmError(f"{exc}. {unseen}", stepped=True) from exc
        if not pending:
            raise
        return False, True


def _released_unchanged(ecm: Ecm, object_id: str, before: str, *, wait: float = UNCHANGED_WAIT) -> bool:
    """고친 것 없이 닫혀 에이전트가 편집완료 창 없이 잠금만 풀었나 — 잠금이 풀리고 판이 그대로면 참. 고친 판이면 편집완료 창이
    뜰 때까지 잠금이 남으니, 잠긴 채 ``wait`` 초가 지나면 거짓이다. 한 번 볼 때 속성 화면을 한 번 읽는다."""
    deadline = time.monotonic() + wait
    while True:
        state = ecm.doc_state(object_id)
        if state.locked is False:
            return state.version == before
        if time.monotonic() >= deadline:
            return False
        time.sleep(POLL)


def checkin_document(ecm: Ecm, path: pathlib.Path, object_id: str, desc: str, *, confirm: str, docs_root=None) -> CheckedIn:
    """미리 본 그대로 올린다 — 확인 열쇠가 지금 판 · 디스크의 그 파일 · 수정 내용과 맞고 창에 저장 안 된 고침이 없을 때만 문서를
    닫고, 에이전트의 편집완료 창에서 늘 다음 판 · 수정 내용으로 올린 뒤 판이 올랐나 본다.

    ``CheckedIn`` 을 낸다 — 고친 것 없이 닫혀 에이전트가 잠금만 풀었으면 앞 판 · 뒤 판이 같다. 열쇠가 다르거나 창에 고침이 남았으면
    아무것도 안 닫고 ``EcmError``. 사람의 다른 문서는 안 닫고, 창이 시한 안에 안 뜨면 남은 문서 이름을 대고 ``EcmError`` 로 멈춘다 —
    그 문서들을 닫은 뒤 다시 부르면 창에서 이어 간다."""
    object_id, desc, path = checkin_inputs(path, object_id, desc, DESC_EMPTY_CHECKIN, docs_root)
    before = ecm.version(object_id)
    if not before:
        raise EcmError(CHECKIN_NO_VERSION)
    if confirm != checkin_token(object_id, before, desc, path, file_stamp(path)):
        raise Stale(CHECKIN_KEY_STALE)
    window, said = _close(path, OFFICE_BY_EXT[path.suffix.lower()], WINDOW_WAIT, require_clean=True)
    if window == "dirty":
        raise Stale(CHECKIN_WINDOW_DIRTY)
    left = said.get("left", -1)
    state = checkin_state_after_close(ecm, object_id, before, window, left)
    got, detail = {}, ""
    if state == CHECKIN_PRESS:
        rc, got, detail = press_checkin(object_id, desc, before)
        state = checkin_state_after_press(ecm, object_id, before, rc, got, window, left)
    if state == CHECKIN_UNCHANGED:
        return CheckedIn(before, before, "")
    if state != CHECKIN_PRESSED:
        raise EcmError(checkin_stop_word(state, left, shown_names(said.get("others") or []), detail), stepped=True)
    after = wait_new_version(ecm, object_id, before)
    new_key, key_why = superseded(ecm, object_id)
    return CheckedIn(before, after, str(got.get("picked", "")), new_key, key_why)


def checkin_state_after_close(ecm: Ecm, object_id: str, before: str, window: str, left: int) -> str:
    """문서 창을 닫은 뒤 올리기가 설 자리를 낸다 — 고친 것 없이 풀렸다(``CHECKIN_UNCHANGED``) · 문서 창도 편집완료 창도 없다
    (``CHECKIN_NO_WINDOW``) · 편집완료 창을 누르러 간다(``CHECKIN_PRESS``). 앱에 남은 문서가 없이 닫혔을 때만 잠금을 다시 읽는다."""
    if window == "closed" and left == 0 and _released_unchanged(ecm, object_id, before):
        return CHECKIN_UNCHANGED
    if window == "not-found" and not checkin_pending(object_id):
        return CHECKIN_NO_WINDOW
    # 같은 앱에 사람의 다른 문서가 남아 앱을 안 껐어도 편집완료 창은 문서를 닫으면 뜰 수 있다 — 멈추지 않고 창을 기다린다
    return CHECKIN_PRESS


def press_checkin(object_id: str, desc: str, before: str) -> tuple[int, dict, str]:
    """편집완료 창 손을 띄워 다음 판 · 수정 내용으로 누르게 하고 (종료 값, 끝 줄 JSON, 출력 또는 오류의 글)을 낸다 — 칸을 못 읽고 나오면
    새 프로세스로 다시 붙는다. 시한을 넘기면 눌렀는지 모르니 다시 누르지 말고 판을 보라는 ``EcmError``."""
    # 창이 다 실리기 전에 붙은 프로세스는 칸을 끝내 못 읽는다(checkin_window.ps1 머리) — 칸을 못 읽고 나오면(아무것도 안 보냈다)
    # 새 프로세스로 다시 붙는다. 창이 뜨기를 기다리는 시한은 첫 판에만 쓴다
    wait = CHECKIN_WAIT
    if desc.startswith(POWERSHELL_DASHES):   # 앞에 빈칸 하나를 두면 값으로 읽는다 — 그 빈칸은 손이 뗀다
        desc = " " + desc
    for _ in range(CHECKIN_ATTACH_TRIES):
        try:
            answer = powershell(CHECKIN_SCRIPT, "-ObjectId", object_id, "-Desc", desc, "-Current", before, "-WaitSeconds", str(int(wait)),
                                timeout=wait + PRESS_SPARE)
        except subprocess.TimeoutExpired:
            raise EcmError(f"편집완료 창 손이 {wait + PRESS_SPARE:.0f} 초 안에 안 끝나 끊었다 — 문서 창은 닫혔고, 올라갔는지는 모른다. 다시 누르지 말고 "
                           f"doc {object_id} 로 판이 {before} 에서 올랐나 본다. 잠시 뒤에도 그대로면 사람이 화면의 편집완료 창을 본다",
                           stepped=True) from None
        got = answer.said
        if not (answer.code == 1 and got.get("found") and not got.get("choices") and not got.get("saved")):
            break
        wait = CHECKIN_REATTACH_WAIT
    return answer.code, got, answer.words


def checkin_state_after_press(ecm: Ecm, object_id: str, before: str, rc: int, got: dict, window: str, left: int) -> str:
    """편집완료 창 손의 끝을 올리기의 상태 하나로 셈한다 — 창이 안 떴으면(종료 2) 잠금을 다시 읽어 고친 것 없이 풀렸나 · 다른 문서가
    남았나 · 아직 잠겼나를 가르고, 그 밖은 저장은 보냈는데 안 닫힘 · 안 누름 · 눌렀음이다."""
    if rc == 2:
        if _released_unchanged(ecm, object_id, before, wait=0):
            return CHECKIN_UNCHANGED
        if window == "closed" and left != 0:
            return CHECKIN_OTHERS_LEFT if left > 0 else CHECKIN_UNCOUNTED
        return CHECKIN_STILL_LOCKED
    if rc != 0 and got.get("saved"):
        return CHECKIN_SAVED_OPEN
    return CHECKIN_NOT_PRESSED if rc != 0 else CHECKIN_PRESSED


def shown_names(others: list) -> str:
    """닫는 손이 댄 남은 문서 이름들을 사람에게 보일 꼴로 — 받은 파일의 꼬리(열쇠 · 계정)를 떼고 잇는다."""
    return " · ".join(AGENT_FILE_SUFFIX.sub("", str(n)) for n in others)


def checkin_stop_word(state: str, left: int, names: str, detail: str) -> str:
    """올리지 못한 상태 하나를 사람에게 할 말로 옮긴다 — 다음 걸음까지. ``names`` 는 같은 앱에 남은 문서 이름(``shown_names``),
    ``detail`` 은 편집완료 창 손이 낸 글이다."""
    if state == CHECKIN_NO_WINDOW:
        return (f"{WINDOW_WAIT:.0f} 초 안에 열린 그 문서도 편집완료 창도 못 찾았다 — 올리지 않았다. 문서가 떠 있으면 그대로 두고 "
                "같은 명령을 다시 부르고, 사람이 이미 올렸으면 doc 으로 판을 본다")
    if state in (CHECKIN_OTHERS_LEFT, CHECKIN_UNCOUNTED):
        what = f"다른 문서 {left} 개가 열려 있어" if state == CHECKIN_OTHERS_LEFT else "남은 문서를 못 세어"
        return (f"닫았는데 {CHECKIN_WAIT:.0f} 초 안에 편집완료 창이 안 떴다. 같은 앱에 {what} 앱을 끄지 않았다"
                f"{f'({names})' if names else ''} — 사람이 그 문서들을 닫은 뒤(또는 앱을 끈 뒤) 같은 명령을 다시 부른다. "
                "고친 것은 저장돼 있다")
    if state == CHECKIN_STILL_LOCKED:
        return (f"{CHECKIN_WAIT:.0f} 초 안에 편집완료 창이 안 떴고 문서는 아직 잠겨 있다 — 오피스가 아직 떠 있으면 사람이 끄고 같은 "
                "명령을 다시 부른다")
    if state == CHECKIN_SAVED_OPEN:
        return "편집완료의 저장은 보냈는데 창이 시한 안에 안 닫혔다 — 다시 누르지 말고 잠시 뒤 doc 으로 판이 올랐나 본다"
    return f"편집완료 창을 누르지 않았다 — 창이 떠 있으면 사람이 「새로운 버전」을 고르고 누른다: {detail}"


def wait_new_version(ecm: Ecm, object_id: str, before: str) -> str:
    """편집완료를 누른 뒤 문서 정보의 최종 버전이 ``before`` 에서 오르기를 기다려 오른 판을 낸다 — 시한 안에 안 오르면 ``EcmError``. 못 읽은
    판(빈 칸 · 다시 읽다 난 오류)은 아직 모르는 것이라 시한까지 다시 읽고, 끝내 못 읽으면 눌렀다는 것과 그 까닭을 댄다. 끊긴 세션은 다시
    읽어도 안 서니 바로 그렇게 멈춘다."""
    after, why, deadline = before, "", time.monotonic() + VERSION_WAIT
    while time.monotonic() < deadline and after in (before, ""):
        time.sleep(VERSION_POLL)
        try:
            after = ecm.version(object_id)
            why = "" if after else "문서 정보의 최종 버전 칸이 비었다"
        except EcmError as exc:
            after, why = "", str(exc)
            if isinstance(exc, (SessionMissing, SessionExpired)):
                break
    if not after:
        raise EcmError(sent_but_unread_word("편집완료를 눌러 저장까지 보냈다", why, f"doc {object_id} 로 판이 {before} 에서 올랐나"), stepped=True)
    if after == before:
        raise EcmError(f"편집완료는 눌렀는데 {VERSION_WAIT:.0f} 초 안에 최종 버전이 {before} 그대로다 — ECM 화면에서 판을 본다", stepped=True)
    return after


def cmd_preview_checkin(args, ecm: Ecm) -> int:
    """올리기 미리 보기와 확인 열쇠를 말한다 — 창에 저장 안 된 고침이 있으면 저장하고, 서버는 안 바꾼다."""
    _print_checkin_plan(prepare_checkin(ecm, pathlib.Path(args.path), args.object_id, args.desc, ai_ok=args.ai_ok))
    return EXIT_OK


def _print_checkin_plan(plan: CheckinPlan) -> None:
    """올리기 미리 보기의 말 — 문서 · 판 · 수정 내용 · 올라갈 판 · 확인 열쇠와 다음 걸음."""
    print(f"올리기 미리 보기 — {plan.name} (id {plan.object_id})")
    print(f"지금 판 {plan.version} → 다음 판(편집완료 창의 지금보다 큰 판 — 지금 판을 덮어쓰지 않는다)")
    print(f"수정 내용: {plan.desc}")
    print("올라갈 판: " + ("사람이 문서 창을 닫았다 — 디스크에 저장된 판" if plan.closed else
                       "창의 그 문서 — 방금 저장했다" if plan.saved else "창의 그 문서 — 이미 저장돼 있다"))
    print(f"확인 열쇠 {plan.token}")
    print(f"다음: 고친 자리를 찍어 사람에게 보이고({capture_command(plan.path)}), 사람이 이대로 올리자고 하면 checkin {plan.object_id} "
          f"{shlex.quote(str(plan.path))} --desc {shlex.quote(plan.desc)} --confirm {plan.token}. 그 사이 문서를 고치거나 저장하면 열쇠가 바뀐다 — "
          f"{CANCEL_NEXT.format(object_id=plan.object_id)}")


def cmd_checkin(args, ecm: Ecm) -> int:
    """미리 본 그대로 올리고 그 끝을 말한다."""
    checked_in_words(checkin_document(ecm, pathlib.Path(args.path), args.object_id, args.desc, confirm=args.confirm), args.object_id)
    return EXIT_OK


def checked_in_words(done: CheckedIn, object_id: str) -> None:
    """올리기의 끝의 말 — 고친 것 없이 풀렸으면 그렇다고, 올랐으면 앞 판 → 뒤 판과 새 판의 열쇠(못 받았으면 그 까닭)."""
    if done.unchanged:
        print(f"고친 것이 없어 올리지 않았다 — 에이전트가 편집완료 창 없이 잠금을 풀었고 판은 {done.version_before} 그대로다")
        return
    print(f"올렸다 — 판 {done.version_before} → {done.version_after} · 고른 판 {done.picked or '?'}. 판이 오르면 문서 열쇠가 바뀐다")
    if done.new_key:
        print(f"새 판의 열쇠: {done.new_key} — 다시 읽기 · 고치기 · 권한 · 링크는 이 열쇠로 부른다(옛 열쇠 {object_id} 는 지난 판을 가리킨다)")
    else:
        print(f"새 판의 열쇠를 못 받았다 — {done.key_why or '지금 판을 묻는 답이 옛 열쇠를 냈다'}. latest {object_id} 로 받는다")
