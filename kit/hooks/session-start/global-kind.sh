# ── 전역형 선언 — 기계에 하나만 서는 것들. 0 이면 전역형이다 ──────────────────────────────
#    가르는 자는 설치법이다 — 아래 여섯은 깔리는 자리가 홈 · 전역이라(npm 전역 · `~/bin` · winget 사용자 자리 · 배포판 ·
#    PC 파이썬의 사용자 자리 · PowerShell 의 사용자 모듈 자리) 저장소가 몇이든 실물은 하나다. `project-axis` 만 저장소를 탄다 — 그것의 진본은
#    `package.json` · `requirements.txt` 이고 까는 자도 따로다.
global_kind() {  # global_kind <install 값>
  case "$1" in npm-global|github-release-binary|winget|apt-package|pip-user|powershell-module) return 0 ;; esac
  return 1
}

