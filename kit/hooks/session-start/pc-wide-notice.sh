# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 형제 저장소 세션의 알림 — PC 전체 일을 안 맡는 대신 맡는 자리가 비었나만 본다. 늘 0 ──
#    둘을 본다. 하나, 맡는 자리가 오래 안 돌았나 — 자동 실행을 꺼 둔 PC(동료 설치본은 고를 수 있다)는 형제 세션만 열면
#    홈이 설치 때 판에 머문다. 「돌았다」는 맞춘 때(`PC_WIDE_STAMP`)와 할 일이 없다고 본 때(`PC_WIDE_SEEN`) 가운데 새것이다.
#    표식의 판이 설정 저장소의 판과 같다는 것으로는 안 가린다 — 맡는 자리가 안 돌면 설정 저장소도 안 당겨져 둘이 같이
#    낡은 채로 같다. 둘, 홈 파일이 이 PC 의 설정 저장소와 다른가 — 미는 문을 견주기 판으로 한 번 지나게 해 밀었다면
#    옮겼을 파일만 센다. 못 잰 자리(`HOME_UNMEASURED`)는 다른 자리와 따로 「못 쟀다」로 말한다.
#    막지 않는다 — 한 줄씩 말만 한다(stdout). 문구는 쉬운 말로 쓴다 — 읽는 사람이 이 훅의 낱말(「PC 전체 일」 · 「판」)을
#    모른다. 날수 기준은 도구 낡음과 같은 값(`UPGRADE_DAYS`)이다 — 둘 다 「이만큼 안 맞추면 낡았다」를 재는 자다.
#    설정 저장소가 안 붙은 자리(동료 PC · 단독 리모트)는 이 함수에 안 온다 — 그 자리는 형제 세션이 PC 전체 일을 맡는다
#    (준비 단계의 PC_WIDE). 견줄 원본도 없다.
pc_wide_notice() {
  if [ ! -f "$PC_WIDE_STAMP" ]; then
    echo "$PROJECT_NAME: ⚠ 이 PC 의 공통 설정(홈에 까는 규범 · 룰 · 스킬 · 개인 설정 · 전역 도구)을 맞춘 기록이 아직 없다 — 보통은 로그인할 때 자동으로 맞춰진다. 지금 맞추려면 claude-config 를 한 번 열거나 deploy.ps1 을 돌린다"
  elif mtime_over "$PC_WIDE_STAMP" "$UPGRADE_DAYS" &&
       { [ ! -f "$PC_WIDE_SEEN" ] || mtime_over "$PC_WIDE_SEEN" "$UPGRADE_DAYS"; }; then
    echo "$PROJECT_NAME: ⚠ 이 PC 의 공통 설정을 ${UPGRADE_DAYS}일 넘게 안 맞췄다 — 로그인할 때 도는 자동 실행이 꺼졌거나 실패하고 있는 것 같다. claude-config 를 한 번 열거나 deploy.ps1 을 돌리면 맞춰진다"
  fi
  [ -n "$CONFIG_ROOT" ] || return 0
  # 같은 열쇠를 본다 — 홈이 지금 판으로 맞춰졌다는 것이 표식으로 서 있으면 견줄 것이 없고, 그 뒤 바뀐 것만 있으면 그것만
  # 견준다. 표식을 못 믿으면 다 견준다.
  pc_wide_key
  [ -n "$PW_RUN" ] || return 0
  [ "$PW_RUN" = part ] && PUSH_ONLY="$PW_CHANGED"
  HOME_SYNC=check; HOME_STALE=""; HOME_UNMEASURED=""
  py_ready   # 견주기의 손(`tool_homes --dry-run`)이 파이썬을 쓴다
  deploy_home_norms
  HOME_SYNC=push; PUSH_ONLY=""
  # 못 잰 것은 「같다」도 「다르다」도 아니다 — 말 없이 넘기면 읽는 사람은 홈이 맞는 줄 안다
  [ -z "$HOME_UNMEASURED" ] ||
    echo "$PROJECT_NAME: ⚠ 이 PC 홈에 깔린 것 가운데 일부가 claude-config 의 최신과 같은지 못 쟀다 — $HOME_UNMEASURED. 같다는 뜻이 아니다 — 괄호 속 명령을 직접 돌리면 까닭이 나온다"
  [ -n "$HOME_STALE" ] || return 0
  # shellcheck disable=SC2086 # 이름 목록을 낱말로 편다(홈 아래 상대경로라 공백이 없다)
  set -- $HOME_STALE
  _hn=$#; _hl="$1${2:+ · $2}${3:+ · $3}"
  [ "$_hn" -gt 3 ] && _hl="$_hl 외 $((_hn - 3))개"
  echo "$PROJECT_NAME: ⚠ 이 PC 홈에 깔린 규범 · 룰 · 스킬 파일이 claude-config 에 있는 최신과 다르다($_hl — 없거나 옛것) — 이 세션에는 최신 규칙이 안 실려 있다. claude-config 를 한 번 열면 다음 세션부터 맞춰진다"
}

