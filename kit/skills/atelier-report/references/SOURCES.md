# 출처 — 아뜰리에 손

밖의 표준을 빌리지 않았다 — 아뜰리에는 사내 앱이라 공개 스킬 · 명세가 없다. 서버의 문은 아뜰리에 저장소의 `docs/reference/http-api.md`
(진본은 `app/server.py`)에서, 사람의 동작은 화면 `app/static/app.js` 에서 읽었다. 손이 어느 동작을 어느 문으로
하나는 곁의 `DESIGN.md` 가 든다.

## 빌린 것

- 문의 몸통 · 답의 칸 — `/api/designs` · `/api/docs` · `/api/status`(`creds_headers` · `providers` · `dial` · `mode_words` · `set_head` · `recheck_settled` · `attach.figure_token`) · `/api/advise`(`source` · `single` · `extra` → `reply` · `reading` 의 `situation` · `unsaid`) ·
  `/api/again/find`(`source` 나 `doc` → `kind` · `words[]` · `said[]` · `last` · `same[]`) · `/api/again/keep`(`doc` · `text` · `was`) ·
  `/api/plan`(렌더와 같은 몸통 → `plan` · `doc` · `dry_run`) · `/api/doctext`(`files[]` → `files[].text`) · `/api/recheck`(`doc` · `version` · `ask` → `reply`) ·
  `/api/render`(설계의 `doc` · `thread` · `reply` 와 `kept[]` · `again` · `design` · `mode` · `extra` · `emoji` · `transform_dial` · `redress` · `files[]` · `private` · `from[]` · `promise` · `situation`) · `/api/selfcheck` ·
  `/api/patch`(`thread` · `go` · `stand_in` · `version` · `files[]` · 그림의 `at` — 이름 · 갈래는 `/api/render` 의 `files[]` 와 같다 · 그림은 판이 설 때 본문 그림으로 등록되고 `at` 에는 `version` 이 따른다) · `/api/fix/page` · `/api/fix/figures`(`fig_ops`) · `/api/doc/discard` · `/api/doc/private`(`doc` · `private`) · `/api/handoff` · `/api/autofix`(답의 `version` · `suggested[]` 나 `reply`) ·
  `/out/<문서>/v<N>.html`(`?download` 면 글꼴 · 라이브러리가 속에 든 파일) · 장표 판의 `/out/<문서>/v<N>.pdf`(못 찍으면 503 과 까닭). 칸 이름은 `scripts/door.py` 한 파일에만 선다 — 저쪽 계약이 바뀌면 거기를 고친다
- 지면 이름 — atelier `app/config.py` 의 `MODE_NAMES`(웹 · 메일 · 장표)와 `MODE_SEP`, 추천이 방향을 붙여 부르는 이름(세로장표)은 `prompts/advise-system.md` 의 답 꼴. 손으로 따라간다 — `scripts/resolve.py` 의 `ADVICE_PAGE`
  가 그 표를 뒤집어 들고, 추천 줄의 지면 칸과 `--mode` 의 받는 값이 그 표에서 나온다. 저쪽이 지면을 더하면 여기 한 줄을 더한다
- 기능의 이름과 설명 — 화면(`GET /` · atelier `app/static/index.html`)에서 이름(`<b>`)과 곁말(`<small>`)이 선 칸 · 단추를 `scripts/screen.py` 가 통째로 읽는다. 손으로
  따라가는 것은 칸의 열쇠와 우리 명령의 짝(`HANDS`)뿐이고, 저쪽이 열쇠를 바꾸면 `features` 가 「지금 화면에 없는 칸」으로 그 이름을 댄다
- 원문구조의 이름과 설명 — 같은 화면의 `#diallabel`(이름)과 그 뒤의 글(설명)과 화면 스크립트 `app/static/app.js` 의 `DIALTIP` 표
  (단 열쇠 → 곁말). 단 이름과 지면마다의 시작값은 `/api/status` 의 `dial` 이다. 저쪽이 이름을 바꾸면 그 줄만 「설명을 못 읽었다」로 선다
- 추천의 까닭과 상황을 렌더에 싣는 꼴 — `app/static/app.js` 의 `advicePick`. 추천이 말한 형태로 지을 때만 싣고, 상황 뒤에 「안 적힌 것」을 잇는다.
  손으로 따라간다(`scripts/door.py` 의 `advise` · `scripts/resolve.py` 의 `promise`)
- 추천 줄의 꼴 — atelier `app/static/app.js` 의 `adviceRows`. 손으로 따라간다 — 저쪽 지시문
  (`prompts/advise-system.md` 「어떻게 답하나」)과 정규식이 바뀌면 `scripts/resolve.py` 를 고치고, 저쪽 곁말이 이 자리를 가리킨다.
  이름은 디자인 목록과 대조해 없는 것은 버린다(저쪽 난간 그대로). `변형:` 줄은 같은 파일의 `autoDial`
  꼴이다 — 낱말은 `/api/status` 의 `dial.words` 로 열쇠를 얻고, 사람이 `--dial` 로 짚은 값은 안 덮는다
- 짓기의 차례와 맡기는 말 — `app/static/app.js` 의 `planRun` · `planFire`. 맡기는 말(`PLAN_DELEGATE`)과 안 보인다는 줄을 대신 보낼 때의 머리(`RECHECK_RETRY_HEAD`)는
  베끼지 않고 화면 스크립트에서 이름으로 읽는다(`scripts/screen.py` 의 `script_text`) — 저쪽이 이름을 바꾸면 맡기는 말 없이 짓고, 한 번 더 고치기를 안 한다
- 지면에서 직접 고친 자리의 몸통과 말 — `/api/fix/page`(`attr` · `html` · `blocks[]`) → `/api/patch` 의 `edits[]`(`blk` · `old` · `new`). 화면의 `fpLoad` 가 확인에
  묻는 말과 글자를 그대로 두는 태그 · 비워도 남는 칸(`app/config.py` 의 `EDIT_VERBATIM_TAGS` · `EDIT_CELL_TAGS`)은 `scripts/swap.py` 가 손으로 따라간다
- 고친 뒤 확인의 줄 · 지은 AI 가 정한 것의 줄 — 같은 파일의 `recheckDraw` · `stampSplit` · `setSplit`. 손으로 따라간다(`scripts/resolve.py` 의 `not_landed` · `decided`)
- 갈래 표(`/api/status` 의 `providers`)의 `key_group` · `local` · `reach` · `why` — atelier `app/gateway.py` 의 `provider_rows`.
  키 묶음 이름(`KEY_GROUP_POSCO` · `KEY_GROUP_GEMINI` · `KEY_GROUP_ANTHROPIC` · Copilot 묶음 `copilot`)은 손으로 따라간다 — 저쪽이 이름을 바꾸면 「키가 어느 환경값에 드는지
  모른다」로 멈춘다. 화면이 묶음마다 키 칸을 따로 두는 것과 같은 금이다 — 묶음이 다른 갈래에는 키를 안 싣는다. 구글 묶음(「내 키로
  Gemini」)은 `GOOGLE_API_KEY` 에서 읽는다 — 저쪽 `_KEY_ENV` 와 같고, `GEMINI_API_KEY` 는 회사 키가 드는 이름이라 안 읽는다. 키 자리를
  안 둔 묶음은 화면에서만 쓴다
- 거절의 상태 — 401 은 키 · 토큰을 안 받은 것, 한도 · 정책의 거절은 500 에(토큰 없음은 403 에) 다른 까닭과 섞여 온다(atelier
  `app/server.py` 의 `_fail_reply`). `door.py` 의 `KEY_REFUSED` · `MAYBE_KEY_REFUSED` 가 손으로 따라간다
- 부른 앱의 표지 — Copilot 은 `COPILOT_AGENT_SESSION_ID` · `COPILOT_CLI=1`(github/copilot-cli `changelog.md`). 데스크톱 앱이 쓰는
  런타임(1.0.126-4)의 `runtime.node` 에도 앞의 이름이 CLI 와 같은 꼴로 들었다. Codex 는 `CODEX_THREAD_ID`(0.179.0 실행 파일에 든 이름),
  Claude Code 는 `CLAUDECODE=1`
- 갈아입히기 — `/api/render` 의 `redress` 칸(atelier `app/server.py` · `app/assemble.py`). 화면의 「다른 디자인으로 교체하기」와 같은
  칸이고, 그 문처럼 완성 HTML 통짜가 원문이 된다. 추천에는 화면의 `redressAdviseSource` 처럼 옛 옷을 걷고 구조 태그를 남긴
  본문(`scripts/source.py` 의 `undressed`)을 준다. 보충 원문(`supplement`)은 안 싣는다. 새 문서를 낳는 까닭은 곁의
  `DESIGN.md` 가 든다
- 원문에 박힌 그림 — atelier `app/assemble.py` 의 `fold_data_images`(박힌 `<img src="data:image/…">` 를 그림 자리표로 접는다) ·
  `_press_fig`(서버가 누른다) · `fig_tag`(지면에 앉은 그림의 표식 `data-atelier-fig` 와 메일 지면의 `width` 속성). 손으로 따라간다 —
  저쪽에는 이 자리를 가리키는 곁말이 없다. 저쪽 꼴이 바뀌어 그림이 안 접히면 `make` 가 「그림 N 장이 지면에 안 섰다」로 말한다
  - 화면의 첨부 검수 길(`files[]` 의 `text` · `figures` · `inspected`)은 잠긴(DRM) 문서만 쓴다 — 나머지 `--attach` 는 원본
    바이트만 실어 갈래와 그림 번호를 서버 하나가 매긴다. 화면이 그림을 판 폭에 맞춰 미리 누르는 걸음(`shrinkFigure`)도 없다 — 서버가 폭 `FIG_SCAN_W` 로
    누른 판이 실려 화면에서 붙인 그림보다 무겁다
- 그림 손질 — `/api/fix/page` 의 `blocks` · `fig_sizes` · `fig_on_page` · `fig_door` · `fig_fixed` 와 `/api/fix/figures` 의 `fig_ops`
  (`id` · `width` · `height` · `after` · `remove`). `after` 의 블록 번호는 그 판의 `blocks[].text` 에서 글자 하나로 찾는다. 그림 문은 그
  문서를 지은 자격이나 관리자(서버 PC 앞)에게만 연다
- 잠긴 문서를 읽는 코드 — `GET /api/pcread` 의 꾸러미와 그 답의 꼴(atelier `app/pcread.py` 머리말). 봉투를 알아보는 머리 바이트
  (`locked.HEAD`)는 atelier `app/readspec.py` 의 `DRM_HEAD` 의 손사본이다 — Fasoo 가 정한 값이라 아뜰리에가 바꾸지 않는다
- 화면에 붙인 잠긴 문서와 고칠 지면을 건네받는 문(`/api/pc/next` · `/api/pc/beat` · `/api/pc/done`) — atelier `docs/reference/http-api.md` §5. 하는 중을 알리는
  간격(`pc_reader.BEAT_S`)은 저쪽 `config.PC_GONE_S` 보다 넉넉히 짧아야 한다 — 손으로 따라간다
- 지면을 찍는 코드 — 같은 꾸러미의 입구 `app.pcshot`(atelier `app/pcshot.py` 머리말). 그 코드가 부르는 파이썬 패키지의 이름(`eye.PARTS`)은 손으로 따라간다
- 넘김 표 문(`/api/handoff` · `/api/handoff/take`) — atelier `docs/reference/http-api.md` §5

## 회사에서 잴 것

- 사내 아뜰리에 서버(`door.DEFAULT_URL`)가 넘김 표 문 · 그림 문 · 문서 지우기 문을 든 판으로 떠 있나 — 없으면 그 명령이 404 로 거절된다
- `door.MODEL` 로 추천 → 설계 → 렌더 → 자체 점검, `fix --ask` 한 번(고친 뒤 확인까지)이 걸리는 시간
- 사내 서버에서 `fix --figure` · `discard` 가 지은 사람의 회사 키로 열리나(서버는 키의 지문으로 주인을 가린다)
- Copilot 앱에서 「아뜰리에로 보고서 만들어 줘」라고 시키면 키 이야기 없이 문서가 나오나
- 한도가 0 인 회사 키로 시키면 무슨 말이 나오나 — 게이트웨이가 그때 내는 답의 꼴이 명세에 없다
- 넘겨받은 화면에서 고치기가 그 키로 도나(드라이런 알약이 아닌가)
- 아뜰리에 메일 지면 HTML 이 사내 중계를 거쳐 Notes 에서 제 꼴로 서나 · 첨부가 중계를 지나나
- 사진을 든 원문과 `--extra` 로 지은 판 — 그림이 원문의 그 자리에 서나 · 요청이 지면에 먹나 · 사내 서버가 사진을 누르나
  (받은 HTML 의 크기) · 문서형태 지면의 WebP 그림이 Notes 본문에서 뜨나(세이프모드는 안 쓴다)
- 회사 메일에 붙인 장표 PDF 가 모바일 기기에서 제 꼴로 열리나 — 붙인 HTML 은 글만 남고 꾸밈이 빠지는 것을 사람이 회사 메일에서 보았고, 같은 파일이 PC 에서는 온전하다.
  메일이 꾸밈을 걷나 모바일 앱이 안 그리나는 안 갈랐다
- 아뜰리에 화면에 잠긴 문서를 끌어 놓으면 「내 PC 의 오피스로 읽고 있어요」가 뜨고 글과 그림이 서나
- 잠긴 엑셀 · PPT · 워드 · PDF 를 `--attach` 로 실으면 내 PC 의 오피스가 읽나 · 내게 권한이 없는 문서는 못 읽었다고 말하나
