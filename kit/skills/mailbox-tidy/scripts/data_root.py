"""스킬이 이 PC 에 남기는 것의 자리 — 설치기가 심는 사용자 데이터 뿌리(``PAISETUP_DATA_ROOT``)가 있으면 그 아래 스킬마다의 폴더, 없거나
빈 자리면 스킬이 정한 자리. 스킬마다 먼저 이기는 덮는 환경값은 부르는 쪽이 이 앞에서 가린다.

부르는 꼴::

    folder = data_home("bi-matrix", local / "bi-matrix")   # 뿌리가 있으면 <뿌리>/bi-matrix, 없으면 둘째 인자

이 파일의 원본은 스킬 ep-login 의 ``scripts/data_root.py`` 다. 표준 라이브러리만 싣는다 — 남의 코드를 싣지 않는 메일 비서 넷은 이 파일을
바이트째 베껴 들고(설정 저장소의 생성기가 베낀다), 원본만 고친다. ep-login 의 node 손(``ordinary_logon.js`` 의 ``EP_HOME``)은 같은 규칙을
손으로 든 거울이고 drm-office-read 의 PowerShell 손(``office-keep.ps1`` 의 ``Get-KeptTextDir``)도 그렇다 — 규칙을 바꾸면 그 줄들도 함께 고친다.
"""

from __future__ import annotations

import os
import pathlib

DATA_ROOT_ENV = "PAISETUP_DATA_ROOT"   # 설치기가 심는 사용자 데이터 뿌리 — 앞뒤 빈칸만 든 값은 없는 것이다


def data_home(name: str, otherwise: pathlib.Path) -> pathlib.Path:
    """스킬 하나의 PC 자리 — 데이터 뿌리가 있으면 ``<뿌리>/<name>``, 없으면 ``otherwise``(그 스킬이 정한 자리)."""
    root = os.environ.get(DATA_ROOT_ENV, "").strip()
    if root:
        return pathlib.Path(root) / name
    return otherwise
