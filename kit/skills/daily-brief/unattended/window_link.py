"""사람 없는 실행이 보고 창과 닿는 길이다 — 창이 열려 있나 보고, 창에서 누르신 「일정에 넣기」를 거두게 하고, 보고 글을 메일 한 장으로 짓게 하고, 대화에서 바꾼 보고 시각을 열린 창에 알리며, 창이 안 열려 있으면 조용히 넘어간다. 누름을 실제로 거두는
것과 메일 한 장의 짜임은 `scripts/` 의 창 손이 든다.

    if edge_listening(): …                               # 로그인 Edge 의 디버깅 포트가 받나 — 안 받으면 열린 보고 창도 없다
    sheet, why = sheet_of(folder, brief, date, slot)     # 보고 글 한 장 → 메일 한 장(JSON 바이트)
    line = window_presses(folder)                        # 「일정에 넣기」 누름을 거둔다 — 창 곁의 손이 없을 때의 뒷받침
    said = tell_window(folder)                           # 대화에서 시각표를 바꾼 뒤 열린 창에 알린다 — 대화 줄 끝에 붙일 「 · …」 구절

창에서 고르신 것을 어떻게 받나는 `references/DESIGN-unattended.md` 「보고 창에서 고르신 것을 받는다」가 든다.
"""

from __future__ import annotations

import pathlib
import subprocess

import edge as E
import proc_base as P
import state as V
import unattended_const as C
from brief_const import ROUND_HEAD
from cli import end_line


def edge_listening() -> bool:
    """이 PC 의 로그인 Edge 디버깅 포트(`edge.port`)가 받나 — 안 받으면 보고 창을 묻는 손을 안 띄운다(판마다 프로세스 하나를 아낀다)."""
    return E.listening(C.EDGE_PROBE_S)


def sheet_of(folder: pathlib.Path, brief: pathlib.Path, date: str, slot: str) -> tuple[bytes, str]:
    """보고 글 한 장 → 메일 한 장. `date` 는 그 칸이 든 날 — 제목이 댄다. 내는 것 — (JSON 바이트, "") 나 (b"", 까닭)."""
    try:
        done = P.run_python(C.WINDOW_SCRIPT, ["--dir", str(folder), "--sheet", brief.name, "--slot", f"{date} {slot}"], C.AWAY_SHEET_TIMEOUT_S)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return b"", f"보고 창 손이 메일 한 장을 못 지었습니다({type(exc).__name__})"
    if done.returncode != 0:
        said = end_line(done.stdout.decode("utf-8", "replace"))
        return b"", f"보고 창 손이 메일 한 장을 못 지었습니다({said[:120] if said else f'종료 {done.returncode}'})"
    return done.stdout, ""


def window_presses(folder: pathlib.Path) -> str:
    """보고 창에서 누르신 「일정에 넣기」를 거둔다 — 창 곁의 손이 없을 때의 뒷받침이다(그 손이 먼저 넣은 누름은 그 손의 기록으로 지나간다). 보고를 안
    걸었어도 판마다 한다 — 대화에서 청한 보고의 창도 누름을 받는다. 내는 것 — 판 끝에 찍을 한 줄."""
    if not edge_listening():
        return ""
    # 넣는 손은 끝 안에서 빌려 다시 넣기까지만 시작한다 — 끝을 넘을 수 있는 것은 쓴다고 적기가 잠금을 기다림(돌려주는 문 한 번)과 끝 뒤의 놓기 한 번이다
    try:
        done = P.run_python(C.TICKS_SCRIPT, ["--dir", str(folder), "--presses", "--within", str(C.BRIEF_PRESSES_WITHIN_S)],
                            C.BRIEF_PRESSES_TIMEOUT_S + C.LEND_CALL_S + C.GIVE_BACK_TIMEOUT_S)
    except (subprocess.TimeoutExpired, OSError):
        return ""
    said = end_line(done.stdout.decode("utf-8", "replace"))
    return f"[보고 창 — {said}]" if said.startswith(ROUND_HEAD) else ""       # 거둔 수가 있는 끝 줄만


def tell_window(folder: pathlib.Path) -> str:
    """대화에서 시각표를 바꾼 뒤 열린 보고 창에 바로 알린다. 내는 것 — 알렸으면 대화 줄 끝에 붙일 구절, 창이 없거나 못 닿으면 ""(다음 시계 판이나
    거두기가 알린다)."""
    if not edge_listening():
        return ""
    said = V.sync(folder)
    return f" · {said}" if said else ""
