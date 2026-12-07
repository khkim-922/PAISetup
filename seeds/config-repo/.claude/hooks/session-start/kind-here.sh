# ── 이 자리에서 탈 수 있는 설치법인가 — winget 은 윈도우, apt 는 리눅스에만 선다. 0 이면 탄다 ────────────
#    못 타는 자리의 부재는 꺼진 검사가 아니다 — 선언 머리말의 약속이 「다른 자리에서는 사유를 남기고 비켜선다」인데, 이
#    가름이 없으면 설치 갈래의 nogo 가 곧 ❌ 가 되어 리눅스 세션마다 빨강이 서고 `--install` 이 1 로 끝난다 — 고칠 수 없는
#    빨강이라 진짜 빨강을 가린다. 그 자리에 이미 있으면(배포판이 들고 온 jq 등) 프로브가 먼저 초록을 낸다.
kind_here() {  # kind_here <install 값>
  case "$1" in
    winget|powershell-module) [ "$OS" = windows ] ;;
    apt-package) [ "$OS" = linux ] ;;
    *)           return 0 ;;
  esac
}

