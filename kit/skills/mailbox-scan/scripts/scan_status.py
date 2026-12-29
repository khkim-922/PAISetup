"""마지막 스캔 판이 언제 돌아 어떻게 끝났나를 한 줄로 보이고, 일일 보고의 시계에는 같은 것을 사내 세션이 살아 있었나까지 JSON 한 줄로 낸다 — 멈춘 까닭 · 덜 본 자리 · 최근 판들의 값까지 보이는 것은 `reader` 의 status 다.

    cmd_status(args)   # 종료 값은 늘 0

`status --json` 의 JSON 한 줄은 다른 프로그램이 읽는다 — 칸의 이름과 뜻은 `references/DESIGN.md` 「status --json · run --wait」 표가 든다.
"""

from __future__ import annotations

import json

import scan_const as C
import scan_store as st
import scan_time as tm
import scan_words as SW

EXIT_OK = 0


def cmd_status(args) -> int:
    """마지막 판을 보인다 — `--json` 이면 사람의 줄 대신 프로그램이 읽는 한 줄을 낸다(`status_json`)."""
    if args.json:
        return status_json()
    state, unread_said = read_state()
    for line in last_run_lines(state, unread_said):
        print(line)
    return EXIT_OK


def status_json() -> int:
    """스캔 자리 · 마지막 판을 프로그램이 읽는 JSON 한 줄로 낸다(`status --json`) — 지금 모습만 읽는다. 종료 값은
    늘 0 — 모르는 칸은 null 이다."""
    state, _ = read_state()
    print(json.dumps(status_record(state), ensure_ascii=False))
    return EXIT_OK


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
    """지금 모습 — (읽은 것 · 없으면 None, 못 읽었거나 깨졌으면 그 말)."""
    try:
        state, broken = st.load_state(st.scan_dir())
        return state, f"[스캔 — ⚠ {broken} · 지금 모습을 못 보였다. 다음: scan.py run --now 로 한 판을 돌리면 메일함에서 다시 짓는다]" if broken else ""
    except st.Unreadable as exc:
        return None, f"[스캔 — ⚠ {exc} · 지금 모습을 못 보였다. 다시 물으면 읽는다]"


def last_run_lines(state: dict[str, object] | None, unread_said: str) -> list[str]:
    """마지막 판의 줄 — 판의 때 · 갈래 · 끝, 판이 없으면 못 읽은 말이나 「스캔한 적이 없다」."""
    last = (state or {}).get("last_run")
    if last:
        return [f"[스캔 — 마지막 판: {tm.seoul(tm.parse(last.get('started')))} · {SW.MODE_WORDS.get(last.get('mode'), '')} · "
                f"{SW.OUTCOME_WORDS.get(last.get('outcome'), last.get('outcome'))}]"]
    return [unread_said or "[스캔 — 스캔한 적이 없다: 스캔 파일이 없다]"]
