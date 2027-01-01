# 무를 때

PC 를 반납하거나 부서를 옮기거나 회사 게이트웨이를 떠나 개인 구독으로 돌아갈 때, 설치가 남긴 것을 지우는 차례를 적은 글이다.

설치 창 왼쪽 아래의 「걷어내기」가 아래 갈래를 차례대로 걷는다 — [걷어내기](#걷어내기). 그 아래 갈래들은 걷어내기가 못 걷은 것이
남았을 때나 손으로 할 때 볼 자리다.
여기 나오는 말(놓는 프로그램 · 경계 표시 줄 · 견본 폴더)은 [INSTALLED.md 「이 글에 나오는 말」](INSTALLED.md#이-글에-나오는-말)이 푼다.

## 목차

- [걷어내기](#걷어내기)
- [지우는 차례](#지우는-차례)
- [게이트웨이 주소](#게이트웨이-주소)
- [설치를 다시 눌러 걷히는 것](#설치를-다시-눌러-걷히는-것)
- [손으로 지울 것](#손으로-지울-것)
- [남겨도 되는 것](#남겨도-되는-것)
- [사외에서 다시 누르면](#사외에서-다시-누르면)

## 걷어내기

설치 창 왼쪽 아래의 「걷어내기」를 누르면 확인 화면이 먼저 선다 — 항상 지우는 것 · 골라서 지우는 것 · 남기는 것을 보여 주고, [걷어내기]를
눌러야 돈다. 그 화면과 아래 목록은 같은 원본(설치기의 걷어내기 표)에서 나온다 — 창 없이 보려면 `install.ps1 -Only uninstall -Preview`.

- **항상 지우는 것**은 설치 기록에 남아 있거나 이름에 PAISetup 이 붙은 것만이다. 기록의 값 · 바이트와 다르면 사람이 고친 것이라 두고
  그 자리를 설치 줄에 댄다. 고친 규범 · 룰 · 스킬 파일은 지우지 않고 `~/.paisetup/backups` 로 옮긴다
- **골라서 지우는 것**은 확인 화면에서 꺼진 채로 뜬다. 설치가 프로그램을 「깔았다」와 「이미 있었다」를 적어 두지 않아 프로그램은 다 묻는다

<!-- uninstall-list:begin · scripts/build-uninstall-list.ps1 이 설치기의 걷어내기 표에서 짓는다 — 손으로 고치지 않는다 -->

**항상 지우는 것**

| 무엇 | 드는 것 | 손으로 지울 때 |
|---|---|---|
| 자동 업데이트 작업 | 작업 스케줄러에 등록한 PAISetup-AutoRun · PAISetup-AutoRun-Night · PAISetup-CopilotTray 작업 | [자동 실행 작업](#자동-실행-작업) |
| 아뜰리에 읽는 손 | 작업 스케줄러에 등록한 atelier-pc-reader 작업과 그 기록 — 아뜰리에 화면에 붙인 잠긴 문서를 이 PC 에서 읽던 것입니다 | [아뜰리에 읽는 손](#아뜰리에-읽는-손) |
| 나의 Teams 에이전트 | 켜 둔 에이전트를 끄고 작업 스케줄러에 등록한 company-teams-bot 작업을 지웁니다 — 설정과 기록은 골랐을 때만 지웁니다 | [Teams 에이전트의 작업과 기록](#teams-에이전트의-작업과-기록) |
| 회사 게이트웨이 연결 | 게이트웨이 주소와 API 키, 로컬 프록시, Codex · Antigravity 의 회사 설정 | [사용자 환경변수](#사용자-환경변수) · [프록시 감시 작업](#프록시-감시-작업) · [Codex 와 안티그래비티의 회사 설정](#codex-와-안티그래비티의-회사-설정) |
| 설치가 넣은 설정 값 | 환경변수와 Claude 설정(settings.json)에 넣은 값 — 설치 뒤 직접 바꾼 값은 그대로 둡니다 | [사용자 환경변수](#사용자-환경변수) · [Claude 홈 설정](#claude-홈-설정) · [agy 맡기기 값](#agy-맡기기-값) · [Codex 와 Copilot 맡기기 값](#codex-와-copilot-맡기기-값) |
| 도구에 넣은 규범 · 스킬 | Claude · Codex · agy · Copilot 에 넣은 규범 · 룰 · 에이전트 · 스킬 · 훅, 브라우저 MCP 등록, 자동 승인 설정 | [제작자 칸이 놓은 것](#제작자-칸이-놓은-것) · [칸 없이 깔린 스킬](#칸-없이-깔린-스킬) · [안티그래비티의 훅](#안티그래비티의-훅) · [안티그래비티의 리뷰 에이전트](#안티그래비티의-리뷰-에이전트) · [Copilot 의 훅과 스킬 설명 한도](#copilot-의-훅과-스킬-설명-한도) · [Codex 훅](#codex-훅) · [브라우저 MCP](#브라우저-mcp) · [자동 승인](#자동-승인) |
| 홈 폴더에 넣은 자료 | ~/.claude 의 posco · seeds 폴더, 회사 인증서 사본, Node 모듈 연결 — 설치 뒤 직접 고친 파일은 그대로 둡니다 | [홈에 깔린 환경 자료](#홈에-깔린-환경-자료) |
| 예전 Teams 보내기 모듈 | Microsoft.Graph.Authentication — 예전 버전의 설치가 넣은 것만 지웁니다. 직접 설치한 것과 다른 모듈이 함께 쓰는 것은 그대로 둡니다 | [예전 Teams 보내기 모듈](#예전-teams-보내기-모듈) |
| 바로 가기 | 바탕화면과 시작 메뉴에 만든 설치기 바로 가기 | [바로가기](#바로가기) |
| 설치 파일과 기록 | ~/.paisetup · %LOCALAPPDATA%\Claude Code Setup 의 설치 파일과 기록, PAISETUP_\* 환경변수 — 백업과 설치 로그(logs)는 남기고, 지금 실행 중인 설치 파일은 창을 닫은 뒤 지웁니다 | [paisetup 폴더와 고른 도구 값](#paisetup-폴더와-고른-도구-값) · [펴 둔 설치 묶음](#펴-둔-설치-묶음) |

**골라서 지우는 것** — 확인 화면에서 체크한 것만 지운다

| 무엇 | 드는 것 | 왜 묻나 | 손으로 지울 때 |
|---|---|---|---|
| 도구 CLI | Claude Code CLI · Codex CLI · Copilot CLI · 안티그래비티 CLI | 설치 전부터 쓰던 것일 수 있습니다 | [남겨도 되는 것](#남겨도-되는-것) |
| 문서 도구 | poppler · LibreOffice · pandoc · qpdf | 설치 전부터 쓰던 것일 수 있습니다 | [남겨도 되는 것](#남겨도-되는-것) |
| Playwright 와 내려받은 브라우저 | Playwright · ~\AppData\Local\ms-playwright | 다른 도구도 쓸 수 있습니다 | [브라우저 MCP](#브라우저-mcp) |
| 데스크탑 앱 | Claude 데스크탑 · Codex 데스크탑 · Antigravity 데스크탑 · GitHub Copilot 데스크탑 | 설치 전부터 쓰던 것일 수 있습니다 | [남겨도 되는 것](#남겨도-되는-것) |
| VS Code 확장 | 클로드 확장 · Codex 확장 · 안티그래비티 확장 | 설치 전부터 쓰던 것일 수 있습니다 | [남겨도 되는 것](#남겨도-되는-것) |
| VS Code | VS Code | 다른 작업에도 쓰는 편집기입니다 | [남겨도 되는 것](#남겨도-되는-것) |
| GitHub CLI | GitHub CLI | 다른 작업에도 쓸 수 있습니다 | [남겨도 되는 것](#남겨도-되는-것) |
| 메일 비서의 예약 작업과 기록 | 예약 작업 \mail-secretary\mailbox-scan · 예약 작업 \mail-secretary\daily-brief · ~\AppData\Local\mail-secretary · D:\paisetup-data\mail-secretary | PC 를 넘길 때는 지우세요 | [메일 비서가 건 작업과 그 기록](#메일-비서가-건-작업과-그-기록) |
| 나의 Teams 에이전트의 설정과 기록 | ~\AppData\Local\company-teams-ai · D:\paisetup-data\company-teams-ai | 남기면 다시 설치할 때 켜 둔 그대로 이어집니다. PC 를 넘길 때는 지우세요 | [Teams 에이전트의 작업과 기록](#teams-에이전트의-작업과-기록) |
| 문서에서 뽑은 글과 이미지 문의 기록 | ~\.drm-read-text · ~\.company-ecm-text · ~\.image-gate · D:\paisetup-data\drm-office-read · D:\paisetup-data\company-ecm | PC 를 넘길 때는 지우세요 | [그림 문의 기록](#그림-문의-기록) · [읽어 둔 글자](#읽어-둔-글자) |
| 암호화해 둔 회사 API 키 | ~\AppData\Local\Claude Code Setup\company-key.dpapi | PC 를 넘길 때는 지우세요 | [사외에서 다시 누르면](#사외에서-다시-누르면) |

**남기는 것**

| 무엇 | 까닭 | 되돌리려면 |
|---|---|---|
| Python · Git · Node.js | 다른 작업에도 쓰는 기본 도구입니다 | [남겨도 되는 것](#남겨도-되는-것) |
| VC++ 런타임 | 다른 프로그램도 사용합니다 | [남겨도 되는 것](#남겨도-되는-것) |
| PATH · PowerShell · winget 설정 | PATH 의 npm · pip 폴더, PowerShell 실행 정책, winget 설정은 다른 프로그램이 넣었을 수도 있어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요 | [사용자 PATH 의 두 줄](#사용자-path-의-두-줄) · [PowerShell 의 스크립트 실행](#powershell-의-스크립트-실행) · [winget 다운로드 방식](#winget-다운로드-방식) |
| 회사 스킬이 D 드라이브에 둔 데이터 | SAP 원장 · 로그인 창 프로필 · 캐시와 그 자리 값(PAISETUP_DATA_ROOT)은 내 데이터라 그대로 둡니다 — PC 를 넘길 때는 UNINSTALL.md 대로 지우세요 | [회사 스킬이 D 드라이브에 둔 데이터](#회사-스킬이-d-드라이브에-둔-데이터) |
| Word 의 PDF 변환 설정 | 설치가 바꿨는지 알 수 없어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요 | [워드의 PDF 변환 안내](#워드의-pdf-변환-안내) |
| ~/repos 의 저장소와 폴더 신뢰 설정 | 내 작업물입니다 | [남겨도 되는 것](#남겨도-되는-것) |

걷어내기가 안 걷어 손으로만 지우는 것 — [옛 판이 깐 Gemini CLI](#옛-판이-깐-gemini-cli)

<!-- uninstall-list:end -->

걷는 차례는 아래 [지우는 차례](#지우는-차례) 그대로다 — 자동 실행 작업을 맨 먼저, `~/.paisetup` 과 고른 도구 값을 맨 나중에 걷는다. 설치
폴더(`%LOCALAPPDATA%\Claude Code Setup`)는 `logs` 와 (안 골랐으면) 회사 키 사본만 남기고 지운다 — 지금 쓰는 판의 폴더는 설치 창을 닫으면
지워진다. 자리를 재지 않고 사외로 보고 돌아, 망이 안 닿는 PC 에서도 걷는다.

걷은 뒤 설치를 다시 누르면 처음 까는 것처럼 선다. 걷어내기가 못 걷은 것은 빨간 `!` 줄로 남고, 그 자리는 아래 [손으로 지울
것](#손으로-지울-것)의 같은 갈래가 든다.

## 지우는 차례

아래 차례 둘을 지켜야 지운 것이 되살아나지 않고 헛도는 것도 안 남는다.

1. [자동 실행 작업](#자동-실행-작업) 둘을 맨 먼저 지운다 — 남아 있으면 로그온 · 밤마다 설치가 다시 돌아 지운 것을 도로 깐다
2. [`~/.paisetup` 과 고른 도구 값](#paisetup-폴더와-고른-도구-값)은 다른 것을 다 지운 뒤 지운다 — 홈의 가져오기 줄 · 가리킴 파일 ·
   Claude 훅 등록이 이 폴더를 가리킨다

## 게이트웨이 주소

⚠ 자동 실행 작업 다음으로 급한 것은 `ANTHROPIC_BASE_URL` 이다.

이 값이 사내 로컬 프록시를 가리킨 채로 남으면, Claude 가 돌지도 않는 프록시로 요청을 보낸다 — 프로그램을 다
지워도 이 줄 하나가 남으면 그렇다. 이 값은 사용자 환경변수와 홈 설정(`~/.claude/settings.json`) 두 곳에 있으니 둘 다 지운다.

## 설치를 다시 눌러 걷히는 것

아래는 설치 창에서 그 칸을 빼고 한 번 더 누르면 설치가 우리 것만 걷는다.

| 설치 창에서 | 걷히는 것 |
|---|---|
| Claude 를 뺀다 | 홈 설정의 Claude 훅 등록을 놓는 프로그램이 걷는다 |
| 안티그래비티를 뺀다 | `~/.gemini/config/hooks.json` 의 우리 항목 셋을 걷는다(꺼 둔 것도). 리뷰 에이전트 `~/.gemini/config/agents/change-review.md` 는 놓는 프로그램이 걷는다 |
| Codex 를 뺀다 | `~/.codex/config.toml` 의 우리 훅을 걷는다 — 파이썬 3.11 이상이 있을 때만이고, 없으면 노란 줄로 알리고 남긴다 |
| Copilot 을 뺀다 | 트레이에 띄우는 작업 `PAISetup-CopilotTray` 를 걷고(「사용 안 함」으로 둔 것은 둔다), `~/.copilot/settings.json` 의 우리 훅 항목을 걷고, 사용자 환경변수 `SKILL_CHAR_BUDGET` 은 설치가 심은 값 그대로일 때만 걷는다 |
| 그 도구를 뺀다 | 칸을 끈 그 도구 홈에 칸 없이 깐 스킬(기록에 든 이름 — 그 홈의 백업 자리로 옮긴다)과, 자동 승인 값 가운데 설치가 심은 그대로인 것을 걷는다 |
| 브라우저 MCP 를 단 도구를 뺀다 | 그 도구의 `playwright` 등록 가운데 우리 것만 걷는다 |
| 제작자 칸을 다 끈다 | 놓는 프로그램이 제가 놓은 규범 · 룰 · 에이전트 · 스킬을 걷는다 |
| 자동 실행 칸을 끈다 | 자동 실행 작업과 딸린 파일을 걷고, 끈 것을 적어 두어 다음 창도 이 칸을 꺼진 채로 띄운다 |

손으로 할 때도 아래 [손으로 지울 것](#손으로-지울-것)의 같은 자리들이다.

## 손으로 지울 것

손으로 지울 것은 자리마다 아래에 모았고, 사람이 쓰던 것일 수 있는 나머지는 둔다.

### 자동 실행 작업

로그온 · 밤마다 도는 자동 실행 작업 `PAISetup-AutoRun` · `PAISetup-AutoRun-Night` 과 회사 PC 에서 Copilot 을 트레이에 띄우는 작업 `PAISetup-CopilotTray` 는 「작업 스케줄러」를 열어 그 이름들을 지운다. 아래 명령의 `PAISetup-EpLogin` 은 회사 PC 의 로그온 EP 로그인 창 작업이다 — 설치가 이제 걸지 않고 돌 때마다 걷지만, 그 판을 안 받은 PC 에는 남아 있을 수 있다.

```powershell
Unregister-ScheduledTask -TaskName PAISetup-AutoRun,PAISetup-AutoRun-Night,PAISetup-CopilotTray,PAISetup-EpLogin -Confirm:$false -ErrorAction SilentlyContinue
```

⚠ 다른 무엇보다 이것을 먼저 지운다 — [지우는 차례](#지우는-차례).

### 아뜰리에 읽는 손

아뜰리에 화면에 붙인 잠긴 문서를 이 PC 에서 읽던 작업 `atelier-pc-reader` 와 그 기록이다. 떠 있던 것은 스킬 파일이 지워지면 스스로 꺼진다.

```powershell
Unregister-ScheduledTask -TaskPath '\' -TaskName atelier-pc-reader -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\atelier-pc-reader" -ErrorAction SilentlyContinue
```

### 메일 비서가 건 작업과 그 기록

회사 PC 에서 메일 비서에게 아침 보고를 걸게 했으면 작업 스케줄러의 mail-secretary 폴더에 daily-brief(일일 보고의 시계)가 서서
15분마다 돈다. 처음에는 비서가 대화에서 건 것이고, 설치는 보고 시각을 걸어 둔 PC 를 업데이트할 때 다시 건다. 그래서 설치를 다시 눌러도
안 걷힌다 — 스킬을 지우기 전에 AI 에게 「아침 보고 내리고 시계도 꺼 줘」라고 하거나 아래 명령으로 지운다(「아침 보고 내려 줘」만으로는
보고 시각만 내리고 시계 작업은 남는다). 옛 판에서 건 mailbox-scan(몇 분마다 메일함을 읽던 예약)이 남아 있을 수 있어 첫 줄이
함께 지운다.

```powershell
Unregister-ScheduledTask -TaskPath '\mail-secretary\' -TaskName mailbox-scan -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskPath '\mail-secretary\' -TaskName daily-brief -Confirm:$false -ErrorAction SilentlyContinue
```

비서가 쌓은 기록(스캔 · 업무 파일 · 보고 글 · 맡긴 일의 기록)은 `%LOCALAPPDATA%\mail-secretary` 에(D 드라이브로 옮긴 사내 PC 는
`D:\paisetup-data\mail-secretary` 에 — 옛 자리는 거기를 가리키는 이음이다 · [회사 스킬이 D 드라이브에 둔 데이터](#회사-스킬이-d-드라이브에-둔-데이터)),
보고 창에서 맡긴 일이 쓴 파일은 작업 폴더(`~/repos/work`)의 `handed` 아래에 남는다. 메일의 제목 · 보낸 분 · 요약이 들었으니 PC 를 반납할
때는 둘 다 지운다 — 걷어내기에서 이 칸을 고르면 이음과 D 의 비서 폴더를 함께 지운다.

### Teams 에이전트의 작업과 기록

대화에서 나의 Teams 에이전트를 켜게 했으면 작업 스케줄러에 company-teams-bot 이 서서, 로그인할 때와 5분마다 깨어 꺼져 있는 에이전트를 다시 띄운다. 걷어내기는 떠 있는 에이전트를 끄고 이 작업을 지운다 —
답하던 중이면 그 답은 끊긴다. 걷어내기 없이 손으로 지울 때는 AI 에게 「Teams 에이전트 꺼 줘」라고 하면 에이전트가 멈추고 이 작업도 지워진다. 스킬이 이미 없으면 아래 명령으로 지운다.

```powershell
Unregister-ScheduledTask -TaskPath '\' -TaskName company-teams-bot -Confirm:$false -ErrorAction SilentlyContinue
```

에이전트의 설정과 기록(부르는 이름 · 켠 방 · 답한 때 · 방마다 보낸 에이전트의 파견서와 대화 번호 · 여쭌 말과 전한 말 · 아직 못 올린 글 · 방에서 받은 파일과 그림 · 새 대화에 넘긴 글 · 에이전트의 아이콘 그림 · 웹 Teams 의 로그인)은 `%LOCALAPPDATA%\company-teams-ai` 에, D 드라이브로 옮긴 사내 PC 는
`D:\paisetup-data\company-teams-ai` 에 남는다. 남겨 두면 다시 설치할 때 켜 둔 그대로 이어지고, PC 를 반납할 때는 지운다. 에이전트와 나눈 말과 그때 읽은 방의 글은 Claude · Copilot · Codex 가 제 대화 기록에 둔다.

에이전트의 이름과 아이콘을 등록했으면 회사 계정과 Teams 에 앱이 남는다. 이 폴더를 지우기 전에 AI 에게 「에이전트 이름과 아이콘 걷어 줘」라고 하면 붙인 방에서 에이전트를 빼고 앱 · 에이전트 · 비밀 키를 함께 지운다. 폴더를 먼저 지웠으면
[Teams 개발자 포털](https://dev.teams.microsoft.com)의 Apps 와 Bot management 에서, 회사 계정 쪽은 [Entra 앱 등록](https://entra.microsoft.com)에서 손으로 지운다.

### 회사 스킬이 D 드라이브에 둔 데이터

고정 D 드라이브가 있는 사내 PC 에서는 설치가 회사 스킬의 데이터를 `D:\paisetup-data` 아래로 옮기고, 스킬이 그 자리를 읽도록 사용자
환경변수 `PAISETUP_DATA_ROOT` 를 심는다 — SAP 원장(`bi-matrix`) · 메일 비서(`mail-secretary`) · 로그인 창의 Edge 프로필(`ep-login`) · 메일
조직도 캐시(`company-mail`) · 사규 목록(`company-regulation`) · 게시판 나무(`company-board`). 옛 자리(`%LOCALAPPDATA%\bi-matrix` ·
`%LOCALAPPDATA%\mail-secretary` · `%LOCALAPPDATA%\ep-login` · `%USERPROFILE%\.company-mail` · `%USERPROFILE%\.company-regulation` · `%USERPROFILE%\.company-board`)에는 새 자리를
가리키는 이음(junction)이 서서(옛 데이터가 없던 자리에도), 설치 전에 뜬 프로그램도 같은 데이터를 쓴다.

걷어내기는 데이터 · 이음 · `PAISETUP_DATA_ROOT` 를 다 남긴다 — 내 데이터와 그 자리다(메일 비서 기록만 위 칸을 고르면 지운다). PC 를 넘길
때는 이음을 먼저 걷고 D 의 폴더와 그 값을 지운다 — `rmdir` 은 이음만 걷고 가리키던 폴더는 안 지운다:

```powershell
foreach ($p in "$env:LOCALAPPDATA\bi-matrix", "$env:LOCALAPPDATA\mail-secretary", "$env:LOCALAPPDATA\ep-login", "$env:USERPROFILE\.company-mail", "$env:USERPROFILE\.company-regulation", "$env:USERPROFILE\.company-board") {
  if ((Get-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue).LinkType -eq 'Junction') { cmd /c rmdir "$p" }
}
Remove-Item -LiteralPath 'D:\paisetup-data' -Recurse -Force
[Environment]::SetEnvironmentVariable('PAISETUP_DATA_ROOT', $null, 'User')
```

### 사용자 환경변수

설치가 심은 사용자 환경변수는 시작 메뉴에서 「환경 변수」로 검색해 「계정의 환경 변수 편집」에서 지운다.

- 펴진 묶음의 `install.env` 에 값이 적힌 이름 전부(`ANTHROPIC_BASE_URL` · `GOOGLE_GEMINI_BASE_URL` · `ANTHROPIC_MODEL` 등)
- 키 셋 `ANTHROPIC_AUTH_TOKEN` · `OPENAI_API_KEY` · `GEMINI_API_KEY`
- `NODE_EXTRA_CA_CERTS` 와 그것이 가리키는 파일 `~/.claude/node-ca.pem` — 값이 그 파일일 때만 지우고, 다른 파일을 가리키면 사람이
  넣은 것이라 그대로 둔다. 회사 망에서 npm · VS Code 확장을 계속 쓰면 남긴다 — Node 는 이 파일이 있어야 회사 망의 인증서를 믿는다
- 지운 뒤 창을 새로 연다

맡기기 값과 고른 도구 값은 아래 칸마다 따로 적었다.

### Claude 홈 설정

`~/.claude/settings.json` 에서 설치가 넣은 줄만 지우고, 나머지는 사람이 쓰던 설정일 수 있으니 둔다.

- `env` 칸에서 이 글이 지우라는 사용자 환경변수와 같은 이름들
- `modelPicker` 칸과 `skipWebFetchPreflight` 칸
- 설치기 폴더의 기록 `%LOCALAPPDATA%\Claude Code Setup\claude-settings.tsv` 에 적힌 `permissions` 의 값 — `defaultMode` 와 `allow` 의
  `pythonw` 러너 줄 — 과 그 기록 파일
- `hooks` 의 `SessionStart` 에서 `command` 에 `/*/.claude/hooks/session-start.sh` 가 든 우리 항목 하나 — 설치가 매번 다시 심고,
  설치 창에서 무엇을 빼도 안 걷힌다
- `hooks` 의 우리 훅 줄 — 아래 표. 한 훅이 거름(`if`)마다 줄을 따로 세우므로(`utf8-bom` · `shell-slip`) 이름이 든 줄을 다 지운다. 이 줄들은 설치 창에서 Claude 를 빼고 한 번 더 누르면 놓는 프로그램이 우리 것만 걷는다

| `hooks` 의 이벤트 | 지울 줄 |
|---|---|
| `PreToolUse` | `shell-slip` · `lane-resume` · `lane-launch` |
| `PostToolUse` | `shell-slip` · `utf8-bom` · `review-fix-note` |
| `UserPromptSubmit` | `stall-note` |
| `PreCompact` | `shell-slip` |

### 워드의 PDF 변환 안내

워드가 깔린 PC 면 `HKCU\Software\Microsoft\Office\<판>\Word\Options` 의 `DisableConvertPdfWarning` 을 지운다(판은 대개 `16.0`).

```powershell
Remove-ItemProperty 'HKCU:\Software\Microsoft\Office\16.0\Word\Options' -Name DisableConvertPdfWarning
```

지우면 PDF 를 워드로 열 때 안내가 다시 뜨고, 스킬 `drm-office-read` 는 그 PC 에서 PDF 를 워드로 못 연다. 설치를 다시 누르면(로그온
자동 실행도) 다시 1 로 둔다.

### 프록시 감시 작업

로그인마다 뜨는 프록시 감시 작업 `PGPTProxy-Watchdog` 은 「작업 스케줄러」를 열어 그 이름을 지운다.

```powershell
Unregister-ScheduledTask -TaskName PGPTProxy-Watchdog -Confirm:$false
```

프록시가 도는 폴더 `%LOCALAPPDATA%\PGPT-Proxy` 도 지운다. 옛 판이 남긴 것은 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 의
`PGPTProxy` 다.

### 홈에 깔린 환경 자료

`~/.claude/posco/` 와 `~/.claude/seeds/` 폴더를 지운다.

`~/.node_modules/` 안의 연결(pptxgenjs · @commitlint 폴더 안의 config-conventional)도 지운다 — 저장소 밖에 사는 스킬 스크립트가 npm
전역 패키지를 찾게 설치가 걸어 둔 정션이다. 연결만 지우면 npm 전역의 실물은 남는다. ⚠ `Remove-Item -Recurse` 로 지우지 않는다 —
정션 너머 실물까지 지울 수 있다. `cmd /c rmdir "%USERPROFILE%\.node_modules\pptxgenjs"` 처럼 연결을 하나씩 걷고, 빈 폴더가
남으면 그것만 지운다.

견본 폴더 곁에 깔린 파이썬 패키지는 `python -m pip uninstall pillow` 로 지운다 — 다른 프로그램도 쓸 수 있으니 필요할 때만 지운다.

### 칸 없이 깔린 스킬

제작자 칸을 끈 도구의 홈에서 기록에 적힌 이름의 스킬 폴더와 그 기록, 옮겨 둔 백업을 지운다.

| 도구 | 스킬 자리 | 기록 | 백업 자리 |
|---|---|---|---|
| Claude | `~/.claude/skills/` | `~/.claude/.paisetup-skills` | `~/.claude/backups/` |
| Codex | `~/.agents/skills/` | `~/.agents/.paisetup-skills` | `~/.agents/backups/` |
| 안티그래비티 | `~/.gemini/config/skills/` | `~/.gemini/.paisetup-skills` | `~/.gemini/backups/` |
| Copilot | `~/.copilot/skills/` | `~/.copilot/.paisetup-skills` | `~/.copilot/backups/` |

- 백업 자리의 `install-skills-*` 는 걷은 스킬과 우리 스킬 폴더에서 설치 묶음에 없던 파일을 옮겨 둔 것이고, `install-aside-*` 는 같은 이름이라 비켜 둔 것이다 — 사람 것이면 되살린다
- 스킬 폴더에는 사람이 둔 스킬도 사니 기록에 없는 이름은 둔다

### 그림 문의 기록

`~/.image-gate` — 옛 판의 그림 문(큰 그림을 막던 훅)이 지나간 그림 · PDF 의 치수와 토큰을 한 줄씩 적은 기록이다. 지금 판은 더 안 쓴다. 파일 이름은 들지 않는다. 지워도 된다.

### 읽어 둔 글자

스킬 `drm-office-read` · `company-ecm` 이 감긴 문서에서 뽑아 남긴 글자와 뜬 그림이다 — 회사 문서의 평문이니 PC 를 넘기거나 더 안 쓰면 지운다.

- `~/.drm-read-text` — 오피스로 읽은 문서의 글자, 그리고 문서마다 폴더에 든 뜬 그림(사내 PC 에서 데이터 뿌리로 옮긴 뒤에는
  `D:\paisetup-data\drm-office-read` — 옛 자리는 그리로 가는 이음이다)
- `~/.company-ecm-text` — 문서함(ECM)에서 읽은 문서의 글자(옮긴 뒤에는 `D:\paisetup-data\company-ecm`)

### 안티그래비티의 훅

설치 창에서 안티그래비티를 빼고 한 번 더 누르면 설치가 걷는다.

손으로는 `~/.gemini/config/hooks.json` 의 `paisetup-` 로 시작하는 항목을 지운다. 다른
항목은 사람이 넣은 것일 수 있으니 두고, 고치기 전 것은 곁의 `hooks.json.before-paisetup-*` 에 있다.

### 안티그래비티의 리뷰 에이전트

설치 창에서 안티그래비티를 빼고 한 번 더 누르면 놓는 프로그램이 걷는다.

손으로는 `~/.gemini/config/agents/change-review.md` 를 지운다. 같은 폴더의 다른 에이전트는 사람이 둔 것이니 둔다.

### Copilot 의 훅과 스킬 설명 한도

설치 창에서 Copilot 을 빼고 한 번 더 누르면 설치가 우리 훅 항목을 걷고, 한도 값은 설치가 심은 값 그대로일 때만 걷는다.

- 훅은 `~/.copilot/settings.json`(`COPILOT_HOME` 이 서면 그 안)의 `hooks` 에서 `sessionStart` · `preToolUse` · `postToolUse` 마다
  `args` 에 `copilot-hooks.py` 가 든 항목을 지운다. 다른 항목은 사람이 넣은 것일 수 있으니 두고, 고치기 전 것은 곁의
  `settings.json.before-paisetup-*` 에 있다
- 사용자 환경변수 `SKILL_CHAR_BUDGET` 은 값이 `60000` 이고 설치기 폴더의 기록 `claude-settings.tsv` 에 그 이름이 든 줄이 있을 때만
  설치가 넣은 것이다 — 다른 값이면 사람이 넣은 것이라 둔다

### 브라우저 MCP

설치 창에서 그 도구를 빼고 한 번 더 누르면 설치가 우리 등록만 걷는다.

```powershell
claude mcp remove -s user playwright
codex mcp remove playwright
agy mcp remove playwright
copilot mcp remove playwright
```

- 지우기 전에 그 항목이 우리 것(명령 `node` · 첫 인자가 `browser-mcp.mjs`)인지 본다
- Codex 를 고치기 전 것은 `config.toml.before-browser-mcp-<시각>` 에 있다
- Copilot 의 등록은 `~/.copilot/mcp-config.json`(`COPILOT_HOME` 이 서면 그 안)에 있다
- 꾸러미는 `npm uninstall -g playwright`, 받은 브라우저는 `%USERPROFILE%\.cache\ms-playwright\chromium-snapshot-*` 폴더다

### 자동 승인

고른 agy · Copilot · Codex 에 심은 자동 승인 설정은 설치 창에서 그 도구를 빼고 한 번 더 누르면 설치가 심은 값 그대로인 것만 걷는다.

손으로는 아래 자리를 지우거나, 그 도구의 설정 화면에서 다른 값을 고른다.

| 도구 | 지울 자리 |
|---|---|
| agy CLI | `~/.gemini/antigravity-cli/settings.json` 의 `toolPermission` |
| agy 데스크탑 앱 | `~/.gemini/config/config.json` 의 `userSettings` 세 칸 |
| Copilot CLI | `~/.copilot/settings.json` 의 `defaultPermissionMode` · `defaultMode` |
| Codex CLI | `~/.codex/config.toml` 맨 위의 `approvals_reviewer` 줄 |

### 제작자 칸이 놓은 것

설치 창에서 제작자 칸을 다 끄고 한 번 더 누르면 놓는 프로그램이 제가 놓은 것을 걷는다.

손으로 할 때도 아래 자리들이고, 경계 표시 줄 밖은 사람이 쓴 글이다.

- `~/.claude/CLAUDE.md` · `~/.codex/AGENTS.md` · `~/.copilot/copilot-instructions.md` 의 경계 표시 줄(`<!-- paisetup:norms BEGIN -->` · `END`) 사이
- `~/.gemini/config/AGENTS.md` · `~/.gemini/config/rules.json`
- 기록 `~/.paisetup/placed.tsv` 에 든 룰 · 에이전트 · 스킬 사본(Copilot 의 룰은 `~/.copilot/instructions/<이름>.instructions.md`)

### paisetup 폴더와 고른 도구 값

`~/.paisetup/` 폴더와 사용자 환경변수 `PAISETUP_PERSONAL` · `PAISETUP_PICK` · `PAISETUP_SITE` · `PAISETUP_UNITS` · `PAISETUP_WORK` 는 다른 칸을 다 지운 뒤 지운다.
`PAISETUP_DATA_ROOT` 는 [회사 스킬이 D 드라이브에 둔 데이터](#회사-스킬이-d-드라이브에-둔-데이터)와 함께 지운다.

폴더에는 두 층 `~/.paisetup/standard/` · `~/.paisetup/personal/` 과 기록 `~/.paisetup/placed.tsv`, 덮거나 걷기 전에 떠 둔 백업
`~/.paisetup/backups/` 가 든다 — 백업에 사람 것이 들었으면 되살린다.

### agy 맡기기 값

Claude · Codex · Copilot 가운데 하나와 안티그래비티를 같이 골랐으면 사용자 환경변수 `AGY_DEFAULT_MODEL` · `AGY_FALLBACK_MODELS` · `AGY_MODEL_DELEGATE` 를 지운다.

옛 판이 옛 스킬 목록을 떠 둔 `~/.claude/backups/install-agy-*` 도 지운다.

### Codex 와 Copilot 맡기기 값

Codex 와 함께 Claude · 안티그래비티 · Copilot 가운데 하나를 골랐으면 사용자 환경변수 `CC_BG_AGENTS` · `CC_BG_CODEX_WEB_SEARCH` 를 지운다.

맡기기 모델 표가 Codex 모델 이름을 준 자리면 `CC_BG_CODEX_MODEL` · `CC_BG_CODEX_MODEL_DELEGATE` 도 지운다.

### Codex 훅

설치 창에서 Codex 를 빼고 한 번 더 누르면 설치가 우리 훅만 걷는다(파이썬 3.11 이상이 있을 때 — 없으면 노란 줄로 알리고 남긴다).

- 뒤에 사람 항목이 남으면 그 자리를 지키느라 빈 항목(`{ hooks = [] }`)을 두고, 적어 둔 신뢰(`[hooks.state]` 의 우리 훅 열쇠)는 둔다 —
  남아도 해가 없다
- 손으로는 `~/.codex/config.toml` 의 `[hooks]` 안에서 `codex-safety-hooks.py` 를 가리키는
  PreToolUse · PostToolUse 항목과 그 빈 항목을 지운다
- 다른 Codex 설정과 사람이 넣은 훅은 둔다

### Codex 와 안티그래비티의 회사 설정

회사 설정은 `~/.codex/config.toml` 과 `~/.gemini/antigravity-cli/settings.json` 에 있다.

- Codex 는 회사 틀이 든 자리만 지우면 된다 — 맞추기 전 것은 `config.toml.before-pgpt-<시각>` 에 있다(가장 새 다섯만 둔다 · 사내 ↔ 사외를 많이 오갔으면 더 옛 것은 걷혔다)
- 안티그래비티 것은 `modelProvider` 줄만 지우면 로그인 갈래로 돌아간다

### 옛 판이 깐 Gemini CLI

옛 판에서 Gemini 칸을 켰던 PC 의 Gemini CLI 는 이 설치가 깔지도 걷지도 않으니, 안 쓰면 손으로 지운다.

- `npm uninstall -g @google/gemini-cli`
- VS Code 확장 「Gemini CLI Companion」
- `~/.gemini/settings.json`
- 같은 폴더의 `~/.gemini/antigravity-cli/` · `~/.gemini/config/` 는 안티그래비티 것이라 둔다

### 사용자 PATH 의 두 줄

사용자 PATH 에 더한 npm 전역 폴더(npm 에 물은 자리 — 보통 `%APPDATA%\npm`)와 pip 사용자 폴더 `%APPDATA%\Python\Python<판>\Scripts` 는
설치가 걷지 않는다.

- 같은 자리를 Node · Python 설치나 사람이 넣었을 수 있어 누가 넣었는지 못 가려서다
- PATH 에는 펴진 경로 `C:\Users\<이름>\AppData\Roaming\…` 으로 적힌다
- npm · pip 로 깐 명령을 남기면 이 줄도 둔다
- 지우려면 시작 메뉴에서 「환경 변수」로 검색 → 「계정의 환경 변수 편집」 → `Path` → 그 줄을 지우고 창을 새로 연다
- 그 폴더가 남아 있으면 설치를 다시 누를 때(로그온 자동 실행도) 다시 더한다

### PowerShell 의 스크립트 실행

PowerShell 의 스크립트 실행이 윈도 기본값으로 막혀 있던 PC 면 설치가 이 계정만 RemoteSigned 로 올렸다. 설치는 이 값을 걷지 않는다.

- 그 뒤에 사람이 같은 값을 골랐는지 가릴 수 없어서다
- 되돌리려면 PowerShell 에서 `Set-ExecutionPolicy -Scope CurrentUser Undefined` 를 친다
- 되돌리면 PowerShell 에서 `claude` · `npm` 같은 npm 명령이 다시 「스크립트를 실행할 수 없으므로」로 진다 — cmd · Git Bash 에서는 돈다
- 설치를 다시 누르면(로그온 자동 실행도) 다시 올린다

### winget 다운로드 방식

설치가 winget 설정에 심은 받기 엔진 값은 설치가 걷지 않는다.

- 자리는 `%LOCALAPPDATA%\Packages\Microsoft.DesktopAppInstaller_8wekyb3d8bbwe\LocalState\settings.json` 의 `network` 안 두 줄 —
  `"downloader": "do"` 와 `"doProgressTimeoutInSeconds": 60` 이다
- 두 줄을 지우면 winget 이 다시 제가 고른다. 설치를 다시 누르면 다시 심는다 — 영영 안 쓰려면 `"downloader": "default"` 로 적어 둔다(사람이 정한
  값이라 설치가 안 덮는다)

### 예전 Teams 보내기 모듈

예전 버전의 설치가 깐 PowerShell 모듈 `Microsoft.Graph.Authentication` 이다. 새 설치가 스스로 지우니, 못 지웠다는 줄이 뜬 PC 에서만 손으로
지운다. 직접 깐 것은 그대로 둔다.

열린 PowerShell 창을 다 닫고, 윈도우 기본 PowerShell(5.1)을 새로 열어 친다.

```powershell
Uninstall-Module Microsoft.Graph.Authentication -RequiredVersion 2.42.0
```

그 모듈로 Teams 에 한 번이라도 보냈으면 이 PC 에 저장된 로그인도 지운다. 설치와 걷어내기는 로그인을 안 건드리니, PC 를 넘길 때는 꼭 친다.
같은 모듈로 로그인해 쓰는 다른 작업이 있으면 그것도 다시 로그인한다.

```powershell
Remove-Item "$env:USERPROFILE\.mg\mg.authrecord*.json", "$env:LOCALAPPDATA\.IdentityService\mg.msal.cache*" -ErrorAction SilentlyContinue
```

- 함께 깔렸을 수 있는 NuGet 공급자는 다른 모듈도 쓰는 것이라 남긴다
- 지금 판의 Teams 스킬은 비밀번호나 토큰을 저장하지 않는다 — 로그인은 윈도가 든 회사 계정이 잇고, 누구로 로그인했는지만
  [Teams 에이전트의 자료 폴더](#teams-에이전트의-작업과-기록)의 `login-record.json` 에 적는다. 그 폴더를 지우면 함께 지워진다

### 바로가기

바탕화면과 시작 메뉴의 「PAI Setup Wizard」 바로가기를 지운다.

### 펴 둔 설치 묶음

판마다 폴더가 하나씩 쌓이는 `%LOCALAPPDATA%\Claude Code Setup\` 를 통째로 지운다.

로그온 자동 실행을 켰으면 옛 판 폴더는 몇 개만 남아 있다. 자동 실행이 쓰던 `autorun.ps1` · `autorun-gate.ps1` · `.autorun-site` ·
`.autorun-night.env` · `.autorun-last` 와 고른 것의 기록 `%LOCALAPPDATA%\Claude Code Setup\choices.env` · 회사 키의 암호화 사본 · 설치 기록 폴더도 그 안이다. 자동 실행
칸을 끄고 설치한 PC 면 끈 것을 적어 둔 `.autorun-off` 도 그 안이다.

## 남겨도 되는 것

프로그램(VS Code · Node · Git · Python · GitHub CLI · 고른 도구의 CLI · 데스크탑 앱)은 회사와 무관해 남겨도 된다.

지우려면 윈도우의 「앱」 화면이나 `winget uninstall` 을 쓴다. 사용자 폴더에 풀어 둔 것(`%LOCALAPPDATA%\Programs` 아래의 `nodejs` ·
`gh` · `poppler`)은 「앱」 화면에 안 뜬다 — 그 폴더를 지우고 사용자 PATH 에서 그 줄을 뺀다. VC++ 런타임은 지우지 않는다 — 그 PC 의 다른
프로그램도 같은 런타임을 쓴다.

설치가 `~/repos` 아래 저장소에 걸어 둔 폴더 신뢰(고른 도구 · VS Code)와 데스크탑 앱의 프로젝트 목록도 그 저장소들만 가리키니 남겨도
된다.

VS Code 사용자 설정 `extensions.confirmedUriHandlerExtensionIds` 의 `anthropic.claude-code` 도 남겨도 된다 — 그 확장의 주소를 열 때만
묻지 않게 하는 이름이다. 지우려면 그 목록에서 이름을 뺀다.

## 사외에서 다시 누르면

사내에서 쓰던 기계를 사외에서 다시 누르면 이 글에 적은 사내 값은 설치가 걷어 낸다.

걷는 것은 게이트웨이 주소 · 키 · 사내 전용 값(환경변수와 홈 설정 양쪽)과 프록시 감시 작업 · 그 폴더, Codex · 안티그래비티의 회사 연결(`~/.codex/config.toml` 의 `model_provider` 와 그 제공자 표 · 회사 값 그대로인 창 두 줄 · `~/.gemini/antigravity-cli/settings.json` 의 `modelProvider`)이다. 걷은 회사 키는 이 사용자만 푸는 암호화 사본(`%LOCALAPPDATA%\Claude Code Setup\company-key.dpapi`)으로 남아 사내로 돌아오면 다시 서고, 그 폴더를 지우면 같이 사라진다. 옛 값이 남아 새 값을 가리는
것은 값이 없는 것보다 나빠서다. 다만 우리가 넣은 값이라는 근거가 설 때만 지우고, 모르는 값은 알리기만 한다 — 그렇게 가릴 수 없는
경우(회사를 아주 떠날 때)를 위해 이 글을 둔다.
