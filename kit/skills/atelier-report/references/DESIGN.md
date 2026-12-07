# 아뜰리에 손의 짜임 — 사람의 동작마다 어느 서버 문을 밟나

`scripts/` 를 고치기 전에 읽는다. 부르는 꼴 · 인자 · 종료 값은 `atelier.py --help` 가, 조각마다의 계약은 그 파일들의 머리말이,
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
| 추천 받기 | `POST /api/advise` | `make`(디자인을 안 짚었을 때 그 안의 걸음) |
| 디자인 골라 만들기 | `POST /api/render`(`design`) | `make --design <slug>` |
| 변형 다이얼 · 이모지 | 같은 문의 `transform_dial` · `emoji` | `make --dial` · `make --no-emoji` |
| 완성 HTML 갈아입히기 · 지은 판의 디자인만 바꾸기(「다른 디자인 → 새 문서」) | 같은 문의 `redress` | `make --source-file <x.html>` · 이 서버의 문서면 `make --from-doc <문서> [--from-version N] --design <slug>` |
| 원문 첨부(엑셀 · PPT · PDF) | 같은 문의 `files[]` | `make --attach` — 원본 바이트로 싣고 갈래는 서버가 매긴다 |
| 첨부 검수(뽑힌 글자를 지면에서 고치기) | `POST /api/doctext` | 화면 — 사람이 뽑힌 글자를 보고 고치는 일이라 손이 대신 정할 것이 없다 |
| 참고 그림(모양만 따오기) · 선반 | 같은 문의 `refs` | 화면 — 어느 그림의 무엇을 따올지는 사람이 지면을 보며 고른다 |
| 서브 디자인 고르기 | 같은 문의 `sub_design` | `make` 는 추천이 짚은 서브만 싣는다. 사람이 고르는 서브는 화면 |
| 세이프모드 · 움직임 끔 | 같은 문의 `mode`(모드 낱말) | 화면 — 사내 메일 본문(`mail`)과 브라우저 판(`web`)만 손이 짓는다 |
| 설계 → 설계 검토 → 상담(의견만 묻기) | `/api/plan` · `/api/plan/stream` · `/api/plan-review` | 화면 — 설계서를 사람이 읽고 판정하는 자리가 이 걸음의 몫이다 |
| 자체 점검 | `POST /api/selfcheck` | `make` 의 끝 걸음 |
| 말로 고치기(반영) · 바뀐 원문 · 그림 싣기 | `POST /api/patch`(`thread` · `go` · `files[]` · `files[].at`) | `fix --ask` · `--attach 파일[@after=글자]` — 그림 자리는 그 판의 `blocks` 에서 글자 하나로 찾는다 |
| 말로 묻기만(상담) | 같은 문, `go` 없음 | 화면 — 답을 읽고 다음 손을 고르는 것이 사람 몫이다 |
| 판에서 글자 직접 고치기 | `POST /api/fix/page` → `/api/patch`(`edits`) | 손에 없다 — 글자는 최신 판이 있는 자리를 직접 고친다(SKILL.md 「확인 · 고치기」) |
| 그림 크기 · 옮기기 · 빼기 | `POST /api/fix/page`(판 읽기) → `/api/fix/figures`(`fig_ops`) | `fix --figure` — 모델이 안 돈다 |
| 알아서 고치기 · 역제안 · 착지 확인 · 행방 판정 | `/api/autofix` · `/api/suggest` · `/api/recheck` · `/api/judge` | 화면 — 결과를 사람이 지면을 보며 판정하는 일이라 모델 혼자 돌리면 판정 자리가 빈다 |
| 디자인 짓기(뽑기 · 재컨셉) · 내 디자인 등록 · 공개 · 걷기 | `/api/extract` · `/api/reconcept` · `/api/my/*` | 화면 — 같은 까닭 |
| 이 PC 구독 로그인 | `POST /api/cli-login` | 화면 — 로그인은 사람이 그 창에서 한다 |
| 문서 지우기 | `POST /api/doc/discard` | `discard` — 미리 보고 열쇠로 지운다. 판 하나 걷기는 화면 |
| 고치기 화면으로 넘기기 | `POST /api/handoff`(화면은 `/api/handoff/take`) | `open` |
| (화면 밖) 이 PC 의 서버 띄우기 | 서버 프로세스 · `GET /api/status` 로 떴나 | `serve` — `ATELIER_URL` 이 이 PC 일 때만 |

`make --from-doc` 은 그 문서의 판(`--from-version` · 없으면 최신)을 받아 갈아입히기로 **새 문서**를 짓는다 — 화면의 「다른 디자인 → 새
문서」도 지금 보는 판을 갈아입히기에 담아 새 문서를 낳고, `doc` 을 실은 렌더는 문서 이름표의 디자인 · 모드를 안 바꿔 옛 디자인
이름 아래 새 디자인의 판이 서기 때문이다.

## 짜임 — 명령 여덟 · 속 파일 여섯

겉(모델이 부르는 단위)은 명령 여덟이고 명령마다 손 하나다. 속은 파일 여섯이다 — 명령과 손(`atelier.py`) · 서버 문(`door.py`) · 이 PC 의
파일(`source.py`) · 이 PC 의 서버 프로세스(`local.py`) · 사람 말을 서버가 받는 꼴로(`resolve.py`) · 멈춤(`stop.py`). 기대는 방향은
`atelier.py` → 나머지 다섯, 다섯은 `stop` 만 싣고 서로를 안 싣는다. 손은 손가락을 엮고 사람에게 할 말만 찍는다 — 바깥에 닿는 것은
`door`(서버 · 자격의 키를 든 환경값) · `source`(이 PC 의 파일 · 자리 값) · `local`(포트와 서버 프로세스)뿐이고, `resolve` 는 서버가 낸
목록에 대어 가리기만 한다.

- **회사 안팎이 한 손이다** — 서버 주소 · 갈래 · 모델 · 키는 설치기가 자리마다 심은 환경값이 가르고, 회사 밖에서 갈리는 것은 둘뿐이다:
  서버가 이 PC 라 안 떠 있을 수 있고(`serve` 가 띄운다 — 다른 명령이 이 PC 의 서버에 못 닿으면 「다음:」 줄이 `serve` 를 낸다), 회사
  메일이 없다(자리 값 `PAISETUP_SITE=outside` 면 「다음:」 줄이 메일 명령 대신 HTML 경로를 건네라고 한다)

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
| 환경값 `ATELIER_URL` · `ATELIER_REPORT_PROVIDER` · `ATELIER_REPORT_MODEL` · `ATELIER_REPORT_KEY` · `ANTHROPIC_AUTH_TOKEN` · `PAISETUP_SITE` | 설치기(PAISetup `install.ps1`)가 자리마다 심는다 |
| 환경값 `ATELIER_REPO`(없으면 `~/repos/atelier`) | 사람이 아뜰리에 저장소를 다른 자리에 둘 때 준다 |
| 받은 HTML 의 자리 `<임시>/atelier-report/<문서>-v<N>.html` | 메일 손 `draft … --html-file` 에 사람 · 모델이 넘긴다 |

## 조각의 지도

아래는 코드에서 뽑은 지도다 — 줄의 문장은 그 조각 머리말의 첫 문장이라, 문장을 고치려면 머리말을 고치고 다시 짓는다.

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `atelier.py` · 입구 | 아뜰리에 손의 명령 — 사람의 동작 하나에 명령 하나로, 곁의 손가락(문 · 파일 · 사람 말 가리기)을 엮어 사내 아뜰리에로 보고를 짓고 고친다. | `door` · `local` · `resolve` · `source` · `stop` | — |
| `door.py` | 아뜰리에 서버의 문 — 문 하나에 조각 하나로, 자격 머리를 실어 두드리고 답을 낸다. | `stop` | — |
| `local.py` | 이 PC 의 아뜰리에 서버 — 포트가 열리나 재고, 아뜰리에 저장소의 파이썬으로 서버를 떼어 띄워 답할 때까지 기다린다. | `stop` | — |
| `resolve.py` | 사람 말을 서버가 받는 꼴로 — 디자인 이름 · 지면 · 다이얼 · 문서 · 판 번호 · 그림 손질을 서버가 낸 목록에 대어 가린다. | `stop` | — |
| `source.py` | 이 PC 의 파일 — 원문 글 · 그림 · 첨부를 서버가 받는 꼴로 읽고, 서버가 지은 판을 임시 폴더에 쓴다. | `stop` | — |
| `stop.py` | 아뜰리에 손의 멈춤 — 종료 값 하나와 사람에게 할 말 · 다음 걸음 한 줄을 든 예외다. | — | — |

**입구에서 내려가는 나무** — 줄마다 조각과 그 머리말 첫 문장. 한 조각은 처음 닿은 자리에서만 펴고 다시 닿으면 `↑` 로 가리킨다. 클래스는 메서드를 그 아래에 든다. `←` 뒤는 그 조각을 부르는 다른 스킬이다. 인스턴스를 거친 부름은 이어지지 않는다.

- `main` — 명령 하나를 풀어 그 손을 부르고, 멈추면 「못 했다:」 · 「다음:」 두 줄과 그 종료 값을 낸다.
  - `parser` — 여덟 명령의 인자 표.
    - `cmd_designs` — 디자인 목록 손 — 서버의 디자인 줄을 slug · 어울림 · 설명 앞머리 한 줄씩.
    - `cmd_docs` — 문서함 손 — 문서를 안 주면 내가 지울 수 있는(내가 지은) 문서 줄, 주면 그 문서의 판 줄.
      - `say_versions` — 문서 하나의 판 줄 — 번호 · 시각 · 무엇을 고친 판인가(걷힌 판은 그렇다고).
      - `resolve.doc_row` — 문서함 줄에서 그 문서 — 없으면 가까운 이름을 든 `Stop`(설정).
        - `near` — ``word`` 에 가까운 이름들 — 글자를 품은 것이 먼저, 그다음 닮음 순으로 ``NEAR_MAX`` 개까지.
        - `stop.Stop` — 손이 멈춘 자리 — 종료 값 · 사람 말 · 다음 걸음 한 줄.
      - `resolve.mine` — (내가 지은 문서 줄, 남의 문서 수) — 내 것은 서버가 이 자격에 지우기를 여는(`deletable`) 문서다.
    - `cmd_make` — 새 문서 손 — 원문 → 디자인 → 렌더 → 자체 점검 → 받기 → 다음 줄을 엮는다.
      - `make_source` — 렌더에 실을 원문 — 원문 파일이면 그 파일, ``--from-doc`` 이면 그 문서의 판(``--from-version`` · 없으면 최신)을 갈아입히기 원문으로.
        - ↑ `stop.Stop`
        - `source.read_source` — 원문 파일을 읽어 `Source` 로 — 파일이 없거나 비었으면 `Stop`(설정). ``.html`` 이면 `html_source`, 아니면 그림 줄을 박는다.
          - ↑ `stop.Stop`
          - `html_source` — 완성 HTML 한 판을 갈아입히기 원문으로 — 통짜로 싣고(벗기면 절 · 표 · 그림의 짜임을 모델이 못 본다), 추천은 보이는 글자만 본다.
            - `Source` — 렌더에 실을 원문 한 벌 — 렌더 글 · 추천이 볼 글 · 박은 그림 파일 이름들 · 갈아입히기인가.
            - `visible_text` — 완성 HTML 의 보이는 글자 — 주석 · style · script · 태그를 걷는다.
          - `embed_images` — 원문 글의 그림 줄을 제 줄의 박힌 그림 태그로 바꾼다(캡션은 아랫줄 글자) — (바꾼 글, 박은 파일 이름들). 파일이 없거나 이름표를 못 얻거나 `raster` 가 아니면 `Stop`(설정 오류).
            - ↑ `stop.Stop`
            - `raster` — 그 바이트가 아뜰리에가 그림으로 실을 수 있는 꼴인가 — 파일 머리로 가린다.
          - ↑ `Source`
        - `resolve.version_of` — 받을 판 번호 — 안 주면 최신. 판이 없는 문서 · 없는 번호 · 걷힌 판이면 `Stop`(설정).
          - ↑ `stop.Stop`
        - ↑ `resolve.doc_row`
        - ↑ `source.html_source`
      - `source.attachments` — 첨부 파일들을 서버의 ``files[]`` 칸(name · type · data(base64) · bytes)으로 — 없는 파일이 있으면 `Stop`(설정).
        - ↑ `stop.Stop`
      - `pick_design` — (디자인, 서브, 지면) — 짚은 slug 는 목록에 대어 세우고(서브 · 지면 없음), 안 짚었으면 추천을 받아 고른다.
        - `resolve.design_slug` — 짚은 slug 가 디자인 목록에 있으면 그것(대소문자 · 앞뒤 빈칸은 가리지 않는다) — 없으면 가까운 후보를 든 `Stop`(설정).
          - `slugs_of` — 디자인 줄들의 slug.
          - ↑ `near`
          - ↑ `stop.Stop`
        - `resolve.advice_pick` — 추천 답에서 (디자인, 서브, 지면) 을 고른다 — 목록에 있는 첫 줄. 서브 · 지면(「웹」 · 「메일」)은 없으면 빈 글자.
          - ↑ `slugs_of`
          - ↑ `stop.Stop`
      - `resolve.page_mode` — (렌더 모드, 어떻게 골랐나) — ``auto`` 는 추천이 짚은 지면(``PAGE_BY_ADVICE``) · 추천이 지면을 안 짚었거나(``PAGE_FALLBACK``) 디자인을 짚어 추천을 안 받았으면(``PAGE_NAMED``) ``AUTO_FALLBACK``, 그 밖은 받은 그대로(``PAGE_ASKED``).
      - `resolve.dial_word` — 다이얼 낱말(열쇠나 화면 이름표)을 서버의 낱말 표(`/api/status` 의 `dial.words` — 열쇠 → 이름표)에 대어 열쇠로 — 없으면 `Stop`(설정).
        - ↑ `stop.Stop`
      - ↑ `stop.Stop`
      - `keep_version` — 판 하나를 서버에서 받아 이 PC 의 파일로 남긴다 — (경로, 바이트).
        - `source.keep_html` — 판 바이트를 임시 폴더의 ``OUT_ROOT/<문서>-v<N>.html`` 로 쓰고 그 경로를 낸다 — 문서 이름의 파일 이름에 못 쓰는 글자는 「_」.
      - `say_landed` — 받은 판의 자리 두 줄과 다음 줄 — 지면에 안 선 그림이 있으면 그 말과 고칠 길, 없으면 확인 · 고칠지를 묻는 줄.
        - `mail_next` — 받은 HTML 을 건네는 말 — 회사 밖이면 그 경로를 사람에게, 메일 손이 곁에 있으면 임시저장 명령 셋(새 메일 본문 · 첨부 · 선 임시메일의 본문 갈기).
          - `source.outside` — 이 PC 가 회사 밖 자리인가 — 설치기가 심은 자리 값으로 가린다.
          - `source.mail_hand` — 메일 손 스크립트가 이 스킬 곁에 깔렸으면 그 경로, 아니면 None — 불러 오지 않고 가리키기만 한다.
      - `resolve.lost_figures` — 원문에 박아 보낸 그림 가운데 받은 판에 안 앉은 수 — 모델이 자리 줄을 지우면 아뜰리에는 그 그림을 아무 데도 안 놓는다.
    - `cmd_fix` — 다음 판 손 — 그림 손질은 판을 읽어 그림 문으로(모델 없음) 먼저, 말로 고치기는 그 판 위에서(바뀐 원문 · 그림을 실어). 둘 다 없으면 그림 형편을 보인다.
      - ↑ `stop.Stop`
      - ↑ `resolve.version_of`
      - ↑ `resolve.doc_row`
      - `figure_words` — 고침 틀의 그림 형편을 사람 말 한 줄로 — 그림마다 번호 · 지면에 섰나 · 정한 크기, 그리고 그림 문이 여나.
        - `resolve.figure_state` — 고침 틀의 그림 형편 — ([(그림 번호, 지면에 섰나, 보이는 폭, 폭을 정했나, 정한 높이)], 그림 문이 여나, 안 열면 그 까닭).
          - `shown_width` — 그 판에서 그림이 보이는 폭(px) — 정한 폭이 있으면 그것, 아니면 판의 그림 태그가 보이는 폭(속성 · style), 모르면 0.
      - `resolve.fig_ops` — 그림 손질 줄들을 그 판의 고침 틀(`/api/fix/page` 의 답)에 대어 그림 문의 ``fig_ops`` 로 — 그림 하나에 항목 하나.
        - ↑ `stop.Stop`
        - `parse_figure` — 손질 한 줄 → (그림 번호, 손질 낱말들) — ``after=`` 는 맨 끝이라 그 뒤 글자를 쉼표째 한 낱말로 둔다.
          - ↑ `stop.Stop`
        - `figure_op` — 그림 하나의 손질 낱말들 → 그림 문의 항목 하나(id · width · height · after · remove).
          - ↑ `stop.Stop`
          - `block_after` — 그 글자가 든 블록 하나의 번호(빈칸은 하나로 접어 견준다) — 없거나 여럿이면 `Stop`(설정).
            - ↑ `stop.Stop`
          - ↑ `shown_width`
      - `resolve.split_seat` — ``--attach`` 한 칸 「파일[@after=글자]」 를 (파일 경로, 그림이 앉을 블록의 글자 — 없으면 빈 글자)로 가른다.
        - ↑ `stop.Stop`
      - ↑ `source.attachments`
      - `resolve.seat_files` — 글자를 짚은 첨부에 그 판의 블록 번호를 ``at`` 으로 단다(제자리). 그림이 아닌 첨부에 자리를 주면 `Stop`(설정).
        - ↑ `stop.Stop`
        - ↑ `block_after`
      - ↑ `keep_version`
      - ↑ `say_landed`
    - `cmd_fetch` — 판 받기 손 — 판 번호(안 주면 최신)를 골라 받고, 시키면 브라우저로 띄우고, 메일 손으로 넘기는 줄을 낸다.
      - ↑ `resolve.version_of`
      - ↑ `resolve.doc_row`
      - ↑ `keep_version`
      - ↑ `mail_next`
    - `cmd_open` — 고치기 화면 손 — 넘김 표를 받아 그 문서의 고치기 화면을 브라우저로 연다(못 띄우면 주소를 낸다).
    - `cmd_serve` — 이 PC 의 서버 손 — 떠 있으면 그렇다고, 아니면 포트를 재고 저장소의 파이썬으로 띄워 답할 때까지 기다린다.
      - ↑ `stop.Stop`
      - `local.need_port` — 그 포트를 이 PC 에서 열 수 있나 — 열리면 그대로, 윈도 예약 범위(Hyper-V · winnat)면 `Stop`(설정), 다른 프로그램이 쥐었으면 `Stop`(서버). ``url_env`` 는 다른 포트를 줄 환경값 이름이다.
        - ↑ `stop.Stop`
      - `local.repo` — 아뜰리에 저장소 — 환경값이 주면 그것, 아니면 기본 자리. 서버 모듈이 없으면 `Stop`(설정).
        - ↑ `stop.Stop`
      - `local.start` — 서버를 이 손과 떼어 띄운다 — 손이 끝나도 서버는 남는다.
        - `python_of` — 그 저장소의 가상 환경 파이썬 — 없으면 `Stop`(설정).
          - ↑ `stop.Stop`
      - `local.wait_up` — 띄운 서버가 답할 때까지 기다린다 — ``up()`` 이 참이면 끝, 그 전에 프로세스가 멈추거나 ``SERVE_WAIT_S`` 를 넘기면 `Stop`(서버).
        - ↑ `stop.Stop`
    - `cmd_discard` — 지우기 손 — 맞는 열쇠면 지우기 문을, 아니면 미리 보기와 지금 열쇠를 낸다.
      - ↑ `resolve.doc_row`
      - `resolve.discard_state` — (지우기 부름의 상태, 지금 열쇠) — 맞는 열쇠면 ``DISCARD_GO``, 안 줬으면 ``DISCARD_PREVIEW``, 낡은 열쇠면 ``DISCARD_STALE``.
        - ↑ `stop.Stop`
        - `discard_key` — 문서 · 판 수 · 최신 판 시각에서 짓는 지우기 열쇠 — 미리 본 뒤 판이 늘거나 바뀌면 열쇠가 스스로 낡는다.
      - `say_versions_brief` — 지우기 미리 보기의 머리 한 줄 — 문서 · 제목 · 디자인 · 판 수 · 마지막 판 시각.
  - `door.from_env` — 환경값으로 서버 · 갈래 · 모델을 세운다 — 키는 서버의 갈래 표를 봐야 어느 것인지 알아 `Door.heads` 가 읽는다.
    - `Door` — 아뜰리에 서버 한 대 — 자격 머리를 실어 JSON 문을 두드린다.
      - `Door.send` — 문 하나를 두드려 답 JSON(``raw`` 면 바이트)을 낸다 — ``creds`` 면 자격 머리를 싣는다.
        - `Door.heads` — 자격 머리 — 첫 부름에 갈래 표로 고른 갈래를 재고 굳힌다.
          - `Door.status` — `GET /api/status` — 갈래 표 · 자격 머리 이름 · 다이얼 낱말. 한 부름에 한 번만 묻는다.
            - ↑ `Door.send`
          - ↑ `stop.Stop`
          - `provider_row` — 갈래 표(`/api/status` 의 `providers`)에서 쓸 갈래 줄 — 표에 없으면 `Stop`(설정), 이 서버에서 막혔으면 `Stop`(서버).
            - ↑ `stop.Stop`
          - `key_of` — 그 갈래 줄의 키 묶음이 드는 환경값에서 키를 읽는다 — 묶음의 환경값을 모르거나 비었으면 `Stop`(설정).
            - ↑ `stop.Stop`
        - ↑ `stop.Stop`
        - `Door.is_local` — 서버 주소가 이 PC 를 가리키나 — 그 서버는 `serve` 가 띄운다.
      - ↑ `Door.heads`
      - ↑ `Door.is_local`
      - `Door.port` — 서버 주소의 포트 — 안 적혔으면 http 기본 80.
      - `Door.alive` — `GET /api/status` 가 곧바로 답하나 — 떠 있나만 본다(답의 값은 안 쓰고, 못 닿음 · 거절은 거짓).
      - ↑ `Door.status`
      - `Door.dial_words` — 변형 다이얼의 낱말 표(열쇠 → 화면 이름표) — `/api/status` 의 `dial.words`.
        - ↑ `Door.status`
      - `Door.designs` — `GET /api/designs` — 사람 앞에 설 디자인 줄(slug · description · fits …). 지참 MD 칸(custom)은 뺀다.
        - ↑ `Door.send`
      - `Door.docs` — `GET /api/docs` — 문서함의 이름표 줄(id · title · design · mode · versions · deletable), 최신이 앞.
        - ↑ `Door.send`
      - `Door.advise` — `POST /api/advise` — 디자인 하나를 고르라는 추천 답 글. 드라이런으로 답하면 `Stop`(설정).
        - ↑ `Door.send`
        - ↑ `stop.Stop`
      - `Door.render` — `POST /api/render` — 새 문서의 첫 판을 짓고 그 착지를 낸다.
        - ↑ `Door.send`
        - ↑ `stop.Stop`
        - `landed` — 착지 한 벌의 답을 `Landed` 로 — 답에 문서가 없으면 부른 문서(``doc``)다.
          - `Landed` — 판을 얹는 문(렌더 · 자체 점검 · 말로 고치기 · 그림 문)이 낸 착지 — 문서 · 판 번호 · 고친 노트 · 잘렸나 · 손질이 없어 안 구웠나.
      - `Door.selfcheck` — `POST /api/selfcheck` — 그 문서의 최신 판을 서버가 스스로 점검해 고친 판 번호. 고칠 것이 없다고 말로 답하면 None.
        - ↑ `Door.send`
        - ↑ `landed`
      - `Door.patch` — `POST /api/patch` 의 반영(``go``) — 요청으로 ``version`` 판(최신이어야 한다)을 고친 다음 판의 착지.
        - ↑ `Door.send`
        - ↑ `stop.Stop`
        - ↑ `landed`
      - `Door.fix_page` — `POST /api/fix/page` — 그 판의 고침 틀(블록 · 그림 형편 · 그림 문이 여나). 아무것도 안 바꾼다.
        - ↑ `Door.send`
      - `Door.fix_figures` — `POST /api/fix/figures` — 그림 손질(크기 · 옮기기 · 빼기)로 모델 없이 다음 판을 굽고 그 착지(손질이 없으면 ``unchanged``).
        - ↑ `landed`
        - ↑ `Door.send`
      - `Door.discard` — `POST /api/doc/discard` — 문서를 통째로 걷는다(되돌릴 수 없다). 내 것이 아니면 서버가 403 으로 거절한다.
        - ↑ `Door.send`
      - `Door.handoff` — `POST /api/handoff` — 그 문서와 이 자격을 한 번만 받히는 넘김 표의 (온 주소, 받힐 수 있는 초).
        - ↑ `Door.send`
      - `Door.page` — `GET /out/<문서>/v<N>.html` — 그 판의 HTML 바이트.
        - ↑ `Door.send`
        - `Door.page_path` — 그 판이 서버에 선 길 — 받기와 사람에게 보일 화면 주소가 같은 길이다.
      - ↑ `Door.page_path`
  - ↑ `stop.Stop`
<!-- /drawn:piece-map -->
