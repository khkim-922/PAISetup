# 출처

| 받은 것 | 자리 | 판 · 라이선스 |
|---|---|---|
| Anthropic 공식 data 플러그인의 스킬 아홉 | `upstream/skills/<스킬>/GUIDE.md`(상류 `data/skills/<스킬>/SKILL.md`) | `upstream/UPSTREAM` 의 커밋 · Apache-2.0(`upstream/LICENSE`) |
| Anthropic 공식 finance 플러그인의 variance-analysis | `upstream/skills/variance-analysis/GUIDE.md`(상류 `finance/skills/variance-analysis/SKILL.md`) — 원장의 수량 · 금액 짝 위에서 차이를 동인으로 가르는 안내가 data 의 안내에 없다 | 같은 커밋 · 같은 Apache-2.0 글(`finance/LICENSE`) |
| data 플러그인의 커넥터 안내 | `upstream/CONNECTORS.md` — 안내들이 `../../CONNECTORS.md` 로 가리켜 플러그인 꼴 그대로 둔다 | 같음 |

상류는 `anthropics/knowledge-work-plugins` 이고, 받고 다시 받는 일은 `scripts/vendor-anthropic-skills.sh data` 가 한다(그 머리가 차례를 든다).
`upstream/` 은 손으로 고치지 않는다 — 상류 판 위의 고침은 그 스크립트의 고침 파일로만 얹는다.

## 받지 않은 것

- `data-context-extractor` — 회사 데이터 스킬을 새로 지어 내주는 스킬이다. 원장 목록 · 열 뜻은 bi-matrix-data 의 원장 정의와 목록이
  이미 들어 자리가 겹치고, 지을 스킬의 `SKILL.md` 를 이름으로 가리켜 `GUIDE.md` 로 바꾸는 받기와도 안 맞는다
- 플러그인의 커넥터 선언(`.mcp.json`) — Snowflake · BigQuery 같은 바깥 창고를 잇는다. 회사 숫자는 회사 손(bi-matrix-data ·
  refractory-qm-data · refractory-mes-data · company-ecm)이 받아, 문 스킬의 「데이터는 회사 손에서 받는다」가 그 자리를 맡는다
- 플러그인의 슬래시 명령 꼴 — 이름이 같은 안내를 여는 것으로 대신한다
- finance 플러그인의 나머지(결산 · 분개 · 대사 · 재무제표 · SOX 감사) — 재무팀의 일이고, 미국 회계 기준 · SOX 가 몸통이라 한국 기준으로
  바꿔 대야 한다

## 깔리는 것

안내가 부르는 파이썬 꾸러미(pandas · matplotlib · seaborn · plotly)는 `.claude/tools.global.conf` 가 선언하고 설치가 깐다.

## 회사에서 잴 것

- `build-dashboard` 가 부르는 Chart.js 는 jsdelivr CDN 에서 싣는다 — 회사 망의 PC 에서 그 대시보드를 열어 차트가 뜨나 본다. 안 뜨면
  Chart.js 파일을 곁에 두고 싣게 하는 고침을 받기 스크립트의 고침 파일로 얹는다
- 한글 글꼴(`Malgun Gothic`)로 그린 matplotlib 차트가 회사 PC 에서 네모 없이 나오나 본다
