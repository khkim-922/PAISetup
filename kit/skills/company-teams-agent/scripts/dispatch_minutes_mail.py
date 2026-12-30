"""지은 회의록을 스킬 company-mail 의 명령으로 보낸다 — 보내기 직전의 판이 지은 것과 같을 때만 누른다.

부르는 꼴::

    unid = drafted(mail)           # 임시보관함에 써 둔다 — ``mail`` 은 ``minutes.render`` 의 답
    key = matched(unid, mail)      # 지금 판의 받는 분과 제목이 지은 것과 같으면 보내기의 열쇠
    send(unid, key)                # 두 번 부르지 않는다

셋 다 못 하면 메일 손이 한 말을 든 ``cli.Stop`` 이다 — 보냈는지 모른다는 것도 그 말이 든다.
"""

from __future__ import annotations

import json
import sys

import agent_run
from agent_beside import SKILLS
from cli import Stop

MAIL = SKILLS / "company-mail" / "scripts" / "mail.py"
HAND_S = 11 * 60              # 메일 손이 웹메일 화면에 주는 시한보다 길다 — 먼저 끊으면 보냈는지 모르게 된다
DIFFERENT = "보내기 직전에 받는 분과 제목이 지은 회의록과 같은지 확인되지 않아 멈췄습니다. 메일은 임시보관함에 있습니다."


def _done(*args: str) -> dict:
    ran = agent_run.run([sys.executable, "-X", "utf8", "-I", str(MAIL), *args, "--json"], "", MAIL.parent, agent_run.child_env(), HAND_S)
    answer = json.loads(ran.stdout)
    if answer["code"]:
        raise Stop(answer["said"].partition("다음:")[0].strip(), answer["code"])
    return answer


def drafted(mail) -> str:
    return _done("draft", "new", "--subject", mail.subject, "--html-file", str(mail.html), "--to-file", str(mail.to_file))["unid"]


def matched(unid: str, mail) -> str:
    now = _done("preview-send", unid)
    to = {field: sorted(x.casefold() for x in there) for field, there in now["addresses"].items()}
    if to != {"to": sorted(x.casefold() for x in mail.to), "cc": [], "bcc": []} or now["subject"] != mail.subject:
        raise Stop(DIFFERENT)
    return now["token"]


def send(unid: str, key: str) -> None:
    _done("send-draft", unid, "--confirm", key)
