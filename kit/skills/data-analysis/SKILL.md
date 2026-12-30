---
name: data-analysis
description: "표 · 숫자를 놓고 SQL 을 짜거나, 처음 보는 표의 꼴을 보거나, 「왜 늘었나 · 계획 대비 실적 · 추세 · 이상값」을 분석하거나, 지표 · 집계를 내는 셈 코드를 짓거나 고치거나, 그 숫자를 이슈 · 화면 · 보고에 처음 싣기 전에 검증하거나, 차트 · 대시보드를 그리려는 순간 부른다 — Anthropic 공식 data 플러그인의 안내를 원본 그대로 곁에 두고 순간마다 그 안내를 열게 하며, 데이터는 회사 손(SAP 원장 · MES · 문서함 엑셀)에서 받는다. 「이번 달 계획 대비 실적 분석해 줘」 · 「이 원장 어떻게 생겼는지 봐 줘」 · 「이 숫자 보고에 넣어도 되나 검증해 줘」 · 「대시보드로 만들어 줘」."
metadata:
  work-kinds: 숫자 · 보고서 · 코드 · 오피스 파일
  needs-skills: drm-office-read
---

# 데이터 분석은 공식 data 안내를 따르고, 데이터는 회사 손에서 받는다

`upstream/` 은 Anthropic 공식 data 플러그인의 스킬과 finance 플러그인의 variance-analysis 를 상류 한 판 그대로 든다. 순간에 맞는
안내를 열어 그대로 따른다 — 안내의 상대 경로는 그 안내가 든 폴더에서 읽는다.

| 지금 하려는 것 | 열 안내(`upstream/skills/…`) |
|---|---|
| 말로 된 물음을 SQL 로 짠다 · 느린 SQL 을 고친다 | `write-query/GUIDE.md` · 방언과 꼴은 `sql-queries/GUIDE.md` |
| 처음 보는 표 · 파일의 꼴 · 빈 값 · 이상한 값을 본다 | `explore-data/GUIDE.md` |
| 「왜 늘었나 · 줄었나」 · 기간 · 묶음 견주기 · 계획 대비 실적 | `analyze/GUIDE.md` · 셈의 방법은 `statistical-analysis/GUIDE.md` |
| 계획 · 전기와의 차이를 단가 · 물량 · 구성 같은 동인으로 가르고, 짚을 차이를 골라 설명 글과 폭포 차트로 낸다 | `variance-analysis/GUIDE.md` |
| 분석 숫자를 사람에게 내보이기 전 | `validate-data/GUIDE.md` |
| 차트 하나를 그린다 | `create-viz/GUIDE.md` · 고르는 법은 `data-visualization/GUIDE.md` |
| 여러 차트 · 거르개를 든 대시보드(HTML 한 파일) | `build-dashboard/GUIDE.md` |

안내에 적힌 슬래시 명령(`/analyze` 따위)은 그 이름의 안내를 열어 따르는 것으로 한다.

## 데이터는 회사 손에서 받는다

안내가 「연결된 data warehouse」에 묻는 자리는 아래 손이 맡는다. 그 손의 스킬이 든 차례를 먼저 따른다.

- SAP 의 손익 · 원가 · 구매 · 재고 · 판매 숫자 — 스킬 bi-matrix-data(계획 · 목표처럼 문서에 든 숫자를 원장에 넣어 견주는 것도 그 스킬)
- 내화물 MES 의 실적 · 재고와 품질관리 검사실적 — 스킬 refractory-data
- 문서함(ECM)의 엑셀 · 문서 — 스킬 company-ecm 의 `read <열쇠>`
- 그 밖에 이 PC 에 있는 CSV · 엑셀 — pandas 로 읽는다

## 우리 자리에서 다르게 하는 것

- **데이터 손이 내는 표지** — 회사 손의 답이 단 표지(안 받은 기간 `missing` · 마감 전 달 · 검사가 아직 붙는 날 `filling` · 섞인 합 `mixed`)는 `validate-data/GUIDE.md` 의 완결성 · 덜 찬 기간 점검을 손이 먼저 잰 것이다. 숫자를 낼 때 그 표지를 답에 함께 싣는다
- **차이 문턱** — `variance-analysis/GUIDE.md` 의 문턱 표(계획 대비 10% 따위)는 미국 실무의 예시 값이다. 사용자가 댄 문턱이나 사규(스킬
  company-regulation)의 기준이 있으면 그 값을 대고, 없으면 그 표를 쓰되 예시 값이라고 말한다
- **차트 글꼴** — 한글이 든 matplotlib · seaborn 차트는 글꼴을 한글 글꼴로 정한다(Windows 는 `Malgun Gothic`). 정하지 않으면 한글이
  네모로 깨진다. 음수 축의 빼기표가 깨지면 matplotlib 설정의 유니코드 빼기표를 끈다
- **보고 속의 차트** — 덱 · 엑셀에 들 차트는 그 매체의 차트로 짓는다 — 여기서는 차트 종류(`data-visualization/GUIDE.md` 로 고른다)와 검증을 지난
  숫자 표까지 내고, 사람이 고칠 수 있는 차트로 짓는 것은 그 매체의 스킬이다(덱은 deck-build · 엑셀은 report-plan). 그림 파일은 워드 · PDF 처럼 제
  차트가 없는 매체와, 그 매체의 차트로는 안 되는 그림(열지도 · 관리도 · 산점 행렬)에만 짓고 숫자 표를 곁에 둔다
