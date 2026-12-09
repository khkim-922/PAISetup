"""켜기 · 보기 · 끄기 — `scan.py register · status · unregister` 의 손. 스캔 예약(`scan_task.TASK_NAME`)은 사용자가 켤 때만 선다 —
켜지 않은 PC 의 메일함은 일일 보고의 시계가 보고 시각에 청한 판과 대화의 판에서만 읽는다. 판의 코드는 안 부른다.

    cmd_register(args) · cmd_status(args) · cmd_unregister(args)   # 종료 값 — 0 됐다 · 1 멈췄다(끝 줄이 다음 걸음을 말한다)

`status --json` 의 JSON 한 줄은 다른 프로그램이 읽는다 — 칸의 이름과 뜻은 `references/DESIGN.md` 「status --json · run --wait」 표가 든다.
"""

from __future__ import annotations

import json

import scan_const as C
import scan_hand as H
import scan_store as st
import scan_time as tm
import scan_words as SW
import scan_task as T
import task_base as TB
from task_base import shown

EXIT_OK, EXIT_STOPPED = 0, 1
STOPS_ON_LOST = ("스스로 로그인하지 않는다 — 사내 세션이 끊기면 멈추고, 멈춘 것은 아침 보고의 첫 줄 · reader.py status · scan.py status 에 "
                 "보인다. 세션이 다시 서면(다른 회사 손이 세션을 받거나 아침 보고가 보고 시각에 다시 로그인하면) 다음 판부터 잇는다. "
                 "끄려면 scan.py unregister")


def cmd_register(args) -> int:
    """스캔 예약을 켠다 — 손을 찾아 켠 예약의 정의(`scan_task.task_xml`)를 짓고 건다. 이미 걸린 예약은 이 설정으로 바꿔 건다(예약은 하나다)."""
    try:
        hand = H.find_hand(args.hand)
    except H.HandMissing as exc:
        print(f"[예약 — 걸지 않았다: {exc}. 다음: {C.NEXT_HAND_MISSING}]")
        return EXIT_STOPPED
    path = st.scan_dir(make=True) / C.TASK_XML_FILE
    TB.write_xml(path, T.task_xml(every=args.every, full_every=args.full_every, hand=hand, scan_py=C.SCAN_PY))
    done = TB.ask(TB.register_command(T.TASK_NAME, path))
    if done.code != 0:
        print(f"[예약 — 작업 스케줄러가 거절했다: {(done.out + done.err).strip()[-400:]}]")
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_NAME} 을 걸었다: {args.every}분마다 새 메일 · 메일함 전체는 {args.full_every}분마다. {STOPS_ON_LOST}]")
    return EXIT_OK


# ── 보기 · 끄기 ──────────────────────────────────────────────────────────────────

def cmd_status(args) -> int:
    """걸린 예약 · 마지막 판을 보인다 — 작업 스케줄러에 묻고(`--dry-run` 이면 안 묻는다) 지금 모습을 읽은 뒤 그 줄들을 찍는다.
    `--json` 이면 사람의 줄 대신 프로그램이 읽는 한 줄을 낸다(`status_json`)."""
    if args.json:
        return status_json(args)
    done, d = asked_task(args.dry_run)
    for line in task_lines(done, d):
        print(line)
    state, unread_said = read_state()
    for line in last_run_lines(state, unread_said):
        print(line)
    return EXIT_OK


def status_json(args) -> int:
    """스캔 자리 · 마지막 판을 프로그램이 읽는 JSON 한 줄로 낸다(`status --json`) — 지금 모습만 읽는다(작업 스케줄러에 안 묻는다). 종료 값은
    늘 0 — 모르는 칸은 null 이다."""
    state, _ = read_state()
    print(json.dumps(status_record(state), ensure_ascii=False))
    return EXIT_OK


def asked_task(dry_run: bool) -> tuple[TB.Answer | None, dict[str, str] | None]:
    """작업 스케줄러에 걸린 작업을 묻는다 — (답 · 안 물었으면 None, 걸렸으면 그 정의 · 아니면 None)."""
    done = None if dry_run else TB.ask(TB.query_command(T.TASK_NAME))
    return done, TB.read_definition(done.out.strip()) if done is not None and done.code == 0 else None


def status_record(state: dict[str, object] | None) -> dict[str, object]:
    """`status --json` 의 한 장 — 꼴 번호 · 사용자 폴더 · 스캔 자리 · 마지막 판."""
    return {"format": C.STATUS_FORMAT, "home": str(st.home()), "folder": str(st.scan_dir()), "last_run": last_run_record(state)}


def last_run_record(state: dict[str, object] | None) -> dict[str, object] | None:
    """마지막 판의 칸 — 시작 · 끝(UTC ISO 8601) · 끝 낱말 · 그 판의 사내 세션 답(`RUN_SESSION_ANSWER`). 판이 없거나 지금 모습을 못 읽었으면
    None."""
    last = (state or {}).get("last_run")
    if not last:
        return None
    return {"started": last.get("started"), "ended": last.get("ended"), "outcome": last.get("outcome"),
            "session": C.RUN_SESSION_ANSWER.get(last.get("outcome"))}


def read_state() -> tuple[dict[str, object] | None, str]:
    """지금 모습 — (읽은 것 · 없으면 None, 못 읽었으면 그 말)."""
    try:
        state, _ = st.load_state(st.scan_dir())
        return state, ""
    except st.Unreadable as exc:
        return None, f"  ⚠ {exc} — 지금 모습을 못 보였다. 다시 물으면 읽는다"


def task_lines(done: TB.Answer | None, d: dict[str, str] | None) -> list[str]:
    """걸린 작업의 줄 — 안 물었으면(`done` 이 None) 물을 명령, 없거나 못 읽었으면 그 답, 걸렸으면 정의(`d`)의 간격 · 켜짐 · 부르는 것."""
    if done is None:
        return [f"[예약 — 묻지 않고 보이기만 한다. 물으면: {shown(TB.query_command(T.TASK_NAME))}]"]
    if d is None:
        return ["[예약 — 스캔 예약은 없다 · 메일함은 보고 시각과 대화에서 읽는다. 몇 분마다 읽게 하려면: scan.py register]"]
    return [f"[예약 — 사용자가 켠 스캔 예약({T.TASK_NAME} · 간격 {d['interval']} · 켜짐 {d['enabled']}). {STOPS_ON_LOST}]",
            f"  부르는 것: {d['command']} {d['arguments']}"]


def last_run_lines(state: dict[str, object] | None, unread_said: str) -> list[str]:
    """마지막 판의 줄 — 판의 때 · 갈래 · 끝, 판이 없으면 못 읽은 말이나 「스캔한 적이 없다」."""
    last = (state or {}).get("last_run")
    if last:
        return [f"  마지막 판: {tm.seoul(tm.parse(last.get('started')))} · {SW.MODE_WORDS.get(last.get('mode'), '')} · "
                f"{SW.OUTCOME_WORDS.get(last.get('outcome'), last.get('outcome'))}"]
    return [unread_said or "  스캔한 적이 없다 — 스캔 파일이 없다"]


def cmd_unregister(args) -> int:
    """걸린 스캔 예약을 지운다 — 쌓인 스캔 파일은 그대로다. 정한 시각의 보고는 일일 보고의 시계가 들어 여기서 안 내린다."""
    if args.dry_run:
        print(f"[예약 — 끄지 않고 보이기만 한다. 끄면: {shown(TB.delete_command(T.TASK_NAME))}]")
        return EXIT_OK
    done = TB.ask(TB.delete_command(T.TASK_NAME))
    if done.code != 0:
        print(f"[예약 — 못 껐다(걸린 작업이 없을 수 있다): {(done.out + done.err).strip()[-300:]}]")
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_NAME} 을 껐다. 쌓인 스캔 파일은 그대로다]")
    return EXIT_OK
