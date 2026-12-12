# 오피스 씨앗

**잠긴 오피스 문서를 다루는 손 가운데 두 저장소가 함께 쓰는 것의 진본이다.** 세 갈래가 든다.

- **Flat OPC 되감기** — 워드가 `Document.WordOpenXML` 로 내는 한 장짜리 XML 패키지(Flat OPC)를 `.docx` 로 되감는
  `flat_opc.py`
- **오피스 COM 바탕** — 오피스를 COM 으로 띄우고 · 지키고 · 끝내는 PowerShell 조각. 사람이 열어 둔 앱 · 문서를 건드리지 않는
  규칙이 여기 한 벌로 선다
- **엑셀 마지막 칸** — 값이나 수식이 든 마지막 칸을 쓰인 범위 안에서 반씩 좁혀 찾는 `excel-last-cell.ps1`(`Get-SheetLastCell`).
  자동 필터가 숨긴 행 · 시트 끝까지 끌린 서식에 안 속는다. 다른 조각에 안 기대 홀로 실린다

| 조각 | 드는 것 |
|---|---|
| `office-com-values.ps1` | 조각이 함께 쓰는 값 — 앱 이름 · COM 이름 · 띄울 때 거는 무인 값 · 멈춤 지킴 · 끝내기 한도 · 표지 열쇠 |
| `office-job.ps1` | 띄운 앱을 이 프로세스에 묶는 Job(KILL_ON_JOB_CLOSE) — 실으면 C# 형을 한 번 짓는다 |
| `office-launch.ps1` | 띄우기(`New-OfficeApp`) — 이 판이 띄운 번호 · 시작 시각 · 붙었나 · 되돌릴 값을 띄움 기록에 적는다. 실으면 창 C# 형을 한 번 짓는다 |
| `office-stall.ps1` | 멈춤 지킴(`Invoke-WithStallGuard`) — 파일에서 선 앱을 끊고, 본문 도중 끝난 앱의 실패에 표지를 단다 |
| `office-open.ps1` | 열기 — 새로 연 문서인가를 든 세션 · 읽기 전용 열기 · 여는 실패의 갈래 |
| `office-end.ps1` | 끝내기 — 사람의 문서 세기 · 이 판이 띄운 앱만 끄기 · 남은 제 프로세스 끝내기 · 살려 두는 앱의 값 되돌리기 |
| `office-tidy.ps1` | 끝 정리 — 이 판이 연 파일의 복구 항목 · 잠금 파일 걷기와 판의 끝 엮기(`Close-OfficeRun`) |

조각은 모듈이 아니라 점 소싱이다 — 받는 쪽의 범위에 함수와 값이 선다. 값 조각을 먼저 싣고, 나머지는 함수만 들어 차례를 안
가린다(함수는 부를 때 찾는다). 조각끼리는 서로를 싣지 않는다 — 받는 쪽이 제 짜임에 맞는 자리에서 싣는다.

## 누가 받나

| 받는 쪽 | 받는 꼴 |
|---|---|
| 스킬 drm-office-read | `.claude/skills/drm-office-read/scripts/` 의 같은 이름 — 곁말 든 사본. `flat_opc.py` 는 짓는 손 `plain_build.py` 가 이름으로 싣고, PowerShell 조각은 값 자리(`office-values.ps1`) · 바탕(`office-base.ps1`) · 세션 조각(`office-session.ps1`)이, `excel-last-cell.ps1` 은 엑셀 시트의 바탕(`excel-extent.ps1`)이 싣는다 |
| 아뜰리에 | 난 자리다. 받기 전에는 제 앱 모듈에 손 사본을 든다 — 받는 날 곁말 든 사본으로 바꾼다 |

받는 쪽은 사본을 손으로 고치지 않는다. 고침은 여기서 하고 `borrowed_check --receive` 로 받는다(검사 씨앗 `../check/README.md`
「진본과 사본」).

## 지키는 것

- **앱 설정을 안 읽는다** — 앱 모듈을 import 하면 한 벌이 두 자리에서 못 선다. 값과 손이 갈리면 인자로 받는다
- **Flat OPC 의 실패는 이 씨앗의 예외 하나로만 나간다**(`FlatOpcFailed`) — 받는 쪽이 제 낱말로 싼다. 스킬은 `BuildFailed`,
  아뜰리에는 `ComFailed` 다. 까닭 글은 그대로 넘긴다
- **COM 조각은 받는 쪽의 파일 · 말에 안 기댄다** — 값은 `office-com-values.ps1` 한 자리이고, 받는 쪽만의 값(확장자 표 · 답의 꼴)을
  조각이 안 읽는다. 받는 쪽이 앱 이름 표(`$PROCESS_OF`)를 실은 뒤 바꿔 끼우면 조각이 그 이름으로 가른다 — 검사의 대역이 그 길이다
- **C# 형은 이미 있으면 안 짓는다** — 한 프로세스에서 여러 번 실려도 선다

## 무는 검사

씨앗 안에는 검사가 없다 — 받는 쪽 검사가 사본을 싣고 문다. 스킬 쪽은:

- `_check/skills/drm-office-read/check_strip.py` 「워드 되감기」 — 워드가 실제로 낸 Flat OPC 셋을 되감는다. 같은 검사의 「멈춤
  지킴」 · 「멈춤 판정」 · 「여는 실패」가 `office-stall.ps1` · `office-open.ps1` 을 대역 프로세스로 잰다
- `scripts/check-office-end.ps1` — 끝내기(`office-end.ps1` · `office-launch.ps1` · `office-job.ps1`)가 사람의 앱 · 문서를 살려 두나를
  오피스 없이 잰다. 물림은 `scripts/mutate-office-end.sh`
- `_check/skills/drm-office-read/check_excel_extent.py` — 마지막 칸(`excel-last-cell.ps1`)이 숨은 끝 행 · 끌린 쓰인 범위에서 자료의 끝을
  내나를 가짜 시트로 잰다

사본이 진본과 같은가는 `borrowed_check.py` 가 잰다:

```sh
python -X utf8 seeds/check/_check/borrowed_check.py .claude/skills/drm-office-read/scripts --seeds seeds
```
