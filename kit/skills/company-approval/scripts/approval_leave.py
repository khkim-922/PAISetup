"""결재가 끝난 근태 결재에서 휴가를 날 · 종류 · 종일/오전/오후 · 시간 · 쓴 연차 일수로 뽑는다 — 내 휴가와 내가 승인한 휴가를 가르고 취소된 휴가를 빼며, 어느 근태를 휴가로 치나 · 몇 달 앞 결재까지 보나 · 못 푼 결재를 어떻게 알리나가 여기서
정해진다. 결재 앱에 묻기만 한다.

부르는 꼴 — 입구(approval.py)가 ``run(app, args, start)`` 하나를 부른다: app 은 세션을 쥔 ``iams.App``, args 는 입구의 argparse 값(``since`` · ``until`` · ``passed``),
start 는 None. 답은 dict(JSON 하나로 찍힌다). 멈출 때는 ``ep_command.Stop``.

다른 손(읽기 · 쓰기 · 창)을 안 부른다 — 바탕 ``iams`` 와 표 ``approval_table`` 만 읽는다.

짜임 — 손(``leaves``)이 손가락을 엮는다: 결재가 끝난 함 하나(``REACH`` — 내 휴가는 올린 결재의 완료함, 승인한 휴가는 내가 거친 결재의
완료함 — 내가 올린 문서는 뺀다)를 HR(노무) 결재로만 묻고(``asked``) → 근태 업무의 줄마다 세부 거래 하나로 XML 자료를 읽어 휴가 칸으로 풀고(``leave_of``) → 끝난
취소 결재가 같은 사람의 같은 휴가를 지우고(``cancelled``) → 기간에 걸린 것만 낸다. 확정된 휴가만 낸다 — 진행 중인 결재는 반려 · 취소될 수
있고, 올린 결재가 멈춘 것은 일일 보고의 「올리신 결재 · 진행 중」이 든다. 반려 · 취소 함은 휴가가 아니라 안 묻는다.

- 근태 결재는 HR 시스템 연계 문서다 — 본문(``contents``)의 ``DS_HEADER`` 가 신청 · 취소(``REQUEST_TYPE``)를, ``DS_DUTYREQWITH_LIST`` 의 줄이
  날(``DATE_FROM`` · ``DATE_TO``) · 근태 이름(``DUTYCD_DISP``) · 시간 휴가의 때(``ATTEND_TIME`` ~ ``LEAVE_TIME``) · 하루의 앞뒤
  (``ST_END_DISP`` 시작 · 종료) · 쓴 연차 일수(``WORKDAY_COUNT``)를 든다(출처 글 「근태 결재」)
- 함의 줄이 드는 때(``APPR_DT``)는 올린 때가 아니라 결재일이다 — 거슬러 보는 기간과 취소의 차례가 이것을 쓴다
- 칸이 빠진 문서는 지어내지 않는다 — ``unread`` 에 까닭과 함께 서고, 그 답을 읽는 쪽은 쉬는 날을 짐작하지 않는다
"""

from __future__ import annotations

import re
from datetime import date, timedelta

import ep_command
from ep_command import OUT_BYTES

import approval_table as table   # 표(BOXES · INDENT)
import iams        # 바탕 — 결재함의 기간 · 조회 칸 · 문서 세부 거래

HR = "NHR"                        # HR(노무) 시스템 — 근태 결재가 오는 연계 시스템(목록의 LEGACY_ID)
JOBS = {"NH63": "연차휴가", "NH64": "연차휴가 취소", "NH14": "비가동"}   # 근태 업무(LEGACY_JOB_ID) — 연장근로 · 출장은 휴가가 아니다
REACH = {False: "sent-done",       # 내 휴가 — 내가 올린 결재의 완료함
         True: "done"}             # 승인한 휴가(--passed) — 내가 거친 결재의 완료함
DONE = "APPROVED"                  # 끝 함에서 휴가로 세는 결재 상태
CANCEL = "CANCEL"                  # DS_HEADER 의 REQUEST_TYPE — 앞서 낸 휴가를 거두는 결재
CANCEL_JOB = "NH64"                # 취소 업무(JOBS 의 「연차휴가 취소」) — 머리 칸이 빠져도 취소로 가린다
PART = {"시작": "오전", "종료": "오후"}   # 시간 휴가가 하루의 앞(출근부터) · 뒤(퇴근까지) 가운데 어디인가
DAY_HOURS = 8                      # 하루 근무 시간 — 근태 자료의 WORKDAY_COUNT2(쉬는 시간) 가 이보다 짧은 하루짜리는 종일이 아니다
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")   # 근태 자료의 날 꼴 — date.fromisoformat 은 다른 ISO 꼴(20260819 · 2026-W34-3)도 받는다
LOOK_MONTHS = iams.BOX_MONTHS      # 결재일로 거슬러 보는 기간 — 앱이 한 번에 묻는 가장 긴 기간


def asked(app, name: str, lo: date, hi: date) -> list[dict]:
    """함 하나의 HR(노무) 근태 결재 줄 — 앱이 시스템으로 거르고, 업무로 한 번 더 거른다(앱이 안 걸러도 같은 답)."""
    one = {**table.BOXES[name], "legacy": HR}
    return [r for r in iams.box_rows(app, one, (lo, hi)) if r.get("LEGACY_JOB_ID") in JOBS and iams.key_of(r)]


def sets(contents: str) -> dict[str, list[dict]]:
    """XML 자료 → {묶음 이름: [줄마다 {칸: 값}]}. 깨졌으면 빈 사전."""
    root = iams.xml_root(contents)
    if root is None:
        return {}
    return {group.tag: [{cell.tag: (cell.text or "").strip() for cell in row} for row in group] for group in root}


def day_of(text: str | None) -> date | None:
    """근태 자료의 날 — YYYY-MM-DD 만 받는다(잰 꼴). 아니면 None — 글자로 견주면 다른 꼴의 날이 조용히 앞뒤가 뒤바뀐다."""
    if not DAY.fullmatch(text or ""):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def part_of(row: dict) -> str:
    """하루의 어디를 쉬나 — 시간 휴가는 앞뒤 칸(ST_END_DISP)이 가른다. 그 칸이 없는데 하루짜리가 하루 근무 시간보다 짧으면 「일부」(때를
    지어내지 않는다), 아니면 종일."""
    if row.get("ST_END_DISP") in PART:
        return PART[row["ST_END_DISP"]]
    try:
        short = row["DATE_FROM"] == row["DATE_TO"] and float(row.get("WORKDAY_COUNT2") or DAY_HOURS) < DAY_HOURS
    except ValueError:
        short = False
    return "일부" if short else "종일"


def leave_of(got: dict, job: str | None) -> tuple[str, list[dict]] | str:
    """세부 거래의 답과 목록 줄의 업무(``job``) → (신청 · 취소, 휴가 칸들). 취소는 머리의 REQUEST_TYPE 이나 취소 업무가 가른다. 날 칸이 없거나
    꼴이 아니면 까닭 글자."""
    data = sets(got.get("contents") or "")
    head = (data.get("DS_HEADER") or [{}])[0]
    rows = data.get("DS_DUTYREQWITH_LIST") or []
    if not rows or not all(day_of(r.get("DATE_FROM")) and day_of(r.get("DATE_TO")) for r in rows):
        return "근태 자료에 YYYY-MM-DD 꼴의 날 칸(DS_DUTYREQWITH_LIST 의 DATE_FROM · DATE_TO)이 없다"
    out = []
    for r in rows:
        name = r.get("DUTYCD_DISP", "").split("-", 1)[-1]
        one = {"who": r.get("HNAME") or head.get("H_NAME"), "empno": r.get("EMPCD") or head.get("EMP_CD"),
               "from": r["DATE_FROM"], "to": r["DATE_TO"], "kind": name, "part": part_of(r),
               "hours": f"{r['ATTEND_TIME']}~{r['LEAVE_TIME']}" if r.get("ATTEND_TIME") and r.get("LEAVE_TIME") else None,
               "days": r.get("WORKDAY_COUNT") or None}
        out.append({k: v for k, v in one.items() if v or k == "kind"})
    return (CANCEL if head.get("REQUEST_TYPE") == CANCEL or job == CANCEL_JOB else "REQUEST"), out


def same(leave: dict) -> tuple:
    """같은 휴가인가를 가르는 칸 — 취소 결재는 거두는 휴가의 칸을 그대로 든다. 승인한 휴가는 사람이 여럿이라 사람(사번)도 든다."""
    return leave.get("empno"), leave["from"], leave["to"], leave["kind"], leave.get("hours")


def cancelled(leaves: list[dict], cancels: list[dict]) -> tuple[list[dict], list[dict]]:
    """끝난 취소는 같은 휴가를 지운다. 취소 하나는 휴가 하나만 거둔다 — 같은 날 다시 낸 휴가(취소보다 뒤에 결재가 끝난 것)는 남는다.
    내는 것 — (남은 휴가, 꼭 같은 휴가를 못 찾았는데 그 사람의 남은 휴가와 날이 겹치는 취소). 뒤의 것은 일부만 거둔 취소일 수 있어 지우지도
    숨기지도 않는다."""
    kept, loose = sorted(leaves, key=lambda x: x["approved"]), []
    for c in sorted(cancels, key=lambda x: x["approved"]):
        hit = next((x for x in kept if same(x) == same(c) and x["approved"] <= c["approved"]), None)
        if hit is not None:
            kept.remove(hit)
        else:
            loose.append(c)
    return kept, [c for c in loose if any(x.get("empno") == c.get("empno") and x["approved"] <= c["approved"]
                                          and day_of(x["from"]) <= day_of(c["to"]) and day_of(c["from"]) <= day_of(x["to"]) for x in kept)]


def leaves(app, args) -> dict:
    """leaves — 그날(기본 오늘)부터 그날까지(기본 끝 없음) 걸린 휴가. 함 둘 → 문서마다 세부 하나 → 취소 맞추기 → 기간에 걸린 것."""
    today = date.today()
    since = ep_command.date_of(args.since, "--since 는") if args.since else today
    until = ep_command.date_of(args.until, "--until 은") if getattr(args, "until", None) else None
    passed = bool(getattr(args, "passed", False))
    lo = iams.months_after(today, -LOOK_MONTHS) + timedelta(days=1)
    found, cancels, unread = [], [], []
    # 승인한 휴가에서 내가 올린 문서는 뺀다 — 직책자 계정의 결재완료 함에는 본인 근태 결재도 섞인다. 문서 ID 로만 맞춘다(차수 칸은 함마다 다르다)
    mine = {r.get("APPR_DOC_ID") for r in asked(app, REACH[False], lo, today)} if passed else set()
    for row in asked(app, REACH[passed], lo, today):
        if row.get("RESULT_STATUS") != DONE or row.get("APPR_DOC_ID") in mine:
            continue
        ident = iams.key_of(row)
        got = leave_of(iams.details(app, row), row.get("LEGACY_JOB_ID"))
        if isinstance(got, str):
            unread.append({"id": ident, "subject": row.get("SUBJECT"), "why": got})
            continue
        kind, rows = got
        for one in rows:
            one.update({"id": ident, "approved": row.get("APPR_DT") or ""})
            (cancels if kind == CANCEL else found).append(one)
    left, loose = cancelled(found, cancels)
    kept = [x for x in left if day_of(x["to"]) >= since and (until is None or day_of(x["from"]) <= until)]
    kept.sort(key=lambda x: (x["from"], x.get("who") or "", x.get("hours") or ""))
    whose = "남이 올려 내가 거친" if passed else "내가 올린"
    out = {"since": since.isoformat(), "looked": f"{whose} HR(노무) 근태 결재 — 결재가 끝난 것, 결재일이 {lo.isoformat()} ~ {today.isoformat()} 인 것",
           "count": len(kept)}
    if until:
        out["until"] = until.isoformat()
    if since < lo:
        out["word"] = f"{lo.isoformat()} 앞에 끝난 결재는 안 봤다 — 결재가 그 앞에 끝난 휴가는 이 답에 없다"
    if unread:
        out["unread"] = unread
        out["unread_word"] = f"근태 결재 {len(unread)} 건을 못 풀었다 — 그 결재의 휴가는 이 답에 없다. 쉬는 날을 짐작하지 않는다"
    if loose:
        out["cancels_unmatched"] = loose
        out["cancels_unmatched_word"] = (f"휴가와 날이 겹치지만 칸이 꼭 같지는 않은 취소 {len(loose)} 건 — 휴가의 일부만 거뒀을 수 있어 그 휴가를 "
                                         "안 지웠다. 그 취소 결재를 read 로 열어 보고 말한다")
    start = max(0, getattr(args, "start", 0) or 0)
    again = " ".join(["leaves", *(["--passed"] if passed else []), f"--since {since.isoformat()}", *([f"--until {until.isoformat()}"] if until else [])])
    return ep_command.fit_rows(out, "leaves", kept, start, max(0, len(kept) - start), lambda end: f"다음: {again} --from {end} 로 이어 본다",
                               OUT_BYTES, indent=table.INDENT)


def run(app, args, start) -> dict:
    """명령 하나 — leaves 의 손에 넘긴다."""
    return leaves(app, args)
