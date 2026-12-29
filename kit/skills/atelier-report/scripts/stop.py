"""아뜰리에 명령이 멈출 때의 종료 값(0 됐다 · 1 서버나 망 · 2 설정이나 인자)을 정하고, 사람에게 할 까닭과 다음 걸음 한 줄을 멈춘 자리에서 입구까지 나른다.

종료 값 — 0 됐다 · 1 서버 · 망 오류이거나 서버가 문서 대신 말을 돌려줬다 · 2 설정 · 인자가 틀렸다(키 없음 · 파일 없음 · 목록에
없는 이름 · 드라이런으로 떨어짐). 입구(``atelier.main``)가 「못 했다:」 · 「다음:」 두 줄로 찍는다.
"""

from __future__ import annotations

EXIT_OK, EXIT_FAIL, EXIT_CONFIG = 0, 1, 2


class Stop(Exception):
    """손이 멈춘 자리 — 종료 값 · 사람 말 · 다음 걸음 한 줄."""

    def __init__(self, code: int, message: str, next_step: str):
        super().__init__(message)
        self.code, self.next_step = code, next_step
