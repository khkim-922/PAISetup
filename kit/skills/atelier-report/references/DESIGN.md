# 아뜰리에 손의 짜임 — 사람의 동작마다 어느 서버 문을 밟나

`scripts/` 를 고치기 전에 읽는다. 부르는 꼴 · 인자는 `atelier.py --help` 가, 종료 값은 `stop.py` 머리말이, 조각마다의 계약은 그 파일들의 머리말이,
빌린 서버 계약과 회사에서 잴 것은 `SOURCES.md` 가 든다.

손이 하는 일 — 이 PC 의 글 · 파일 · 사람의 말을 아뜰리에 서버(`/api/*`)가 받는 꼴로 바꿔 그 문을 밟고, 서버가 지은 판을 이 PC 의
HTML 파일로 받아 다음 손(메일 손 · 사람)에게 건넨다. 판단(디자인이 어울리나 · 지면이 섰나)은 서버의 모델과 사람이 하고, 손은 문을
고르고 말을 옮긴다.

## 사람의 동작 → 서버 문 → 손가락

아뜰리에 화면(`app/static/app.js`)이 사람에게 내미는 동작과, 그 동작이 밟는 서버 문(`docs/reference/http-api.md` §2 · §5)을 나란히
놓은 표다(atelier f94961b1 판). 관리자 축(`/api/admin/*` · 관리자 화면)은 사내 동료가 쓰는 손이 아니라 뺐다.

| 사람의 동작(화면) | 서버 문 | 손가락 · 화면에 남김(까닭) |
|---|---|---|
| 디자인 목록 · 어울림 보기 | `GET /api/designs` | `designs` |
| 문서함 · 판 목록 보기 | `GET /api/docs` | `docs` · `docs <문서>`(그 문서의 판 줄) |
| 판 하나 받기 · 옛 판 보기 | `GET /out/<문서>/v<N>.html` | `fetch` · `fetch --version N` · 받은 파일을 브라우저로 띄우기는 `fetch --show` |
| 장표 판을 PDF 로 받기 | `GET /out/<문서>/v<N>.pdf` | 판을 받는 손(`make` · `fix` · `autofix` · `fetch`)이 장표 판이면 곁에 함께 받는다 — 장표는 메일 본문에 못 실어 PDF 를 첨부로 보낸다 |
| 추천 받기 | `POST /api/advise` | `make`(디자인을 안 짚었을 때 그 안의 걸음) |
| 디자인 골라 만들기 | `POST /api/render`(`design`) | `make --design <slug>` |
| 변형 다이얼 · 이모지 | 같은 문의 `transform_dial` · `emoji` | `make --dial` · `make --no-emoji` |
| 완성 HTML 갈아입히기 · 지은 판의 디자인만 바꾸기(「다른 디자인 → 새 문서」) | 같은 문의 `redress` | `make --source-file <x.html>` · 이 서버의 문서면 `make --from-doc <문서> [--from-version N] --design <slug>` |
| 원문 첨부(엑셀 · PPT · PDF) | 같은 문의 `files[]` | `make --attach` — 원본 바이트로 싣고 갈래는 서버가 매긴다 |
| 첨부 검수(뽑힌 글자를 지면에서 고치기) | `POST /api/doctext` | 화면 — 사람이 뽑힌 글자를 보고 고치는 일이라 손이 대신 정할 것이 없다 |
| 참고 그림(모양만 따오기) · 선반 | 같은 문의 `refs` | 화면 — 어느 그림의 무엇을 따올지는 사람이 지면을 보며 고른다 |
| 세이프모드 · 움직임 끔 | 같은 문의 `mode`(모드 낱말) | 화면 — 손은 몸통 셋(사내 메일 본문 `mail` · 브라우저 판 `web` · A4 가로 장표 `deck`)만 짓는다 |
| 설계 → 설계 검토 → 상담(의견만 묻기) | `/api/plan` · `/api/plan/stream` · `/api/plan-review` | 화면 — 설계서를 사람이 읽고 판정하는 자리가 이 걸음의 몫이다 |
| 자체 점검 | `POST /api/selfcheck` | `make` 의 끝 걸음 |
| 말로 고치기(반영) · 바뀐 원문 · 그림 싣기 | `POST /api/patch`(`thread` · `go` · `files[]` · `files[].at`) | `fix --ask` · `--attach 파일[@after=글자]` — 그림 자리는 그 판의 `blocks` 에서 글자 하나로 찾는다 |
| 말로 묻기만(상담) | 같은 문, `go` 없음 | 화면 — 답을 읽고 다음 손을 고르는 것이 사람 몫이다 |
| 판에서 글자 직접 고치기 | `POST /api/fix/page` → `/api/patch`(`edits`) | 손에 없다 — 글자는 최신 판이 있는 자리를 직접 고친다(SKILL.md 「확인 · 고치기」) |
| 그림 크기 · 옮기기 · 빼기 | `POST /api/fix/page`(판 읽기) → `/api/fix/figures`(`fig_ops`) | `fix --figure` — 모델이 안 돈다 |
| 만든 뒤 다듬기 둘의 설명 | `GET /`(화면 — 자체점검 · 알아서 고치기 스위치의 이름과 풍선말) | `about` — 맡기는 자리에서 사람에게 옮길 말의 원본 |
| 알아서 고치기 | `POST /api/autofix` | `autofix` — 맡기는 자리에서 사람이 이어 돌리라 했을 때와 화면이 뜬 뒤 시킬 때만 |
| 역제안 · 착지 확인 · 행방 판정(따로) | `/api/suggest` · `/api/recheck` · `/api/judge` | 화면 — 결과를 사람이 지면을 보며 판정하는 일이라 모델 혼자 돌리면 판정 자리가 빈다 |
| 디자인 짓기(뽑기 · 재컨셉) · 내 디자인 등록 · 공개 · 걷기 | `/api/extract` · `/api/reconcept` · `/api/my/*` | 화면 — 같은 까닭 |
| 구독 로그인(이 PC 의 Claude · 내 Copilot) | `POST /api/cli-login` · `/api/copilot-login` | 화면 — 로그인은 사람이 그 창에서 한다 |
| 문서 지우기 | `POST /api/doc/discard` | `discard` — 미리 보고 열쇠로 지운다. 판 하나 걷기는 화면 |
| 화면 열기(고치기 화면 · 첫 화면) | `POST /api/handoff`(화면은 `/api/handoff/take`) | `open` |
| (화면 밖) 이 PC 의 서버 띄우기 | 서버 프로세스 · `GET /api/status` 로 떴나 | `serve` — `ATELIER_URL` 이 이 PC 일 때만 |

`make --from-doc` 은 그 문서의 판(`--from-version` · 없으면 최신)을 받아 갈아입히기로 **새 문서**를 짓는다 — 화면의 「다른 디자인 → 새
문서」도 지금 보는 판을 갈아입히기에 담아 새 문서를 낳고, `doc` 을 실은 렌더는 문서 이름표의 디자인 · 모드를 안 바꿔 옛 디자인
이름 아래 새 디자인의 판이 서기 때문이다.

## 짜임 — 명령 열 · 속 파일 여섯

바깥에 닿는 것은 `door`(서버 · 자격의 키를 든 환경값) · `source`(이 PC 의 파일 · 자리 값) · `local`(포트와 서버 프로세스)뿐이고, `resolve` 는 서버가 낸 목록에 대어 가리기만 한다 — 파일 목록과 기대는 방향은 아래 조각의 지도가 싣는다.

- **회사 안팎이 한 손이다** — 서버 주소 · 갈래 · 모델 · 키는 환경값이 가르고(비면 `door.py` 의 기본값), 회사 밖에서 갈리는 것은 둘뿐이다:
  서버가 이 PC 라 안 떠 있을 수 있고(`serve` 가 띄운다 — 다른 명령이 이 PC 의 서버에 못 닿으면 「다음:」 줄이 `serve` 를 낸다), 회사
  메일이 없다(자리 값 `PAISETUP_SITE=outside` 면 「다음:」 줄이 메일 명령 대신 HTML 경로 — 장표면 PDF 경로 — 를 건네라고 한다)

- **부른 앱의 자격으로 간다** — 회사 키의 환경값은 거둬지거나 한도가 0 이 된 뒤에도 남아, 값이 있나만 보면 Copilot 앱에서 시킨 일이 죽은
  키로 간다. 그래서 사람이 짚은 갈래(`ATELIER_REPORT_PROVIDER`) → Copilot 앱의 표지 → 든 키의 차례로 고른다. 표지가 둘이면 안쪽 앱을
  못 갈라 든 키로 고른다. 키가 없거나 거절돼도 다른 갈래로 안 넘어간다 — 무엇으로 결제되나가 사람 모르게 바뀐다. 막힌 갈래와 바꾸는
  법을 말하고 멈춘다
- **사람 말 → slug 는 코드가 안 한다** — 서버의 디자인 목록에 사람 이름표가 없어(slug · 설명 · 어울림뿐) 음역 · 사전을 지으면 그것이
  손사본이 된다. 모델이 `designs` 를 보고 고르고, `design_slug` 는 목록에 있나만 가려 없으면 가까운 후보로 멈춘다
- **그림 손질은 그 판 위에서** — 블록 번호와 그림 형편은 판마다 갈려, `fix --figure` 는 늘 최신 판의 고침 틀을 받아 손질을 짓고 같은
  판 번호로 그림 문에 보낸다. 말로 고치기가 함께 오면 그림 문이 먼저다(서버 계약 — 그림 문이 낸 판 위에서 말로 고친다)
- **지우기는 미리 보기 뒤 열쇠로** — 열쇠는 문서 · 판 수 · 최신 판 시각에서 지어, 미리 본 뒤 판이 늘면 같은 인자로 다시 불려도
  열쇠가 스스로 낡는다

## 남는 이름 — 남이 읽는다

| 이름 | 읽는 쪽 |
|---|---|
| `make` 와 `--source-file` · `--mode` | 이 스킬 SKILL.md(`scripts/skill-map.py --check` 가 잰다) |
| 답 줄머리 `HTML:` · `화면:` · `다음:` · `못 했다:` | 모델 |
| 종료 값 0 · 1 · 2 | 모델 |
| 환경값 `ANTHROPIC_AUTH_TOKEN` · `PAISETUP_SITE` | 설치기(PAISetup `install.ps1`)가 자리마다 심는다 |
| 환경값 `ATELIER_URL` · `ATELIER_REPORT_PROVIDER` · `ATELIER_REPORT_MODEL` · `CLAUDE_CREDIT_API_KEY` | 사람이 기본값(`door.py`)과 다른 서버 · 갈래 · 모델 · 내 키를 쓸 때 준다 |
| 환경값 `ATELIER_COPILOT_TOKEN` · `COPILOT_GITHUB_TOKEN` · `GH_TOKEN` | 「내 Copilot 구독」 갈래에 싣는 GitHub 토큰(앞의 것이 우선) — Copilot Desktop 은 앱에서 고른 계정의 `GH_TOKEN` 을 프로세스에 자동 주입하고, 명시 덮어쓰기는 `ATELIER_COPILOT_TOKEN` 에 심는다 |
| 환경값 `COPILOT_AGENT_SESSION_ID` · `COPILOT_CLI` · `CLAUDECODE` · `CODEX_THREAD_ID` | 부른 앱이 제가 띄운 명령에 심는 표지 — 갈래를 안 짚은 자리의 갈래를 `door.default_provider` 가 여기서 고른다 |
| 환경값 `ATELIER_REPO`(없으면 `~/repos/atelier`) | 사람이 아뜰리에 저장소를 다른 자리에 둘 때 준다 |
| 받은 HTML 의 자리 `<임시>/atelier-report/<문서>-v<N>.html` · 장표 판의 PDF 는 곁의 `.pdf` | 메일 손 `draft … --html-file`(장표는 `--attach`)에 사람 · 모델이 넘긴다 |

## 조각의 지도

아래는 코드에서 뽑은 지도다 — 표의 문장은 그 모듈 머리말의 첫 문장이라, 문장을 고치려면 머리말을 고치고 다시 짓는다.

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `atelier.py` · 입구 | 아뜰리에 손의 명령 — 사람의 동작 하나에 명령 하나로, 곁의 손가락(문 · 파일 · 사람 말 가리기)을 엮어 사내 아뜰리에로 보고를 짓고 고친다. | `door` · `local` · `resolve` · `source` · `stop` | — |
| `door.py` | 아뜰리에 서버의 문 — 문 하나에 조각 하나로, 자격 머리를 실어 두드리고 답을 낸다. | `stop` | — |
| `local.py` | 이 PC 의 아뜰리에 서버 — 포트가 열리나 재고, 아뜰리에 저장소의 파이썬으로 서버를 떼어 띄워 답할 때까지 기다린다. | `stop` | — |
| `resolve.py` | 사람 말을 서버가 받는 꼴로 — 디자인 이름 · 지면 · 다이얼 · 문서 · 판 번호 · 그림 손질을 서버가 낸 목록에 대어 가린다. | `stop` | — |
| `source.py` | 이 PC 의 파일 — 원문 글 · 그림 · 첨부를 서버가 받는 꼴로 읽고, 서버가 지은 판을 임시 폴더에 쓴다. | `stop` | — |
| `stop.py` | 아뜰리에 손의 멈춤 — 종료 값 하나와 사람에게 할 말 · 다음 걸음 한 줄을 든 예외다. | — | — |
<!-- /drawn:piece-map -->
