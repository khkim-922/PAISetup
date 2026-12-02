# ── uv 를 새 판으로 — 파이썬을 받기 전에 한 실행에 한 번(늘 0). 「파이썬 축」 · 「세션의 python3」 칸이 부른다 ──
#    낡은 uv 는 낡은 목록으로 rc 판까지만 안다. self update 는 GitHub API 라 프록시 제한에 걸리고 astral.sh 가 막힌 망도
#    있어 PyPI 경로가 뒤를 받친다. venv 에 물린 파이썬은 --user 를 거부하므로 시스템 해석기를 명시한다. 셋 다 막히면 있는
#    목록으로 간다.
uv_fresh() {
  [ -n "${UV_FRESHED:-}" ] && return 0
  UV_FRESHED=1
  uv self update >/dev/null 2>&1 ||
    /usr/bin/python3 -m pip install -q --user --upgrade uv >/dev/null 2>&1 || true
}

