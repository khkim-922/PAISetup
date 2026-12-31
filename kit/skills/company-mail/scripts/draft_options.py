"""메일속성을 다룬다 — 긴급메일 · 전달불가 · 한명씩 발송 · 예약발송의 인자와 화면 말, 지난 예약 시각 막기."""

from __future__ import annotations

import datetime

import ep_command as EP_COMMAND
from mail_stop import EXIT_CONFIG, Stop

SEND_AT_OFF = "off"           # --send-at 의 이 값은 예약을 푼다
OPTION_WORDS = {"urgent": "긴급메일", "no_forward": "전달불가", "one_by_one": "한명씩 발송"}   # 메일속성 칸 → 사람 말(화면 이름)
OPTION_FLAGS = {"urgent": ("--urgent", "--no-urgent"), "no_forward": ("--no-forward", "--forward-ok"),
                "one_by_one": ("--one-by-one", "--all-at-once")}   # 메일속성 칸 → (켜는 인자, 끄는 인자)


def send_at_of(args) -> str | None:
    """--send-at → 저장할 예약 시각(``YYYY-MM-DD HH:MM``) · 빈 글자(예약을 푼다) · None(안 줬다). 꼴 · 지난 시각을 메일함에 닿기 전에
    막는다 — 화면은 지난 시각을 [보내기] 때에야 막아, 저장해 둔 예약이 보낼 때 멈춘다. 분 눈금은 화면의 값이라 저장하는 손이 가린다."""
    raw = (getattr(args, "send_at", None) or "").strip()
    if not raw:
        return None
    if raw.lower() == SEND_AT_OFF:
        return ""
    try:
        when = EP_COMMAND.stamp_of(raw)
    except EP_COMMAND.Stop as exc:
        raise Stop(EXIT_CONFIG, f"--send-at {exc} (예약을 풀려면 {SEND_AT_OFF})", stepped=exc.stepped) from exc
    if when <= datetime.datetime.now(EP_COMMAND.SEOUL):
        raise Stop(EXIT_CONFIG, f"예약 시각 {raw} 가 지났다. 다음: 앞으로의 시각을 준다({EP_COMMAND.today_word()})", stepped=True)
    return EP_COMMAND.stamp(when)


def options_of(args) -> dict:
    """준 메일속성만 — {칸: 값}. 칸은 ``inbox.DraftOptions`` 의 이름이다. 안 준 칸은 들지 않는다(편집 화면이면 화면 그대로 둔다)."""
    got = {k: getattr(args, k) for k in OPTION_WORDS if getattr(args, k, None) is not None}
    when = send_at_of(args)                          # 저장하는 판에 다시 잰다 — 세션 손이 도는 사이 그 시각이 지났을 수 있다
    return got | ({"send_at": when} if when is not None else {})


def show_options(options: dict, *, fresh: bool) -> None:
    """메일속성을 보인다 — 새 메일은 켠 칸만, 편집 화면은 바꿀 칸마다 켠다 · 끈다."""
    for k, word in OPTION_WORDS.items():
        if k in options and (options[k] or not fresh):
            print(f"메일속성: {word} {'켠다' if options[k] else '끈다'}")
    if options.get("send_at"):
        print(f"메일속성: 예약발송 {options['send_at']} — 저장만 한다. [보내기]를 누르면 그 시각에 나간다")
    elif "send_at" in options and not fresh:
        print("메일속성: 예약발송을 푼다")


def show_saved_options(options: dict) -> None:
    """저장한 판의 메일속성 — 켜진 칸만 한 줄로. 하나도 없으면 아무것도 안 낸다(대개의 메일)."""
    on = [OPTION_WORDS[k] for k in OPTION_WORDS if options.get(k)]
    if options.get("send_at"):
        on.append(f"예약발송 {options['send_at']}")
    if on:
        print("메일속성: " + " · ".join(on))
