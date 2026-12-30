"""점검을 지난 회의록을 메일 본문(HTML)으로 그린다 — 머리의 AI 표시, 결정 · 할 일 표 · 안 정해진 것 · 고쳐 읽은 것 · 못 알아들은 곳의 차례와 모양, 「담당 미정」 · 「기한 미정」의 말이 여기서 정해진다. 전사 원문은 받지도 싣지도 않는다."""

from __future__ import annotations

import datetime as dt
from html import escape

from meeting_find import WEEKDAYS
from minutes_board import clock

NOTICE = "AI 가 회의 전사로 지은 회의록입니다 — 고칠 곳은 답장으로 알려 주세요"
NONE_SAID = "이 회의에서 나온 것이 없습니다."
FONT = "font-family:'Malgun Gothic','맑은 고딕',sans-serif;font-size:14px;line-height:1.6;color:#222222;word-break:keep-all"
CELL = "border:1px solid #d5d9de;padding:8px 10px;text-align:left;vertical-align:top"
QUIET = "color:#6b7280;font-size:12px"
MISSING = "color:#b45309"


def subject(meeting: dict) -> str:
    """메일 제목."""
    day = dt.date.fromisoformat(meeting["start"][:10])
    return f"[회의록] {meeting['title']} ({day.month}/{day.day})"


def page(m: dict, minutes: dict) -> str:
    """메일 본문 하나 — `m` 은 회의, `minutes` 의 줄마다 `at`(초) · `who` 가 채워져 있다."""
    blocks = [
        f'<p style="margin:0 0 16px;padding:10px 12px;background:#eef4fb;border-left:4px solid #2f6db5">{NOTICE}</p>',
        f'<h1 style="margin:0 0 4px;font-size:20px">{escape(m["title"])}</h1>',
        f'<p style="margin:0 0 2px">{escape(when(m))}{" · 부르신 분 " + escape(m["organizer"]) if m.get("organizer") else ""}</p>',
        f'<p style="margin:0 0 4px">초대받은 분 — {escape(" · ".join(filter(None, (called(p) for p in m["people"]))))}</p>',
        f'<p style="margin:0;{QUIET}">줄 끝의 때는 회의 기록이 시작된 뒤로 흐른 시간이고, 이름은 그 말을 하신 분입니다.</p>',
        head("결정된 것"), points(minutes["decisions"]),
        head("할 일"), tasks(minutes["tasks"]),
        head("아직 안 정해진 것"), points(minutes["open"]),
    ]
    if minutes["fixed"]:
        blocks += [head("고쳐 읽은 것 — 전사에 잘못 들린 낱말"), bullets([f'{escape(f["heard"])} → <b>{escape(f["wrote"])}</b> <span style="{QUIET}">({escape(f["why"])})</span>' for f in minutes["fixed"]])]
    if minutes["gaps"]:
        blocks += [head("못 알아들은 곳"), points(minutes["gaps"])]
    return ('<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><title>' + escape(subject(m)) + "</title></head>\n"
            f'<body style="{FONT}">\n<div style="max-width:760px">\n' + "\n".join(blocks) + "\n</div>\n</body></html>\n")


def text(m: dict, minutes: dict) -> str:
    """메일 본문과 같은 내용의 글 — 다음 회의를 준비하는 쪽이 읽는다."""
    parts = [("결정된 것", [f"{x['text']} ({root(x)})" for x in minutes["decisions"]]),
             ("할 일", [f"{x['text']} ({root(x)}) — 담당 {x['owner'] or '미정'} · 기한 {due(x) or '미정'}" for x in minutes["tasks"]]),
             ("아직 안 정해진 것", [f"{x['text']} ({root(x)})" for x in minutes["open"]]),
             ("고쳐 읽은 것", [f"{x['heard']} → {x['wrote']} ({x['why']})" for x in minutes["fixed"]]),
             ("못 알아들은 곳", [f"{x['text']} ({root(x)})" for x in minutes["gaps"]])]
    return "\n".join([f"{m['title']} · {when(m)}", *(row for name, rows in parts if rows for row in ("", f"{name}:", *(f"- {x}" for x in rows)))]) + "\n"


def called(p: dict) -> str:
    """「홍길동 차장」."""
    return f"{p.get('name') or ''} {p.get('title') or ''}".strip()


def when(m: dict) -> str:
    """「2026년 12월 30일(수) 09:00–09:30」."""
    day = dt.date.fromisoformat(m["start"][:10])
    return f"{day.year}년 {day.month}월 {day.day}일({WEEKDAYS[day.weekday()]}) {m['start'][11:16]}" + (f"–{m['end'][11:16]}" if m.get("end") else "")


def head(text: str) -> str:
    """절의 제목."""
    return f'<h2 style="margin:24px 0 8px;font-size:16px">{text}</h2>'


def bullets(rows: list[str]) -> str:
    """점 목록."""
    return '<ul style="margin:0;padding-left:20px">' + "".join(f'<li style="margin:0 0 6px">{x}</li>' for x in rows) + "</ul>"


def points(rows: list[dict]) -> str:
    """결정 · 안 정해진 것 — 줄 끝에 나온 때와 사람을 단다."""
    return bullets([f"{escape(x['text'])} {quiet(root(x))}" for x in rows]) if rows else f'<p style="margin:0">{NONE_SAID}</p>'


def root(x: dict) -> str:
    """그 말이 나온 때와 사람 — 「00:12:31 홍길동」."""
    return f"{clock(x['at'])} {x['who']}".strip()


def quiet(text: str) -> str:
    """줄 끝에 작게 다는 말."""
    return f'<span style="{QUIET};white-space:nowrap">{escape(text)}</span>'


def tasks(rows: list[dict]) -> str:
    """할 일 표 — 회의에서 안 나온 담당과 기한은 비었다고 적는다."""
    if not rows:
        return f'<p style="margin:0">{NONE_SAID}</p>'
    top = "".join(f'<th style="{CELL};background:#f3f4f6;white-space:nowrap">{x}</th>' for x in ("할 일", "담당", "기한"))
    body = "".join(f'<tr><td style="{CELL}">{escape(x["text"])} {quiet(root(x))}</td><td style="{CELL}">{told(x["owner"], "담당 미정")}</td>'
                   f'<td style="{CELL}">{told(due(x), "기한 미정")}</td></tr>' for x in rows)
    return f'<table style="border-collapse:collapse;width:100%"><tr>{top}</tr>{body}</table>'


def told(value: str | None, missing: str) -> str:
    """칸 하나 — 비었으면 비었다는 말."""
    return escape(value.strip()) if value and value.strip() else f'<span style="{MISSING}">{missing}</span>'


def due(task: dict) -> str:
    """「1월 8일(금) — 다음 주 금요일」 — 셈한 날 곁에 들린 말을 그대로 세워, 받는 분이 맞나를 본다. 하루로 안 선 기한은 들린 말만이다."""
    day = dt.date.fromisoformat(task["due"]) if task["due"] else None
    return " — ".join(filter(None, (f"{day.month}월 {day.day}일({WEEKDAYS[day.weekday()]})" if day else "", task["due_said"])))
