# ── 전역 걸음이 이 실행에서 낸 판정이 있나 — 캐시가 아니라 인용이다 ─────────
#    배포 한 번(`deploy.ps1`)이 전역 걸음에서 도구마다 프로브를 이미 띄웠는데, 이어 도는 저장소들의 진단이 같은 전역형
#    도구를 저장소마다 또 띄우면 같은 실행에서 같은 명제를 저장소 수만큼 묻는다 — 전역형 도구는 기계에 하나라 답이 같다.
#    프로브를 뺀 것이 아니다 — 「깔린 것과 닿는 것은 다른 명제」는 그대로 서 있고, 그 실행이 방금 실행해서 낸 판정을
#    인용할 뿐이다. 그래서 문은 셋이고 셋이 다 열려야 한다: 표식이 서 있나(`CLAUDE_CONFIG_RUN` — 세우는 자는 `deploy.ps1`
#    하나다) · 이름과 프로브 대상이 같나(대상이 다르면 같은 이름이라도 딴 명제다) · 표식이 같나(지난 실행의 명부는 이번
#    실행의 잰 값이 아니다). 배포 밖에서는 표식이 없어 한 줄도 안 바뀐다. 읽기는 셸 안에서 끝낸다(`read` 는 내장이다) —
#    저장소마다 도구마다 도는 자리라 프로세스를 띄우면 줄이려던 값을 되돌려 놓는다.
# 명부는 둘이다 — 전역 걸음이 이 실행에서 ✅ 로 낸 도구(`GVERIFIED`)와 ❌ 로 낸 도구(`GDOWNED`).
# ⚠ 줄의 꼴(`이름 \t 프로브대상 \t 표식`)은 쓰는 자 `global_run_put` 과 읽는 자 `global_run_has` 한 벌만 안다 — 한쪽만 고치면
#   인용이 조용히 끊긴다. 표식이 없으면 쓰지도 읽지도 않는다.
global_run_put() {  # global_run_put <명부> <이름> <probe-target>
  [ -n "${CLAUDE_CONFIG_RUN:-}" ] || return 0
  printf '%s\t%s\t%s\n' "$2" "$3" "$CLAUDE_CONFIG_RUN" >> "$1" 2>/dev/null || true
  return 0
}
global_run_has() {  # global_run_has <명부> <이름> <probe-target> — 통째로 견줘 셋 중 하나만 달라도 안 문다
  [ -n "${CLAUDE_CONFIG_RUN:-}" ] || return 1
  [ -f "$1" ] || return 1
  _vq="$(printf '%s\t%s\t%s' "$2" "$3" "$CLAUDE_CONFIG_RUN")"
  while IFS= read -r _vl; do
    [ "$_vl" = "$_vq" ] && return 0
  done < "$1"
  return 1
}
global_verified() {  # global_verified <선언파일> <이름> <probe-target>
  [ -n "${CLAUDE_CONFIG_RUN:-}" ] || return 1
  [ -f "$GVERIFIED" ] || return 1
  _gvi=''; _gvk=''
  decl_pick_v "$1" "$2" install probe
  _gvi="${_dpv[0]:-}"; _gvk="${_dpv[1]:-}"
  global_kind "$_gvi" || return 1
  # ⚠ `node-resolvable` 은 인용이 못 선다 — 프로브 둘이 딴 명제를 잰다. 전역 걸음의 `probe_global` 은 `npm root -g` 에
  #   대고 「기계에 있나」를 묻고, 저장소의 `probe_reach` 는 이 저장소 안에서 「정션을 타고 이름이 풀리나」를 묻는다. 기계에
  #   있어도 저장소 배선이 지면 후자는 져야 하는데, 전자를 인용하면 그 ❌(「깔렸는데 프로브가 못 찾는다: 배선이 끊겼다」)가
  #   통째로 사라진다. 인용은 같은 명제를 대신할 때만 선다 — 기계에 대고 묻는 갈래(PATH 실행형)만 남기고 이 갈래는
  #   저장소마다 잰다.
  [ "$_gvk" = node-resolvable ] && return 1
  global_run_has "$GVERIFIED" "$2" "$3"
}

