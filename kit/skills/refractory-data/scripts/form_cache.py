"""화면 파일 곁간 — XPlatform 앱(품질관리 · 내화물 MES)의 화면 파일(.xfdl)을 받아 이 PC 에 두고, 둔 것은 다시 안 받는다. 망에는 부르는 쪽이
넘긴 ``fetch`` 로만 닿는다.

부르는 꼴::

    forms = FormCache(home / "qm-forms")                 # 곁간 폴더 — 앱마다 제 폴더다(refresh=True 면 둔 것도 다시 받는다)
    text, took = forms.get("q110205120.xfdl", fetch)     # fetch(path) → 글 · 새로 받았으면 took 이 그 초, 곁간에서 읽었으면 0

화면 파일은 로그인 없이 받지만 운영 서버라 곁간에 두고, 받는 사이는 ``fetch`` 가 지나는 서버의 줄이 띄운다. 화면이 바뀌면 ``refresh`` 로
다시 받는다.
"""

from __future__ import annotations

import pathlib
import time


class FormCache:
    """화면 파일 곁간 — 화면 파일 경로(``OR/b110100090.xfdl`` · ``q110205120.xfdl``)마다 글 한 장."""

    def __init__(self, root: pathlib.Path, refresh: bool = False):
        self.root, self.refresh = pathlib.Path(root), refresh

    def get(self, path: str, fetch) -> tuple[str, float]:
        """화면 파일의 글과 새로 받은 데 든 초 — 곁간에 있고 ``refresh`` 가 아니면 0 초다. 받으면 곁간에 남긴다."""
        kept = self.root / path
        if kept.is_file() and not self.refresh:
            return kept.read_text(encoding="utf-8"), 0.0
        start = time.time()
        text = fetch(path)
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(text, encoding="utf-8", newline="\n")
        took = time.time() - start
        return text, took
