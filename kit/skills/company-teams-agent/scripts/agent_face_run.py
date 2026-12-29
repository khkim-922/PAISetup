"""등록하는 node 한 판을 띄운다 — Microsoft 의 Teams Developer CLI 를 임시 폴더에 받아 ``agent_face.mjs`` 에 물리고, 끝나면 걷는다.

부르는 꼴::

    for row in steps({"do": "make", …}):        # 걸음마다 온 줄({"step", …}) — 줄의 꼴은 agent_face.mjs 가 든다

못 띄웠거나 답 없이 끝났으면 Failed. 로그인은 이 PC 의 윈도에 든 회사 계정으로 창 없이 서고, 그것이 안 될 때만 사람의 기본 브라우저에 뜬다. 이 PC 에 로그인도 CLI 도 안 남는다.
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Iterator

import agent_run as B
from agent_run import Failed

SCRIPT = pathlib.Path(__file__).resolve().parent / "agent_face.mjs"
CLI = "@microsoft/teams.cli"
# 부품의 이름과 꼴은 판마다 바뀔 수 있어 판을 박는다. CLI 가 부르는 로그인 꾸러미(msal-node)는 고쳐진 7.1 이상으로 갈아 끼운다
PACKAGE = {"private": True, "dependencies": {CLI: "3.1.0"}, "overrides": {"@azure/msal-node": "^7.1.0"}}
NODE_LEAST = (22, 12)
INSTALL_S, LOGIN_S = 180, 300        # CLI 받기 · 사람의 로그인
NO_CLI = "등록에 드는 Microsoft 도구를 받지 못했습니다"
NO_NODE = "이 PC 에 Node.js 22.12 이상이 없어 등록할 수 없습니다. PAISetup 을 다시 돌리시면 깔립니다"


def _node() -> str:
    node = shutil.which("node")
    said = subprocess.run([node, "--version"], capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout if node else ""
    found = re.match(r"v(\d+)\.(\d+)", said)
    if not found or tuple(map(int, found.groups())) < NODE_LEAST:
        raise Failed(NO_NODE, said.strip())
    return node


def _received(folder: pathlib.Path) -> pathlib.Path:
    """CLI 를 받아 그 부품이 든 폴더를 낸다. ⚠ 꾸러미의 설치 스크립트는 안 돌린다 — 로그인을 디스크에 두는 부품만 그것이 들고, 여기서는 안 둔다."""
    (folder / "package.json").write_text(json.dumps(PACKAGE), encoding="utf-8")
    try:
        got = B.run([shutil.which("npm") or "npm", "install", "--ignore-scripts", "--no-audit", "--no-fund"], "", folder, dict(os.environ), INSTALL_S)
    except Failed as e:
        raise Failed(NO_CLI, e.detail or f"{INSTALL_S} 초 안에 다 못 받았다") from None
    if got.returncode:
        raise Failed(NO_CLI, got.stderr)
    return folder / "node_modules" / CLI / "dist"


def steps(job: dict) -> Iterator[dict]:
    node = _node()
    with tempfile.TemporaryDirectory(prefix="teams-face-", ignore_cleanup_errors=True) as folder:
        dist = _received(pathlib.Path(folder))
        proc = subprocess.Popen([node, str(SCRIPT), str(dist)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        late = threading.Timer(LOGIN_S, proc.kill)       # ⚠ 로그인까지만 잰다 — 서버에 만드는 도중에 끊으면 만든 앱을 못 적어 다음에 하나 더 만든다
        late.start()
        try:
            proc.stdin.write(json.dumps(job).encode("utf-8"))
            proc.stdin.close()
            for raw in proc.stdout:
                with contextlib.suppress(ValueError):          # CLI 의 부품이 제 말을 찍을 수 있다
                    row = json.loads(raw)
                    late.cancel()
                    yield row
        finally:
            late.cancel()
            proc.kill()
            proc.wait()
