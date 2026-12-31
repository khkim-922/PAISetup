"""메일함 자체를 묻는 명령을 든다 — 세션이 살아 있나와 메일함 주소(`session`), 쓰는 사람이 지은 폴더(`folders`), 상자마다의 통 수와 맨 위 메일(`heads`)."""

from __future__ import annotations

import inbox as INBOX
from ep_command import EXIT_SESSION
from mail_args import open_mailbox
from mail_facts import PLACE_FOLDER, PLACE_INBOX, PLACE_SENT
from mail_stop import SESSION_CUT, Stop


def cmd_session(args, inbox) -> dict:
    """세션이 살아 있나 묻는다 — 살았으면 메일함 주소를 말하고, 끊겼으면 세션 종료 값으로 멈춘다."""
    box = open_mailbox(args, inbox)
    if not box.session_alive():
        raise Stop(EXIT_SESSION, SESSION_CUT)
    print(f"세션이 살아 있다. 메일함 {args.mailbox_url}")
    return {"mailbox": args.mailbox_url}


def cmd_folders(args, inbox) -> dict:
    """쓰는 사람이 지은 폴더의 경로를 한 줄씩 찍고 그 수를 붙인다."""
    box = open_mailbox(args, inbox)
    folders = box.folders()
    for f in folders:
        print(f.path)
    print(f"— 폴더 {len(folders)}개")
    return {"folders": [f.path for f in folders]}


def cmd_heads(args, inbox) -> dict:
    """상자마다의 머리 — 받은편지함 · 폴더마다 · 보낸편지함의 전체 통 수와 맨 위 메일(번호). 상자마다 한 줄만 청한다(메일을 다 받지 않는다).
    상자 하나의 보기가 지면 그 상자만 ``total`` · ``top`` 이 None 이고 ``why`` 에 까닭을 단다 — 끊긴 세션은 그대로 올라간다."""
    box = open_mailbox(args, inbox)
    folders = box.folders()
    boxes = [(PLACE_INBOX, "", box.view), *((PLACE_FOLDER, f.path, f.unid) for f in folders), (PLACE_SENT, "", INBOX.SENT_VIEW)]
    out = []
    for place, folder, view in boxes:
        try:
            total, top = box.view_head(view)
        except INBOX.SessionExpired:
            raise
        except INBOX.MailboxError as exc:
            out.append({"place": place, "folder": folder, "total": None, "top": None, "why": str(exc)})
            print(f"{folder or place} · 머리를 못 받았다 — {exc}")
            continue
        out.append({"place": place, "folder": folder, "total": total, "top": top})
        print(f"{folder or place} · {total}통 · 맨 위 {top or '없음'}")
    print(f"— 상자 {len(out)}개")
    return {"folders": [f.path for f in folders], "heads": out}
