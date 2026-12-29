"""아뜰리에 서버가 내준 코드를 임시 폴더에 풀어 이 PC 에서 돌리고 지우며, 넘어지거나 시한을 넘기면 까닭을 들어 멈춘다 — 잠긴 문서 읽기(`locked`)와 지면 찍기(`eye`)가 이 길로 돈다.

코드를 여기 두지 않는 까닭은 서버가 하는 것과 글자 · 그림까지 같아야 해서다. 꾸러미는 atelier `app/pcread.py` 의 ``bundle`` 이 짓는다.

부르는 꼴: ``run(kit, module, words, given, within)`` — 꾸러미 속 ``module`` 을 인자 ``words`` 와 표준 입력 ``given`` 으로 돌려 표준 출력의 JSON 을
낸다. 돌다 넘어지거나 ``within`` 초를 넘기면 ``Stop``(실패)이다. 디스크에 앉는 것은 받은 코드뿐이고 재료와 답은 파이프로만 오간다.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import zipfile

from stop import EXIT_FAIL, Stop

TELL = "그 줄을 아뜰리에를 고치는 사람에게 전한다. 문서는 서버로 안 갔다"


def run(kit: bytes, module: str, words: list[str], given: str = "", within: float | None = None) -> dict:
    """꾸러미 속 입구 하나를 이 파이썬으로 돌리고 그 답을 낸다."""
    with tempfile.TemporaryDirectory(prefix="atelier-reader-", ignore_cleanup_errors=True) as home:
        zipfile.ZipFile(io.BytesIO(kit)).extractall(home)
        try:
            ran = subprocess.run([sys.executable, "-X", "utf8", "-m", module, *words], cwd=home, input=given, capture_output=True,
                                 encoding="utf-8", errors="replace", timeout=within, check=False)
        except subprocess.TimeoutExpired:
            raise Stop(EXIT_FAIL, f"서버에서 받은 코드({module})가 {within:.0f}초 안에 안 끝났다", TELL) from None
    if ran.returncode != 0:
        last = (ran.stderr.strip().splitlines() or ["(까닭 없음)"])[-1]
        raise Stop(EXIT_FAIL, f"서버에서 받은 코드({module})가 넘어졌다 — {last}", TELL)
    return json.loads(ran.stdout)
