"""편집으로 연 창에서 문서를 고치고 저장한다 — 바꿀 것 한 벌(``Changes``)을 받아 고친 것 하나하나와 저장됐나를 낸다.

고치는 일은 형제 스킬 drm-office-read 의 입히는 손이 한다. 고치다 만 창은 저장하지 않고, 창이 어떤 상태로 남았나를 멈춘 말에 싣는다."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

from ecm_base import (AlreadyIn, ArgsError, CHANGE_DONE, CHANGE_NOT_FOUND, CHANGE_REFUSED, CHANGE_SCRIPT, CHANGE_STOPPED, CHANGE_TIMEOUT,
    CHECK_ONLY_FLAG, CHECK_TIMEOUT, EcmError, HandAnswer, OFFICE_BY_EXT, PUT_BACK_WINDOW, RebuildStopped, WINDOW_WAIT, powershell)


@dataclass(frozen=True)
class Changes:
    """편집 패스의 바꿀 것 — 한 부름에 묶는다. ``replace`` 는 (옛 조각, 새 조각) 들, ``insert`` 는 옮길 평문 파일들,
    ``after`` 는 파워포인트 장 · 엑셀 시트 번호(그 뒤에 넣는다 · None 이면 끝), ``rebuild`` 는 열린 문서의 내용을 통째로 갈아 끼울
    평문 파일 하나다(홀로만 준다 — 그 파일이 문서 전체다). ``drop_pivots`` 는 엑셀을 통째로 갈아 끼울 때 피벗을 잃어도 된다는 사람의
    답이다. ``sheets`` 는 엑셀의 이름이 같은 시트들의 내용만 갈아 끼울 평문 통합 문서 하나다(홀로만 준다 — 피벗은 남아 원본을 다시
    건다). ``drop_design`` 은 엑셀을 통째로 · 시트째 갈아 끼울 때 사람이 꾸민 차트 · 표 · 그림 · 도형 · 메모 · 입력 규칙 · 조건부
    서식을 잃어도 된다는 사람의 답이다. ``json_ops`` 는 ``--ops`` 의 JSON 개체 — 입히는 손의 ops 열쇠(바꿀 것) → 그 값 그대로다(행 더하기 · 칸 쓰기 · 장 짜임 따위 ·
    ``TABLE_OPS``). 위의 칸이 드는 열쇠는 안 든다. 무엇을 받나는 ``EDIT_CHANGES`` 표가 든다."""
    replace: tuple[tuple[str, str], ...] = ()
    insert: tuple[pathlib.Path, ...] = ()
    after: int | None = None
    rebuild: pathlib.Path | None = None
    drop_pivots: bool = False
    sheets: pathlib.Path | None = None
    json_ops: dict | None = None
    drop_design: bool = False

    def empty(self) -> bool:
        """고칠 조각도 넣을 파일도 갈아 끼울 파일도 --ops 의 바꿀 것도 없나."""
        return not self.replace and not self.insert and self.rebuild is None and self.sheets is None and not self.json_ops

    def swap_flag(self) -> str:
        """갈아 끼우는 판이면 그 깃발(``--rebuild-from`` · ``--sheets-from``), 아니면 빈 글자 — 멈춘 판의 말 · 다시 부르는 길이 이것으로 갈린다."""
        return "--rebuild-from" if self.rebuild is not None else "--sheets-from" if self.sheets is not None else ""

    def all_in(self, already) -> bool:
        """입히는 손이 이미 들었다고 댄 것(``AlreadyIn.already``)이 이 바꿀 것을 다 덮나 — 조각 · 넣을 파일은 하나하나, --ops 의 바꿀 것은
        목록 값(칸 · 장 갈기)이면 항목 수만큼 이미 든 줄이 있어야 하고(손은 반만 든 판도 든 것만 댄다), 개체 값이면 이미 든 줄 하나로 덮는다
        (그 손은 다 들었을 때만 「이미 들었다」를 낸다). 갈아 끼우기는 안 덮는다."""
        ops = self.ops()
        pieces = {(a.get("old"), a.get("new")) for a in already if a.get("op") == "replace"}
        files = {a.get("file") for a in already if a.get("op") == "insert"}

        def covered(op: str, value) -> bool:
            rows = [a for a in already if a.get("op") == op]
            return len(rows) >= len(value) if isinstance(value, list) else bool(rows)
        return (self.rebuild is None and self.sheets is None and all((r["old"], r["new"]) in pieces for r in ops["replace"])
                and all(f in files for f in ops["insert"]) and all(covered(op, v) for op, v in (self.json_ops or {}).items()))

    def ops(self) -> dict:
        """입히는 손(drm-office-read 의 ``change_doc.ps1``)이 받는 ops — 파일은 전체 경로로, --ops 의 바꿀 것은 그대로 얹는다."""
        def full(file):
            return str(pathlib.Path(file).resolve()) if file is not None else None
        return {"replace": [{"old": old.strip(), "new": new} for old, new in self.replace], "insert": [full(f) for f in self.insert],
                "after": self.after, "rebuild": full(self.rebuild), "drop_pivots": self.drop_pivots, "sheets": full(self.sheets),
                "drop_design": self.drop_design, **(self.json_ops or {})}


@dataclass(frozen=True)
class Changed:
    """열린 문서를 고친 한 판의 결과 — 고친 것들과 이 판에 저장했나."""
    applied: tuple[dict, ...]   # 고친 것 — {"op", "where", …}
    saved: bool                  # 이 판에 저장했나(고친 것이 없고 창의 판이 이미 저장돼 있으면 거짓)


def _put_back(changes: Changes, *args: str, timeout: float) -> HandAnswer:
    """입히는 손 한 판 — 바꿀 것을 ops 파일로 임시 폴더에 써서 넘기고(끝나면 지운다), 나머지 인자를 그대로 붙인다. 시한을 넘기면
    ``subprocess.TimeoutExpired`` 가 그대로 올라간다."""
    work = pathlib.Path(tempfile.mkdtemp(prefix="ecm-change-"))
    try:
        ops = work / "ops.json"
        ops.write_text(json.dumps(changes.ops(), ensure_ascii=False), encoding="utf-8")
        return powershell(CHANGE_SCRIPT, "-Ops", str(ops), *args, timeout=timeout)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check_changes(changes: Changes, app: str) -> None:
    """바꿀 것을 문서 없이 가린다(잠그기 전에 부른다) — 그 앱이 받는 바꿀 것인가 · 조각 · 평문 파일의 꼴은 입히는 손이 가린다
    (``-CheckOnly``). 못 할 까닭이 있으면 ``ArgsError``, 손이 못 가렸으면 ``EcmError``. 문서 안에서 조각이 몇 번 나오나는 열린 창에서만
    셀 수 있어 고치는 판이 다시 가린다."""
    try:
        answer = _put_back(changes, CHECK_ONLY_FLAG, "-App", app, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise EcmError(f"입히는 손이 {CHECK_TIMEOUT:.0f} 초 안에 바꿀 것을 못 가렸다 — 잠그지 않았다. PowerShell 이 늦게 뜨는 판이면 다시 부른다", stepped=True) from None
    if answer.code == CHANGE_REFUSED:
        raise ArgsError(answer.said.get("why") or "못 할 바꿀 것이다")
    if answer.code != CHANGE_DONE:
        raise EcmError(f"입히는 손이 바꿀 것을 못 가렸다(종료 {answer.code}): {answer.words}")


def change_document(path: pathlib.Path, app: str, changes: Changes, *, wait: float = WINDOW_WAIT) -> Changed:
    """편집으로 열린 그 문서를 창 안에서 고치고 저장한다(창은 남긴다) — 입히는 손을 기다림 판으로 부른다(에이전트가 창을 띄우는
    중이다). 바꿀 것이 비면 저장 안 된 고침이 있을 때만 저장한다.

    못 할 까닭이 있으면 아무것도 안 고치고 ``EcmError`` — 바꿀 것의 꼴이면(손이 문서를 찾기 전에 가렸다) ``ArgsError``, 그 밖은 조각이
    0 번 · 여러 번 · 수식 칸 · 넣을 자리 밖 · 읽기 전용 · 구조 · 보호로 잠긴 문서 · 그 문서가 안 떴다. 고치다 멈추면 고친 것까지 대고
    ``EcmError``(갈아 끼우기는 ``RebuildStopped``) — 그 판은 저장하지 않아 창에만 남는다. 말은 어디까지 갔나와 창의 문서를 손대지
    않았나 · 옛 판으로 되돌렸나 · 섞인 채인가를 댄다(``stopped_word``)."""
    try:
        answer = _put_back(changes, "-Path", str(path), "-App", app, "-WaitSeconds", str(int(wait)), timeout=wait + CHANGE_TIMEOUT)
    except subprocess.TimeoutExpired:
        cut = f"고치는 손이 {wait + CHANGE_TIMEOUT:.0f} 초 안에 안 끝나 끊었다"
        if not changes.swap_flag() and not changes.json_ops:   # 조각 · 끼워 넣기는 다시 부르면 이미 든 것을 손이 가린다(「이미 들었다」)
            raise EcmError(f"{cut} — 어디까지 고쳤는지 모른다. 저장하지 않았다 — 같은 바꿀 것으로 다시 부르면 이미 든 것은 손이 「이미 "
                           "들었다」로 가리고 남은 것을 이른다", stepped=True) from None
        # 시한에 끊긴 손은 결과 줄을 못 낸다 — 섞인 판으로 본다. --ops 의 바꿀 것은 반쯤 든 것(넣다 만 행 · 시험 값)을 다시 부름이 못
        # 알아볼 수 있어 같은 바꿀 것을 다시 부르라고 하지 않는다
        if not changes.swap_flag():
            cut += " — 반쯤 든 것(넣다 만 행 · 시험 값 따위)은 같은 바꿀 것을 다시 불러도 손이 못 알아볼 수 있어, 창을 찍어 보고 가른다"
        said = {"why": cut, "state": {"reached": "어디까지 갔는지 모른다", "window": PUT_BACK_WINDOW["touched"]}}
        if changes.swap_flag():
            raise RebuildStopped(stopped_word(said, "", swap=True)) from None
        raise EcmError(stopped_word(said, "", swap=False), stepped=True) from None
    return changed_of(answer, changes, wait)


def changed_of(answer: HandAnswer, changes: Changes, wait: float) -> Changed:
    """입히는 손의 끝 → ``Changed`` — 종료 값 · 결과 줄(``putback.json`` 의 표)로 갈래를 가르고, 못 고친 갈래는 그 말로 올린다(뜻은
    ``change_document`` 머리)."""
    got = answer.said
    applied = tuple(got.get("applied") or ())
    if answer.code == CHANGE_DONE:
        return Changed(applied, bool(got.get("saved")))
    if answer.code == CHANGE_NOT_FOUND:
        raise EcmError(f"{wait:.0f} 초 안에 열린 그 문서를 못 찾았다 — 아무것도 안 고쳤다. 문서가 닫혔으면 edit 로 다시 연다", stepped=True)
    if answer.code == CHANGE_REFUSED:
        if got.get("already"):   # 앞 부름(시한에 끊긴 판 따위)이 이미 고친 창이다 — 손의 까닭이 「아무것도 안 고쳤다」를 든다 · 부르는 쪽이 다음 걸음을 붙인다
            raise AlreadyIn(got.get("why") or "이미 들었다 — 아무것도 안 고쳤다", already=tuple(got["already"]))
        refused = EcmError if got.get("found") else ArgsError   # 문서를 찾기 전에 가린 까닭은 바꿀 것의 꼴이다
        raise refused(f"{got.get('why') or '못 고칠 까닭이 있다'} — 아무것도 안 고쳤다")
    if changes.swap_flag():
        raise RebuildStopped(stopped_word(got, answer.words, swap=True))
    if answer.code != CHANGE_STOPPED:   # 결과 줄 없이 죽었다(잡히지 않은 오류) — 어디까지 갔나를 손이 안 댔다
        raise EcmError(f"입히는 손이 결과 줄 없이 끝났다(종료 {answer.code}) — 창의 문서를 고쳤는지 모른다: {answer.words or '출력 없음'}")
    stopped = EcmError(stopped_word(got, answer.words, swap=False), stepped=True)
    stopped.unsaved = (got.get("state") or {}).get("window") == PUT_BACK_WINDOW["rebuilt"]   # 다시 고칠 조각이 없다 — change_failed_word
    raise stopped


# 고치다 멈춘 창의 상태 → 사람 말. 낱말은 입히는 손이 결과 줄의 state.window 에 싣는 것(PUT_BACK_WINDOW — 그 스킬의 값 파일)이다 —
# 손은 바꿀 것마다 문서를 건드리기 전에 그 칸을 세운다. {0} 고친 것
STOPPED_WINDOW_MIXED = ("창의 문서는 고치다 만 채 떠 있다(고친 것: {0}) — preview-checkin 을 부르지 않는다(그 판을 저장한다). 사람이 "
                        "창에서 되돌리거나 cancel-edit 로 버린다")
# 저장만 진 창 — 올리기 미리 보기가 그 판을 저장하니, 저장할지는 사람이 먼저 고른다
STOPPED_WINDOW_UNSAVED = ("창의 문서는 다 고친 채 저장만 못 했다(고친 것: {0}) — preview-checkin 을 바로 부르지 않는다(그 판을 저장한다). "
                          "사람에게 알리고 그 판을 어떻게 할지 묻는다: 올리자고 하면 preview-checkin, 버리자고 하면 cancel-edit")
STOPPED_WINDOW_WORD = {
    PUT_BACK_WINDOW["untouched"]: "창의 문서는 손대지 않았다",
    PUT_BACK_WINDOW["touched"]: STOPPED_WINDOW_MIXED,
    PUT_BACK_WINDOW["restored"]: "창의 문서도 옛 판으로 되돌렸다",
    PUT_BACK_WINDOW["rebuilt"]: STOPPED_WINDOW_UNSAVED,
}


def stopped_word(got: dict, raw: str, *, swap: bool) -> str:
    """고치다 멈춘 상태를 사람 말로 — 고치는 손이 낸 ``state``(어디까지 갔나의 글 · 창의 상태)와 ``applied`` 에서 짓는다. 모르는 상태는
    섞인 판으로 본다(안전한 쪽). ``raw`` 는 손의 끝 줄이 없을 때 대신 댈 출력, ``swap`` 은 갈아 끼우기(--rebuild-from · --sheets-from)의
    판인가다. 손은 멈추면 저장하지 않는다 — 디스크의 받은 파일은 늘 옛 판이다."""
    state = got.get("state") or {}
    whole = swap and state.get("window") == PUT_BACK_WINDOW["rebuilt"]   # 갈아 끼우는 손은 이 창 상태를 세운 뒤에야 고친 것의 줄을 싣는다
    done = ("; ".join(f"{a.get('where')} {a.get('op')}" for a in got.get("applied") or ())
            or ("새 파일의 내용 다" if whole else "어디까지인지 손이 안 댔다"))
    window = STOPPED_WINDOW_WORD.get(state.get("window"), STOPPED_WINDOW_MIXED).format(done)
    return (f"{got.get('why') or raw} — {'갈아 끼우다' if swap else '고치다'} 멈췄다({state.get('reached') or '손대기 전'}). 저장하지 "
            f"않았다 — 디스크의 받은 파일은 옛 판 그대로이고, {window}")


def save_window(path: pathlib.Path) -> bool:
    """편집으로 열린 그 문서 창의 저장 안 된 고침만 저장한다 — 저장했으면 참. 고치는 손을 바꿀 것 없이 한 판 돌린다(그 손은 바꿀 것이
    비면 저장만 한다). 문서가 안 떴으면 ``EcmError``."""
    return change_document(path, OFFICE_BY_EXT[path.suffix.lower()], Changes()).saved
