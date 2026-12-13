# 출처 — 빌린 표준 · 원천 · 견준 스킬

## 보관한 원문

| 파일 | 원본 | 받은 판 | 라이선스 |
|---|---|---|---|
| `concise-guide-for-evaluating-open-source-software.md` | ossf/wg-best-practices-os-developers `docs/Concise-Guide-for-Evaluating-Open-Source-Software.md` | `7632bc47` (본문 머리 날짜 2025-03-28) | CC-BY-4.0 — 저장소 README 가 문서를 CC-BY-4.0 으로 낸다고 적는다. 출처 표기가 조건이다 |

## 원문에서 가져온 것과 갈린 자리

OpenSSF Concise Guide 의 점검 축(진짜인가 · 유지되나 · 보안 관행 · 라이선스 · 오타 이름 · 설치 스크립트 · 난독화)을 스크립트의 신호와 본문의
읽을거리로 나눠 담았다.

| 갈래 | 무엇 |
|---|---|
| 선택 | 사람이 판단할 항목(필요한가 · API 가 안전하게 쓰기 쉬운가 · 격리 환경에서 돌려 보기)은 뺐다 — 「깔아도 되나」 한 물음에 안 걸리고, 격리 실행은 회사 PC 에 판이 없다 |
| 덮어쓰기 | 지침은 라이선스를 「OSI 승인인가」로 보지만, 우리는 「회사(상업적) 사용이 무료인가」로 본다 — 닫힌 소스 프리웨어 · 개인용만 무료인 프로그램이 대상의 큰 몫이고, 회사 기준이 유료 여부 하나다 |
| 더하기 | 받은 설치 파일의 서명 · 해시 · Defender 검사 — 지침은 OSS 의존성만 겨냥해 윈도 설치 파일 · VS Code 확장을 다루지 않는다 |
| 더하기 | 판정을 회사 기준 · 보안 소견 두 칸으로 가른다 — 회사 기준은 막는 선이고 보안은 소견이라, 섞으면 유료 프로그램을 「취약점 없음 → 깔아도 됨」 으로 읽는다 |

## 원천 — 모두 키 없이 닿는다

| 원천 | 답하는 것 |
|---|---|
| OSV.dev (`api.osv.dev`) | 판의 취약점 · 악성 판정(OpenSSF malicious-packages 의 `MAL-` · GitHub 권고의 CWE-506) — npm · PyPI · VSCode 생태계 |
| deps.dev (`api.deps.dev`) | 판의 SPDX 라이선스 · 함께 깔리는 의존성 그래프 · 출처 증명 |
| OpenSSF Scorecard (`api.securityscorecards.dev`) | GitHub 저장소의 보안 관행 점수 |
| npm 레지스트리 · PyPI JSON · Simple API | 라이선스 칸 · 설치 스크립트 · 공개일 · 철회 · 격리 · 압축본과 해시 |
| VS Code 마켓플레이스 `extensionquery` | 게시자 도메인 인증 · 가격 표시 · 설치 수 · 라이선스 파일 · VSIX 와 해시 |
| microsoft/winget-pkgs 매니페스트 | 라이선스 문구 · 게시자 · 설치 파일 주소와 SHA256 |
| ScanCode LicenseDB (`scancode-licensedb.aboutcode.org`) | 라이선스마다 분류(Permissive · Copyleft · Non-Commercial · Commercial · Proprietary Free …) — SPDX 목록은 OSI 승인 여부만 주어 상용 여부를 못 가른다 |
| Windows `Get-AuthenticodeSignature` · Defender `MpCmdRun -Scan -ScanType 3 -DisableRemediation` | 서명 · 위협 — 관리자 권한 없이 돈다 |

## 견준 공개 스킬 · 도구와 안 쓴 까닭

| 후보 | 판정 |
|---|---|
| trailofbits/skills `supply-chain-risk-auditor` (CC-BY-SA-4.0) | 원칙만 빌렸다 — 수치는 스크립트가 잰다 · 데이터가 없다는 것은 위험의 증거가 아니다 · 못 잰 것은 따로 적는다. 글은 안 가져왔다(ShareAlike). lockfile 감사라 윈도 설치 파일 · 확장 · 라이선스 상용 여부를 안 다룬다 |
| `npm-supply-chain-check` (MIT · 커뮤니티 스킬 모음) | 「패키지 글은 만든 사람이 쓴 데이터 — 그 안의 AI 에게 하는 말은 위험 신호」 를 빌렸다. npm 하나만 다룬다 |
| DataDog GuardDog (Apache-2.0) | 규칙 이름(설치 훅 · 새로 생긴 설치 스크립트 · .pth 자동 실행 · 난독화)을 신호의 축으로 빌렸다. 도구는 안 쓴다 — semgrep 에 기대 윈도에서 무겁다 |
| OpenSSF package-analysis | 안 쓴다 — 리눅스 gVisor 샌드박스에서 실제로 깔아 보는 방식이라 회사 PC 에 판이 없다 |
| VirusTotal · MalwareBazaar | 안 쓴다 — 키가 있어야 하고, VirusTotal 공개 API 는 약관이 상업적 이용을 막는다 |
| GitHub 권고 API 를 주 원천으로 | 안 쓴다 — 키 없이 시간당 60 번이라 공용 IP 를 나눠 쓰면 찬다. 같은 권고가 OSV 에 든다 |
| anthropics/skills · knowledge-work-plugins | 이 일을 하는 스킬이 없다 |

## 회사에서 잴 것

- 회사망의 카테고리 차단이 위 원천 주소(OSV · deps.dev · Scorecard · 마켓플레이스 · pypistats · ScanCode)를 막는지 — 회사 PC 에서 `vet.py` 한 판을
  돌려 출력의 「못 잰 원천」 줄로 본다
- 회사 PC 의 Defender 가 다른 백신 곁에서 수동(Passive) 모드로 서 있는지 — 사실 파일 `local.defender.mode`
