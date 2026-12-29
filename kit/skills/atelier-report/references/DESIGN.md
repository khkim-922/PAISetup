# 아뜰리에 손의 짜임 — 사람의 동작마다 어느 서버 문을 밟나

`scripts/` 를 고치기 전에 읽는다. 부르는 꼴 · 인자는 `atelier.py --help` 가, 종료 값은 `stop.py` 머리말이, 조각마다의 계약은 그 파일들의 머리말이,
빌린 서버 계약과 회사에서 잴 것은 `SOURCES.md` 가 든다.

손이 하는 일 — 이 PC 의 글 · 파일 · 사람의 말을 아뜰리에 서버(`/api/*`)가 받는 꼴로 바꿔 그 문을 밟고, 서버가 지은 판을 이 PC 의
HTML 파일로 받아 다음 손(메일 손 · 사람)에게 건넨다. 판단(디자인이 어울리나 · 지면이 섰나)은 서버의 모델과 사람이 하고, 손은 문을
고르고 말을 옮긴다.

## 사람의 동작 → 서버 문 → 손가락

아뜰리에 화면(`app/static/app.js`)이 사람에게 내미는 동작과, 그 동작이 밟는 서버 문(`docs/reference/http-api.md` §2 · §5)을 나란히
놓은 표다(atelier dda75154 판). 관리자 축(`/api/admin/*` · 관리자 화면)은 사내 동료가 쓰는 손이 아니라 뺐다.

| 사람의 동작(화면) | 서버 문 | 손가락 · 화면에 남김(까닭) |
|---|---|---|
| 디자인 목록 · 어울림 보기 | `GET /api/designs` | `designs` |
| 문서함 · 판 목록 보기 | `GET /api/docs` | `docs` · `docs <문서>`(그 문서의 판 줄) |
| 판 하나 받기 · 옛 판 보기 | `GET /out/<문서>/v<N>.html` | `fetch` · `fetch --version N` · 받은 파일을 브라우저로 띄우기는 `fetch --show` |
| 장표 판을 PDF 로 받기 | `GET /out/<문서>/v<N>.pdf` | 판을 받는 손(`make` · `fix` · `autofix` · `fetch`)이 장표 판이면 곁에 함께 받는다 — 장표는 메일 본문에 못 실어 PDF 를 첨부로 보낸다 |
| 내 메일로 보내기 | `POST /api/mail` | 손에 없다 — 메일의 짜임은 스킬 company-mail 이 들고 앱도 거기서 받는다. 받은 판을 그 스킬의 `to-me --page <형태>` 로 넘긴다(「다음:」 줄이 명령을 든다) |
| 지난번처럼 — 같은 꼴의 지난 글과 남긴 말 보기 · 이번에 빼기 · 다른 글이라 하기 | `POST /api/again/find` → 렌더의 `kept[]` · `again` | `about --source-file` 이 보이고 `make` 가 싣는다 · `--without` · `--apart` · 지난 글을 짚으면 `--like <문서>` |
| 「다음에도 이렇게」 남기기 | `POST /api/again/keep` | `keep` |
| 남긴 말 고치기 · 지우기 · 글째 잊기 | `/api/again/edit` · `drop` · `forget` | 화면 — 되돌릴 수 없어 사람이 목록을 보며 한다 |
| 추천 받기 | `POST /api/advise` | `make`(디자인을 안 짚었을 때 그 안의 걸음) |
| 디자인 골라 만들기 | `POST /api/render`(`design`) | `make --design <slug>` |
| 변형 다이얼 · 이모지 | 같은 문의 `transform_dial` · `emoji` | `make --dial` · `make --no-emoji` |
| 완성 HTML 갈아입히기 · 지은 판의 디자인만 바꾸기(「다른 디자인 → 새 문서」) | 같은 문의 `redress` | `make --source-file <x.html>` · 이 서버의 문서면 `make --from-doc <문서> [--from-version N] --design <slug>` |
| 원문 첨부(엑셀 · PPT · PDF) | 같은 문의 `files[]` | `make --attach` — 원본 바이트로 싣고 갈래는 서버가 매긴다. 잠긴(DRM) 문서만 `GET /api/pcread` 로 읽을 코드를 받아 이 PC 에서 읽는다 |
| 첨부 검수(뽑힌 글자를 지면에서 고치기) | `POST /api/doctext` | 화면 — 사람이 뽑힌 글자를 보고 고치는 일이라 손이 대신 정할 것이 없다 |
| (사람이 안 누른다) 화면에 붙인 잠긴 문서를 이 PC 에서 읽기 · 고칠 지면을 이 PC 에서 찍기 | `POST /api/pc/next` · `beat` · `done` | 손에 없다 — 늘 떠 있는 `pc_reader.py` 가 묻고 한다 |
| 참고 그림(모양만 따오기) · 선반 | 같은 문의 `refs` | 화면 — 어느 그림의 무엇을 따올지는 사람이 지면을 보며 고른다 |
| 세이프모드 · 움직임 끔 | 같은 문의 `mode`(모드 낱말) | 화면 — 손은 몸통 셋(사내 메일 본문 `mail` · 브라우저 판 `web` · A4 장표 `deck`)과 세로 장표(`deck-tall`)만 짓는다 |
| 설계 → 설계 검토 → 상담(의견만 묻기) | `/api/plan` · `/api/plan/stream` · `/api/plan-review` | 화면 — 설계서를 사람이 읽고 판정하는 자리가 이 걸음의 몫이다 |
| 자체 점검 | `POST /api/selfcheck` | `make` 의 끝 걸음 |
| 말로 고치기(반영) · 바뀐 원문 · 그림 싣기 | `POST /api/patch`(`thread` · `go` · `files[]` · `files[].at`) | `fix --ask` · `--attach 파일[@after=글자]` — 그림 자리는 그 판의 `blocks` 에서 글자 하나로 찾는다 |
| 말로 묻기만(상담) | 같은 문, `go` 없음 | 화면 — 답을 읽고 다음 손을 고르는 것이 사람 몫이다 |
| 판에서 글자 직접 고치기 | `POST /api/fix/page` → `/api/patch`(`edits`) | 손에 없다 — 글자는 최신 판이 있는 자리를 직접 고친다(SKILL.md 「확인 · 고치기」) |
| 그림 크기 · 옮기기 · 빼기 | `POST /api/fix/page`(판 읽기) → `/api/fix/figures`(`fig_ops`) | `fix --figure` — 모델이 안 돈다 |
| 만든 뒤 다듬기 둘의 설명 | `GET /`(화면 — 자체점검 · 알아서 고치기 칸의 이름과 곁말) | `about` — 맡기는 자리에서 사람에게 옮길 말의 원본 |
| 알아서 고치기 | `POST /api/autofix` | `autofix` — 맡기는 자리에서 사람이 이어 돌리라 했을 때와 화면이 뜬 뒤 시킬 때만 |
| 역제안 · 착지 확인 · 행방 판정(따로) | `/api/suggest` · `/api/recheck` · `/api/judge` | 화면 — 결과를 사람이 지면을 보며 판정하는 일이라 모델 혼자 돌리면 판정 자리가 빈다 |
| 디자인 짓기(뽑기 · 재컨셉) · 내 디자인 등록 · 공개 · 걷기 | `/api/extract` · `/api/reconcept` · `/api/my/*` | 화면 — 같은 까닭 |
| 구독 로그인(이 PC 의 Claude · 내 Copilot) | `POST /api/cli-login` · `/api/copilot-login` | 화면 — 로그인은 사람이 그 창에서 한다 |
| 짓기 전에 「모두에게 · 나만」 고르기 | 렌더의 `private` | `make --share me` — 지은 뒤 비공개 문을 한 번 더 밟는다 |
| 비공개로 내리기 · 공개하기 | `POST /api/doc/private` | `share <문서> me` · `share <문서> all` |
| 문서 지우기 | `POST /api/doc/discard` | `discard` — 미리 보고 열쇠로 지운다. 판 하나 걷기는 화면 |
| 화면 열기(고치기 화면 · 첫 화면) | `POST /api/handoff`(화면은 `/api/handoff/take`) | `open` · 새 판을 세운 `make` · `fix` · `autofix` 의 끝 걸음(`--no-open` 이면 안 띄운다) |
| (화면 밖) 이 PC 의 서버 띄우기 | 서버 프로세스 · `GET /api/status` 로 떴나 | `serve` — `ATELIER_URL` 이 이 PC 일 때만 |

`make --from-doc` 은 그 문서의 판(`--from-version` · 없으면 최신)을 받아 갈아입히기로 **새 문서**를 짓는다 — 화면의 「다른 디자인 → 새
문서」도 지금 보는 판을 갈아입히기에 담아 새 문서를 낳고, `doc` 을 실은 렌더는 문서 이름표의 디자인 · 모드를 안 바꿔 옛 디자인
이름 아래 새 디자인의 판이 서기 때문이다.

## 짜임 — 명령 열둘 · 속 파일 아홉 · 늘 떠 있는 손 하나

바깥에 닿는 것은 `door`(서버 · 자격의 키를 든 환경값) · `source`(이 PC 의 파일 · 자리 값) · `local`(포트와 서버 프로세스) · `kit`(서버에서 받은 코드를 돌리는 프로세스 — `locked` 는 그것으로 이 PC 의 오피스를, `eye` 는 브라우저를 띄운다) · `pc_reader`(작업 스케줄러)뿐이고, `resolve` 는 서버가 낸 목록에 대어 가리기만 한다 — 파일 목록은 `../scripts/README.md` 가 싣는다.

- **회사 안팎이 한 손이다** — 서버 주소 · 갈래 · 모델 · 키는 환경값이 가르고(비면 `door.py` 의 기본값), 회사 밖에서 갈리는 것은 둘뿐이다:
  서버가 이 PC 라 안 떠 있을 수 있고(`serve` 가 띄운다 — 다른 명령이 이 PC 의 서버에 못 닿으면 「다음:」 줄이 `serve` 를 낸다), 회사
  메일이 없다(자리 값 `PAISETUP_SITE=outside` 면 「다음:」 줄이 메일 명령 대신 HTML 경로 — 장표면 PDF 경로 — 를 건네라고 한다)

- **잠긴 문서는 부른 사람의 PC 가 읽는다** — 서버가 열면 서버 PC 에 로그온한 사람의 권한으로 열린다. 읽는 코드는 서버의 것을 받아 그대로
  돌려, 어디서 읽든 같은 글이 나온다. 못 읽으면 원본을 대신 보내지 않고 까닭을 말하며 멈춘다. `fix --attach` 는 그림을 안 싣는다 —
  읽은 글의 그림 번호가 이미 선 문서의 그림 번호와 겹친다
- **화면에 붙인 잠긴 문서는 늘 떠 있는 손이 읽는다** — 브라우저는 이 PC 의 오피스를 못 부른다. 설치가 스킬을 놓은 뒤 `pc_reader.py adopt` 를
  불러 로그인할 때 뜨는 작업을 건다. 오피스를 띄우므로 로그인한 사람의 화면 세션에서 돌고, 일이 없으면 서버가 정한 사이마다 묻기만 한다.
  서버는 화면과 이 손을 PC 의 주소로 짝짓는다. 스킬 파일이 바뀌거나 걷히면 스스로 물러나고, 작업이 새 판을 다시 띄운다
- **고칠 지면도 그 손이 찍는다** — 고치기 문들은 모델을 부르기 전에 지면을 그림으로 찍는데, 서버 한 대가 모두의 몫을 찍으면 줄이 선다. 찍는
  코드도 서버의 것을 받아 돌려 어디서 찍든 같은 그림이다. 부품(파이썬 `playwright` · `Pillow`)이 없으면 물을 때 그렇다고 말해 일감을 안 받고,
  찍다 넘어지면 까닭을 돌려준다 — 두 경우 다 서버가 찍는다. 문서와 달리 권한이 안 걸린 일이라 대신해도 된다
- **부른 앱의 자격으로 간다** — 회사 키의 환경값은 거둬지거나 한도가 0 이 된 뒤에도 남아, 값이 있나만 보면 Copilot 앱에서 시킨 일이 죽은
  키로 간다. 그래서 사람이 짚은 갈래(`ATELIER_REPORT_PROVIDER`) → Copilot 앱의 표지 → 든 키의 차례로 고른다. 표지가 둘이면 안쪽 앱을
  못 갈라 든 키로 고른다. 키가 없거나 거절돼도 다른 갈래로 안 넘어간다 — 무엇으로 결제되나가 사람 모르게 바뀐다. 막힌 갈래와 바꾸는
  법을 말하고 멈춘다
- **남긴 말은 서버가 저절로 안 싣는다** — 렌더에 `kept` 로 온 것만 봉투에 들어, 손이 찾아 싣지 않으면 화면에서 「다음에도 이렇게」 한 말이
  대화로 지은 글에서 말없이 빠진다. 그래서 `make` 가 늘 찾아 싣고 무엇을 실었나를 한 줄로 낸다. 찾는 문이 없는 옛 서버에서는 없는 것으로
  지나가고, 못 찾아봤으면 그 말만 하고 짓는다
- **새 판은 서버의 고치기 화면으로 보인다** — 받은 HTML 파일이나 `/out/…` 지면이 아니라 넘김 표로 여는 문서함의 그 문서다. 사람이 거기서 보고
  바로 고친다. 부를 때마다 새 탭이 뜬다 — 앞서 뜬 탭은 제 판에 머물러 새 판을 안 보이고, 그 탭에는 저장 안 한 고침이 들었을 수 있어 밀어내지
  않는다. 못 띄워도 판은 섰으니 명령은 성공이고, 여는 명령(`open`)을 「다음:」 줄이 든다. 안 바뀐 판은 안 띄운다
- **비공개는 키가 있어야 보인다** — 비공개 문서는 키 없는 부름에 목록에도 없고 판도 404 라, 판을 받는 손은 문서함 줄의 `private` 을 보고 자격을
  싣는다. `make --from-doc` 은 바탕 문서를 렌더의 `from` 에 실어, 비공개 문서의 글이 새 문서로 모두에게 서지 않게 한다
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
| `pc_reader.py adopt` 와 끝 줄 `[읽는 손 — …]` · 작업 이름 `atelier-pc-reader` · `%LOCALAPPDATA%\atelier-pc-reader` | 설치기(PAISetup `install/lib/mail-tasks.ps1` · 걷어내기 표 `install/tables.ps1`) |
| 받은 HTML 의 자리 `<임시>/atelier-report/<문서>-v<N>.html` · 장표 판의 PDF 는 곁의 `.pdf` | 메일 손의 `to-me --page` · `draft …`(문서는 `--html-file`, 웹페이지 · 장표는 `--picture` 와 `--attach`)에 사람 · 모델이 넘긴다 |

## 조각의 지도

파일마다 맡은 일과 거기서 바꾸는 값은 `../scripts/README.md` 가 든다 — 코드의 머리말 첫 문장과 값 옆의 주석에서 뽑은 지도라, 문장을 고치려면 머리말을 고치고 다시 짓는다.
