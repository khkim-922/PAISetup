"""문서함 문서를 메일에 붙일 쪽지로 바꾼다 — 스킬 company-ecm 에 쪽지를 지어 달라고 하고, 그 쪽지가 든 빈 임시메일에서 쪽지를 받아 남긴 뒤 빈 임시메일을 휴지통에 보낸다."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import inbox as INBOX
from ep_command import EXIT_OK, EXIT_SESSION, EXIT_STALE
from mail_kept import save_folder
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop

HERE = pathlib.Path(__file__).resolve().parent
# 문서함 손(company-ecm 의 mail-attach)의 종료 값 가운데 이 명령이 그대로 내는 것 — 둘 다 사내 앱 명령의 한 표(ep_command)를 쓴다. 그 밖은 오류(1)다
ECM_HAND_PASSED = (EXIT_CONFIG, EXIT_SESSION, EXIT_STALE)
ECM_HAND = HERE.parents[1] / "company-ecm" / "scripts" / "company_ecm.py"   # 형제 스킬 — 「메일로 첨부하기」 의 서버 두 걸음을 든다
ECM_HAND_SECONDS = 180                     # 문서함 첨부의 쪽지를 받는 한 판의 시한(초) — 판 묻기 · 쪽지 짓기 · 임시메일 짓기의 서버 걸음 셋에 넉넉히
ECM_NOTES_DIR = "ecm-notes"                # 받은 쪽지를 남길 자리 — 첨부 받는 자리(SAVE_ROOT) 아래 판 열쇠마다


def ecm_keys(args) -> list[str]:
    """``--attach-ecm`` 의 문서 열쇠들 — 앞뒤 빈칸을 떼고 소문자로, 같은 열쇠는 한 번."""
    return list(dict.fromkeys(k.strip().lower() for k in args.attach_ecm or ()))


def ecm_notes(args, box) -> list[str]:
    """``--attach-ecm`` 의 문서 열쇠들 → 지금 판을 가리키는 쪽지 파일들의 경로. 쪽지는 문서함만 짓는다 — 형제 스킬의 ``mail-attach`` 가
    쪽지를 붙인 빈 임시메일을 짓고, 그 첨부를 받아 남긴 뒤 그 빈 임시메일은 휴지통에 보낸다. 남긴 쪽지는 웹메일이 문서함 첨부로
    알아보는 꼴 그대로라 보통 첨부(``--attach``) 길로 붙는다. 손이 못 서면 Stop — 그 손이 댄 말과 종료 값으로."""
    made = ecm_mail_attach(ecm_keys(args))
    shell = made["unid"].upper()
    try:
        refuse_twin_notes([n["name"] for n in made["notes"]])
        paths = []
        for note in made["notes"]:
            data, key = box.ecm_note(shell, note["name"])
            if not key:
                raise Stop(EXIT_FAIL, f"문서함이 지은 첨부가 쪽지 꼴이 아니다: {note['name']} — 붙이지 않았다")
            paths.append(keep_ecm_note(note, data))
            print(f"문서함 첨부: {note['name']} · 판 열쇠 {note['object_id']}")
    finally:
        try:
            box.trash_mails([shell])
        except INBOX.MailboxError as exc:   # 쪽지는 받았다 — 빈 임시메일 하나가 남을 뿐이라 저장을 막지 않는다
            print(f"⚠ 문서함이 지은 빈 임시메일 {shell} 를 휴지통에 못 보냈다({exc}) — 임시보관함에서 지운다")
    return paths


def refuse_twin_notes(names: list[str]) -> None:
    """같은 이름의 쪽지가 둘이면 Stop(2) — 빈 임시메일의 첨부는 이름으로만 받아져, 같은 이름 둘은 하나가 다른 하나를 가린다."""
    if len(set(names)) != len(names):
        raise Stop(EXIT_CONFIG, f"이름이 같은 문서함 문서 둘은 한 메일에 함께 못 붙인다: {', '.join(sorted({n for n in names if names.count(n) > 1}))}")


def keep_ecm_note(note: dict, data: bytes) -> str:
    """받은 쪽지 하나를 임시 폴더(``SAVE_ROOT`` / ``ECM_NOTES_DIR`` / 판 열쇠) 아래 그 이름으로 남기고 그 경로를 낸다."""
    where = save_folder(ECM_NOTES_DIR, note["object_id"].lower())
    where.mkdir(parents=True, exist_ok=True)
    (where / note["name"]).write_bytes(data)
    return str(where / note["name"])


def ecm_mail_attach(keys: list[str]) -> dict:
    """형제 스킬 company-ecm 의 ``mail-attach`` 한 판 — 그 손이 제 차례로 ECM 세션을 받아 돈다(메일 세션 파일에는 ECM 쿠키가 없을 수
    있다). 그 답(JSON 끝 줄 · ``unid`` · ``notes``)을 낸다. 손이 지난 판을 지금 판으로 옮겼다는 줄은 그대로 보인다."""
    if not ECM_HAND.is_file():
        raise Stop(EXIT_FAIL, f"스킬 company-ecm 이 이 스킬 곁에 없다: {ECM_HAND} — 설치를 다시 돌린다")
    command = [sys.executable, "-X", "utf8", "-I", str(ECM_HAND), "mail-attach", *keys, "--json"]
    left = "임시보관함에 받는 사람 · 제목 없는 빈 임시메일이 섰으면 지운다"
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=ECM_HAND_SECONDS)
    except subprocess.TimeoutExpired as exc:
        raise Stop(EXIT_FAIL, f"문서함 손이 {ECM_HAND_SECONDS} 초 안에 안 끝났다 — {left}") from exc
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    if done.returncode != EXIT_OK or not lines:
        said = (done.stderr or done.stdout).strip()
        code = done.returncode if done.returncode in ECM_HAND_PASSED else EXIT_FAIL
        raise Stop(code, f"문서함이 쪽지를 짓지 못했다 — {said}")
    try:
        made = json.loads(lines[-1])
        made["unid"], made["notes"]
    except (ValueError, KeyError, TypeError) as exc:
        raise Stop(EXIT_FAIL, f"문서함 손의 끝 줄이 답 꼴이 아니다: {lines[-1][:200]} — {left}") from exc
    for line in lines[:-1]:
        if "지난 판이다" in line:
            print(f"문서함 첨부: {line}")
    return made
