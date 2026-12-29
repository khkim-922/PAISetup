"""이메일 보고 한 통을 실제로 넘긴다 — 다 지어진 메일(제목 · 본문 · 붙일 보고 창)을 받아 이메일 보고를 켤 때 적어 둔 본인 주소로만 보내고, 보냈다 · 못 보냈다 · 보냈는지 모른다로 답한다. 시계 판이 프로세스로 띄운다.

    python -X utf8 -I away_sender.py --dir <사용자 폴더> --hand <회사 메일 손 mail.py>   < {"subject": …, "html": …, "text": …, "files": [[사용자 폴더의 이름, 받으실 이름], …]}

⚠ 받는 사람을 받는 칸이 없다 — 주소는 보고 시각표의 `away.address` 한 자리에서만 읽는다(켜실 때 주소록의 「나」에서 받아 적은 것).
내는 것 — 끝 줄 한 줄(주소 · 제목 · 본문은 안 싣는다 — 중계의 거절 말은 주소를 들어 옮기지 않는다).
종료 값 — 0 보냈다 · 4 중계에 넘기기 전에 졌다(다시 보내도 두 통이 안 된다) · 5 넘기는 도중이나 뒤에 졌다(중계가 받았는지 모른다) · 2 인자가 틀렸다.

이 손만 형제 스킬의 코드(회사 메일 손의 `mailer.py`)를 싣는다 — 명령이 없는 라이브러리다. 그 손이 바뀌거나 없어도 판은 안 깨진다."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
from secretary_base import utf8_out
import store_base as st
import unattended_const as C
from brief_schedule import away_of, read_brief


def address_of(folder: pathlib.Path) -> str:
    """켜 둔 이메일 보고의 본인 주소 — 꺼졌거나 없으면 "". 시각표를 못 읽으면 `st.Unreadable`(안 보낸다)."""
    away = away_of(read_brief(folder))
    if away.get("on") is not True or not isinstance(away.get("address"), str):
        return ""
    return away["address"].strip()


def main(argv: list[str] | None = None) -> int:
    """보내는 손의 입구 — 표준 입력의 메일 한 장을 본인 주소로 한 통 보낸다. 종료 값은 머리말이 든다."""
    utf8_out()
    ap = argparse.ArgumentParser(description="이메일 보고 — 표준 입력의 메일 한 장을 켤 때 적어 둔 본인 주소로 한 통 보낸다")
    ap.add_argument("--dir", required=True, help="사용자 폴더(보고 시각표 daily-brief-schedule.json 이 있는 곳)")
    ap.add_argument("--hand", required=True, help="회사 메일 손 mail.py — 곁의 mailer.py 로 보낸다")
    args = ap.parse_args(argv)
    folder = pathlib.Path(args.dir)
    try:
        address = address_of(folder)
    except st.Unreadable as exc:
        print(f"못 보냈다 — {exc}")
        return C.SEND_EXIT_BEFORE
    if not address:
        print("못 보냈다 — 이메일 보고가 꺼져 있거나 본인 주소가 없다")
        return C.SEND_EXIT_BEFORE
    try:
        sheet = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        subject, html, text = (str(sheet[k]) for k in ("subject", "html", "text"))
        files = [(str(shown), folder / pathlib.PurePath(held).name) for held, shown in sheet["files"]]
    except (ValueError, KeyError, TypeError):
        print("못 보냈다 — 받은 메일 한 장의 꼴이 틀렸다")
        return C.SEND_EXIT_BEFORE
    try:
        attached = [(shown, path.read_bytes()) for shown, path in files]
    except OSError as exc:
        print(f"못 보냈다 — 붙일 보고 창을 못 읽었다({type(exc).__name__})")
        return C.SEND_EXIT_BEFORE
    sys.path.insert(0, str(pathlib.Path(args.hand).resolve().parent))   # 회사 메일 손의 폴더 — mailer.py 가 그 곁에 산다
    try:
        import mailer
    except ImportError:
        print("못 보냈다 — 회사 메일 손 곁에 mailer.py 가 없다")
        return C.SEND_EXIT_BEFORE
    try:
        mailer.send(subject, to=[address], sender=address, html=html, text=text, attachments=attached)
    except Exception as exc:  # noqa: BLE001 — 무엇으로 졌든 넘겼나 안 넘겼나로만 가른다
        failed = mailer.failure(exc)
        if failed.unsure:
            print(f"보냈는지 모른다 — {failed.fact}(중계가 받았는지 모른다)")
            return C.SEND_EXIT_UNSURE
        print(f"못 보냈다 — {failed.fact}")
        return C.SEND_EXIT_BEFORE
    print("보냈다")
    return C.SEND_EXIT_SENT


if __name__ == "__main__":
    sys.exit(main())
