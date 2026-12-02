# ── uv 가 세운 링크인가 — `uv python install --default` 가 `~/.local/bin` 에 세우는 것은 uv 의 파이썬 자리를 가리키는
#    심링크다. 그 밖의 것(저장소 venv 감싸개 · 남이 둔 파일)은 uv 가 안 덮는다 ──
uv_link() {  # uv_link <경로> — 0 uv 의 파이썬 자리 밑을 가리키는 심링크다 · 1 아니다 · 2 uv 의 자리를 못 읽어 모른다
  [ -L "$1" ] || return 1
  # 색을 끈다 — FORCE_COLOR · CLICOLOR_FORCE 가 선 환경에서는 경로 앞에 색 부호가 붙어 어느 링크도 그 밑으로 안 읽힌다
  _uvd="$(NO_COLOR=1 uv --color never python dir 2>/dev/null)" && [ -n "$_uvd" ] || return 2
  _uvd="$(readlink -f "$_uvd" 2>/dev/null)" || return 2
  case "$(readlink -f "$1" 2>/dev/null)" in "$_uvd"/*) return 0 ;; esac
  return 1
}

