"""잠긴(DRM) 첨부를 이 PC 의 오피스로 읽는다 — 읽는 코드는 아뜰리에 서버의 것을 받아 임시 폴더에서 돌리고 걷는다.

문서는 부른 사람의 권한으로 열리고, 서버에는 글과 그림만 간다 — 원본은 안 보낸다. 읽는 코드를 여기 두지 않는 까닭은 서버가 읽은 것과
글자까지 같아야 해서다. 답의 꼴과 못 읽은 까닭의 말은 그 코드(atelier `app/pcread.py`)가 든다.

부르는 꼴: ``read(door, paths, with_figures)`` — 파일마다 서버의 ``files[]`` 에 앉을 칸(name · bytes · text · figures). 하나라도 못 읽으면
``Stop``(설정)이다. 화면에서 붙인 문서는 늘 떠 있는 손(``pc_reader``)이 ``look(door, path, start, with_figures)`` 으로 읽는다. 디스크에 앉는 것은 받은 코드와 암호 덩이인 봉투뿐이다 — 풀린 글은 파이프로만 온다.
"""

from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys
import tempfile
import zipfile

import door as doors
from stop import EXIT_CONFIG, EXIT_FAIL, Stop

HEAD = b"\x9b DRMONE"               # Fasoo 봉투의 머리 — atelier `app/readspec.py` 의 `DRM_HEAD`
READER = "app.pcread"               # 꾸러미 속 입구
TEXT_ONLY = "--text-only"           # 그림도 그림 자리표시자도 안 받는다
INSPECT = "--inspect"               # 파일 하나를 화면의 검수가 읽을 재료로 낸다
CLIPBOARD = "엑셀 · PPT 의 그림은 클립보드로 옮긴다 — 다 읽을 때까지 복사 · 붙여넣기를 쉰다(복사해 둔 것은 비워진다)"
NO_FIGURES = "고치기에는 글만 싣고 그 문서의 그림은 안 싣는다 — 드는 것이면 그림으로 떠서 --attach 로 더한다"


def is_locked(raw: bytes) -> bool:
    """그 바이트가 DRM 봉투인가 — 파일 머리로 가린다."""
    return raw.startswith(HEAD)


def read(door: doors.Door, paths: list[pathlib.Path], with_figures: bool) -> list[dict]:
    """잠긴 파일들을 이 PC 에서 읽어 준 차례대로 낸다 — 못 읽은 것이 있으면 까닭을 모아 ``Stop``."""
    print(f"잠긴 문서 {len(paths)} 개를 이 PC 의 오피스로 읽는다 — {', '.join(p.name for p in paths)}", flush=True)
    print("   " + (CLIPBOARD if with_figures else NO_FIGURES), flush=True)
    rows = run_kit(door.reader_kit(), ([] if with_figures else [TEXT_ONLY]) + [str(p.resolve()) for p in paths])["files"]
    refused = [f"{row['name']}: {row['refused']}" for row in rows if row["refused"]]
    if refused:
        raise Stop(EXIT_CONFIG, "잠긴 문서를 못 읽었다 — " + " · ".join(refused),
                   "그 까닭을 사람에게 그대로 전한다. 문서는 서버로 안 갔다")
    for row in rows:
        if row["note"]:
            print(f"   {row['name']} — 못 실은 것: {row['note']}. 드는 것이면 그림으로 떠서 --attach 로 더한다", flush=True)
    return rows


def look(door: doors.Door, path: pathlib.Path, start: int, with_figures: bool) -> dict:
    """잠긴 파일 하나를 화면의 검수가 읽을 재료로 — 서버가 제가 읽은 것과 같은 줄을 짓는다. ``start`` 는 그림의 첫 번호다."""
    return run_kit(door.reader_kit(), [INSPECT, f"--start={start}", *([] if with_figures else [TEXT_ONLY]), str(path.resolve())])


def run_kit(kit: bytes, words: list[str]) -> dict:
    """꾸러미를 임시 폴더에 풀어 이 파이썬으로 돌리고 그 답을 낸다 — ``words`` 는 입구의 인자. 돌다 넘어지면 ``Stop``(실패)."""
    with tempfile.TemporaryDirectory(prefix="atelier-reader-", ignore_cleanup_errors=True) as home:
        zipfile.ZipFile(io.BytesIO(kit)).extractall(home)
        # 시한을 안 건다 — 멈춘 오피스는 그 코드가 스스로 끊고, 큰 문서는 몇 분을 나아간다
        ran = subprocess.run([sys.executable, "-X", "utf8", "-m", READER, *words], cwd=home, capture_output=True,
                             encoding="utf-8", errors="replace", check=False)
    if ran.returncode != 0:
        last = (ran.stderr.strip().splitlines() or ["(까닭 없음)"])[-1]
        raise Stop(EXIT_FAIL, f"잠긴 문서를 읽는 코드가 넘어졌다 — {last}", "그 줄을 아뜰리에를 고치는 사람에게 전한다. 문서는 서버로 안 갔다")
    return json.loads(ran.stdout)
