# pgpt-proxy — 사내 게이트웨이 앞의 로컬 프록시

사내 게이트웨이(P-GPT)가 그대로는 안 받는 요청을 PC 안에서 고쳐 넘기는 프록시다. `127.0.0.1:18901` 에서
클라이언트의 요청을 받아, 본문을 게이트웨이가 받는 꼴로 고친 뒤 넘긴다.

코드는 사내 동료(GitHub `sejuone-cloud`)의 비공개 저장소 `pgpt-one-click-connect` 에서 왔다. 그 v33 을 마지막으로
받았고, 그 뒤로는 **우리 판이다 — 상류를 따라가지 않는다**(결정 0163). 누가 이 프록시를 지나나는 결정 기록
0041(사내는 키 하나로 통일하고 Claude 길은 루프백 프록시를 지난다)이 정했고, 안티그래비티(`agy`)는 게이트웨이에
바로 붙는다(0203).

- **Claude Code** — 게이트웨이에 바로 붙으면 Read 로 연 그림이 모델에 안 실리고 WebSearch 가 0건이며(회사 실측 2026-10-30 · #226 ⑦),
  Opus 5 가 1 이 아닌 `temperature` 와 모든 `top_p` 를 400 으로 거절한다(같은 날 · #226). 그림 끌어내기 · 웹서치 메움 ·
  `temperature`/`top_p` 떼기가 그 셋을 메우고, 출력 상한이 긴 생각 턴을 앞단의 300초 벽 앞에서 끝낸다(아래 「출력 상한」 칸).
  assistant prefill 은 지금 게이트웨이가 받는다(#226) — 프록시가 그것을 떼는 까닭은 아래 「`/v1/messages`」 칸이 든다
- **Codex** — 내장 검색이 게이트웨이에 없는 `/v1/alpha/search` 로 나가므로 프록시를 지난다. 프록시가 같은
  게이트웨이의 `/v1/responses` + `web_search` 길로 바꾸고 Codex 의 `SearchResponse` 꼴로 되돌린다
- **안티그래비티(`agy`)는 지나지 않는다** — `GOOGLE_GEMINI_BASE_URL` 이 게이트웨이를 바로 가리켜 프록시가 꺼져도 agy 는
  선다(결정 0203). 대화 제목 짓기의 곁 호출만 agy 가 박아 둔 `gemini-3.1-flash-lite-preview` 가 게이트웨이에 없어 400 으로
  지고(#226 ⑯) 제목이 안 붙는다 — 본 턴은 선다. 이 문으로 온 `/v1beta` 요청은 고치지 않고 그대로 넘긴다(아래 쓰임 표)


## 이 폴더

`opus5_proxy.py` 가 프록시 본체고(표준 라이브러리만 쓴다 · 설치기는 이 파일과 `watchdog.ps1` 만 실행 폴더로 베낀다), 나머지는 재는 재료다 —
회사 밖에서 도는 시험(`Test-Proxy*.py` · `codex_websearch_check.py` · `pair_check.py` · 그 바탕 `proxy_rig.py` · 가짜 게이트웨이 `mock_gateway.py`),
회사에서만 도는 탐침, 대화 기록 읽기 `cache_usage_report.py`. 파일마다 무엇을 재나는 그 파일 머리가 든다(`ls` 가 목록을 답한다). 상류 v33 에서 온 것은 프록시
본체 · `mock_gateway.py` · `Test-ProxyFaults` · `Streaming` · `Compaction` · `Unstream` · `Images` · `ModelMap` · `WebSearch` 이고 나머지는 우리 것이다.

## 판과 우리 덩어리

- **판 번호는 두 칸이다**(`opus5_proxy.py` 의 `VERSION_UPSTREAM` · `VERSION_OURS` — 지금 값은 거기서 읽는다). 앞 칸은 마지막으로 받은 상류 판이라
  33 에 선다. 뒤 칸은 그 위에 우리가 얹은 덩어리 수고, 앞으로 우리 고침은 이 칸이 센다
  ⚠ **`/health` 는 사람이 읽기 좋게 「33.N」 꼴 한 줄을 내지만, 판을 견주는 설치기는 두 수를 따로 정수로 읽는다** —
  점 찍힌 문자열을 그대로 견주면 `"9" > "10"` 이 되기 때문이다. 설치기는 그렇게 견주어 낮으면 갈아 끼운다
  (`install.ps1` 프록시 칸)
  ⚠ **정수 한 칸(`17`·`26`)이 도는 자리도 받는다** — 옛 판과 상류 판은 두 이름이 없어 「못 읽었다」로 떨어지고,
  그때는 **갈아 끼우는 쪽으로 기운다.** 반대로 두면 옛 프록시가 영영 안 바뀐다
- 작성자 허락을 받아 싣는다(라이선스 파일은 상류에 없다 — 허락으로 든다)
- 우리 덩어리 여덟(Codex 검색 메움 · 페이블 그대로 보내기 · 그림만 옮기기 · 옮긴 그림 묶음의 캐시 표식 · 사용량 칸 · 캐시 수명 묶음 채움 ·
  쉬는 대화의 캐시 데우기 · 오류 칸과 연속 실패 판)는 아래 쓰임 표에서 「우리 것」으로 적힌 칸이다.
  어떻게 얹었나(덩어리별 경위 · 상류 v33 과 달라진 곳)는 `docs/research/2026-12-08-pgpt-proxy-history/README.md` 가 든다
- **ruff** — 이 폴더 전체가 전역 판정을 받는다(뿌리 `ruff.toml` 이 빼는 파일이 없다)


## 무엇을 쓰고 무엇이 노나

칸마다 그 칸을 회사에서 잰 사실과 출처가 든다. 회사 실측은 옛 판(`17.x`)에서 잰 것이 많고, **`26.x` · `33.x` 에서 새로 든 칸은 칸이 회사 실측을 따로 적지
않았으면 회사에서 아직 안 쟀다** — 그 칸의 근거는 상류의 회사 실측(같은 게이트웨이)이다. 무엇을 회사에서 재야 하나는 이슈 #193 이 든다.
**「논다」는 걷을 후보다** — 우리 클라이언트가 안 보내는 요청에만 걸린다. 걷는 근거가 설정 · 코드 · 실측으로 서면 걷고,
클라이언트가 그 꼴을 안 보낸다는 것에만 기대면 회사에서 잰 뒤 걷는다.

| 프록시가 하는 일 | 우리 |
|---|---|
| `/v1/messages` — 끝의 assistant 마디 제거 · `system` 역할 마디를 `user` 로 · 같은 역할 병합 · `temperature`/`top_p` 제거 | **쓴다** (Claude Code) — `trimmed_prefills` 가 센다. `temperature`/`top_p` 떼기는 Bedrock 의 400 을 막는다 — Opus 5 는 1 이 아닌 `temperature` 와 모든 `top_p` 를, sonnet-4.6 은 둘을 함께 보내면 거절한다(회사 실측 · #226). 끝 assistant 떼기와 system→user 는 게이트웨이 탓이 아니다 — 게이트웨이는 prefill 네 꼴과 system 세 꼴을 다 받는다(#226 ⑩). 프록시 안의 압축 알아보기 · 압축 이어 쓰기 알아보기 · 웹서치 질의 알아보기가 「마지막 메시지는 user」에 기대고, system→user 가 맨 앞 system 을 머리 떼기에서 살려서 둔다 |
| **모델 대체**(`resolve_claude_model`) — 목록이 이름을 정하는 요청(대체 대상 하이쿠 · `claude-sonnet-5*` 와 철자를 고를 대시 이름)일 때만 게이트웨이 `/v1/models` 를 그 요청의 키로 읽어(키마다 10분 · `PGPT_PROXY_MODEL_LIST_TTL_SEC` · 시한 5초 · 못 읽으면 60초 쉰다) 목록에 있으면 그대로, 없으면 대체 대상만 같은 계열의 가장 새 판으로 보낸다. 판 없는 `claude-sonnet-5`(자동 모드 분류기)는 목록에 `claude-sonnet-5.5` 가 있으면 그리로 간다. `PGPT_PROXY_MODEL_MAP`(`glob=target;…`)이 목록보다 먼저고, 목록을 못 읽으면 고정 규칙(`CLAUDE_*_SUBSTITUTE`)이다. 판을 안 박은 별칭(`-latest`)은 대상이 아니라 400 이 보인다. `PGPT_PROXY_MODEL_LIST_TTL_SEC=0` 이면 고정 규칙만 | **쓴다 · 758회**(`claude-sonnet-5` · 옛 판 실측) — 그 이름은 자동 모드 분류기다: `ANTHROPIC_MODEL` 은 메인 세션 모델 하나만 못박고 Claude Code 의 곁 호출(서브에이전트 · 요약 · 모델 피커의 다른 칩)은 제 이름을 보낸다. 목록 조회는 회사에서 섰다(`model_list_fetches` 1 · `failures` 0 · 목록 28 · #193). 메인 턴은 대시 이름이라 목록을 읽지만 키마다 10분에 한 번이다. `claude-fable-*` 는 대상이 아니라 철자만 고른다(우리 것: 페이블 그대로 보내기) — 사람이 고르는 이름을 조용히 구해 주면 400 이 보여야 할 자리에 다른 모델이 200 으로 답한다. 회사에서 잰 목록(Claude 열하나 · `claude-sonnet-5` 없음)은 #228 |
| **자동 모드 분류기 보정**(판 없는 `claude-sonnet-5` 요청) — ① 작은 비스트리밍 요청(1단계 · 상한 64)의 `max_tokens` 를 `CLASSIFIER_S1_MIN_TOKENS`(`PGPT_PROXY_CLASSIFIER_MIN_TOKENS` · 기본 1024 · `0` 이면 끈다)로 올린다(로그 `max_tokens_floor=`). ② 응답 머리를 `CLASSIFIER_HEAD_WAIT_SEC`(`PGPT_PROXY_CLASSIFIER_HEAD_WAIT_SEC` · 기본 20초 · `0` 이면 끈다)까지만 기다리고 안 오면 `CLASSIFIER_HEAD_RETRIES`(기본 1)번 새 연결로 다시 보낸다(`/health` 의 `classifier_head_retries`). 다 머리 없이 끝나면 머리 절단과 같은 500 이다. ③ 200 인데 판정 꼴(`<severity>`)이 없이 `end_turn` 으로 끝난 답(빈 답 · 열다 만 태그)도 `CLASSIFIER_EMPTY_RETRIES`(`PGPT_PROXY_CLASSIFIER_EMPTY_RETRIES` · 기본 1 · `0` 이면 끈다)번 다시 보낸다(`classifier_empty_retries`) — 잘림(`max_tokens`)과 오류는 안 다시 보낸다. ④ 지시의 생각 태그를 다른 이름(`PGPT_PROXY_CLASSIFIER_THINK_ALIAS` · 기본 `reason`)으로 보내고 답에서 되돌린다 | **쓴다** — 4.6 은 긴 2단계 답에서 생각을 `</thinking>` 밖으로 늘어놓아 Claude Code 가 판정으로 안 읽고, 5.5 는 꼴을 지키지만 64 · 256 상한에서는 글 없이 잘린다. 게이트웨이가 가끔 분류기 요청 하나에 머리 없이 서고 Claude Code 는 70 ~ 120초 뒤 명령을 거절한다 — 판정만 하는 글이라 두 번 가도 무엇도 안 바뀌어 생성 턴을 다시 안 보내는 원칙의 밖이다. 게이트웨이는 답 글에 `<thinking>` 이 서면 그 자리부터 뒤(판정까지)를 걷어 빈 답을 낸다 — 그래서 ④ 다. 회사 실측 아직 |
| 하이쿠 → `claude-haiku-5.5` (`CLAUDE_HAIKU_SUBSTITUTE`) — 위 목록을 못 읽었을 때의 자리 | **쓴다** — 게이트웨이의 하이쿠는 `claude-haiku-5.5` 한 판이다(`GET /v1/models` 실측 · #228). Claude Code 가 곁 호출에 박는 하이쿠 이름(옛 판 · 날짜 박은 판)은 그 판과 어긋나 그대로 보내면 `400` 이다. **이름을 목록으로 안 잡고 규칙으로 잡는다** — 클라이언트가 아는 하이쿠 이름이 열둘이라 판이 오를 때마다 샌다. 목록을 읽은 판은 목록이 먼저라 이 규칙은 안 걸린다 |
| 대시 모델 ID 복원 — `claude-opus-5-5` → `claude-opus-5.5` · 목록이 대시 철자를 들면(`claude-fable-5-1`) 그대로 | **쓴다** — 설치기가 심는 이름이 다 대시다(CLI 카탈로그가 아는 철자라야 `[1m]` 이 붙는다). 게이트웨이 철자는 모델마다 달라 목록이 고른다. 목록을 못 읽으면 점 표기로 가 그 판의 페이블은 `400` 이다. 별칭과 한 함수(`normalize_claude_model_id`)라 바뀌면 로그 한 줄이 찍힌다. **응답의 `model` 칸은 답한 모델의 하이픈 꼴로 돌려준다**(`echo_requested_model` · 스트림 `message_start` · 비스트리밍 본문 · 대체한 응답도) — VS Code 확장은 하이픈 꼴만 읽어 `claude-opus-5.5` 를 「The previous model」로 띄웠다(#230) |
| **대체 표시** — 바꿔 보낸 호출은 `proxy.log` 에 `SUBSTITUTED <보낸 이름> -> <간 이름> by=list·fixed·config` 로, 철자만 고친 것은 `restored` 로 따로 적는다 · `/health` 의 `model_substitutions` · 응답 머리 `x-pgpt-model-substituted`(`/v1/messages` 만 · Codex 는 안 받는다) | **쓴다** — 바꿔 보낸 200 을 그 모델이 된 것으로 읽지 않게 한다. 모델이 게이트웨이에 있나는 프록시가 아니라 직결로 잰다(스킬 inhouse-app 의 `scripts/gateway_models.py`) |
| 빈 도구 `description` 채우기(`patch_tool_descriptions`) — Claude 의 `/v1/messages` 본문의 최상위 `tools` 만. Responses · `/v1beta` · `/v1/chat/completions` 와 웹서치 · Codex 검색 메움이 지은 본문은 손대지 않는다 | **쓴다 · 6회** (Claude Code) — 게이트웨이가 Messages 를 Bedrock Converse 로 옮기고(`../Claude-Posco.setting.md`) Converse 의 도구 설명은 한 글자 이상이어야 한다. Responses 는 빈 설명을 그대로 받는다 — 최상위 함수 도구도, Codex 가 MCP 도구를 싣는 namespace 의 안쪽 · 바깥도(회사 실측 · #226 ⑮ ⑰). ⚠ `description` **칸 자체가 없으면** Responses 도 400 이다 — 지금 Codex 는 빈 글자를 실어 안 걸린다. 그 400 이 Codex 에 보이면 칸이 없을 때만 채우는 갈래를 Responses 에 되살린다 |
| **Claude 웹서치 메움** — 서버 도구 `web_search_*` 를 선언하고 마지막 user 글이 하위 요청 머리(「Perform a web search for the query:」)로 시작하는 요청을 게이트웨이의 제미나이 검색(`googleSearch` grounding · `PGPT_PROXY_WEB_SEARCH_MODEL` · 기본 `gemini-3.8-flash`)으로 메워 `server_tool_use` · `web_search_tool_result` · `text` 세 칸으로 지어 돌려준다. 출처는 구글 경유 주소 그대로 싣고, 허용 · 막는 도메인은 제미나이가 준 도메인 · 제목을 눕혀 견준다. 게이트웨이에 못 닿거나 `PGPT_PROXY_WEB_SEARCH_TIMEOUT`(기본 90초)을 넘기면 검색 오류 칸으로 답한다 · `/health` 의 `web_search_filled` · `web_search_failed` · `web_search_empty` · 끄려면 `PGPT_PROXY_WEB_SEARCH=0` | **쓴다** — 게이트웨이가 그 선언을 클라이언트 `tool_use` 로 되돌려 아무도 검색하지 않아 결과 0 건이던 자리다(사내 실측 · #118). 제미나이 grounding 이 실제 웹을 찾는 것은 실측됐다. 머리로 알아보는 조건과 허용 도메인 견주기는 회사에서 섰다(`web_search_filled` 4 · `empty` 0 · `failed` 0 · 허용 도메인 칸의 출처 셋이 다 python.org · #193). 출처를 원래 주소로 풀지 않는 까닭 — 사내 웹필터가 구글 클라우드를 200 차단 페이지로 받아 출처 14 개에 하나도 못 풀었다. Claude 를 안 거치므로 상류 호출은 하나다. ⚠ 게이트웨이가 왜 그 선언을 바꾸는지는 밖에서 안 보여, 게이트웨이가 바뀌면 이 칸이 조용히 어긋날 수 있다 |
| **(우리 것: Codex 검색 메움)** Codex 의 `/v1/alpha/search` 를 게이트웨이의 `/v1/responses` + `web_search` 로 메워 `output` · `results` 를 돌려준다 · 못 닿음 · 90초 · 상태 코드 가르기는 위 칸의 갈래를 함께 탄다 | **쓴다 · 상류 능력은 사내 실측** — 같은 게이트웨이의 Responses 웹 검색이 `search` 와 `open_page` 를 수행하고 URL 인용을 돌려준다(#121). Codex 설정은 루프백 `base_url` · `supports_standalone_web_search=true` · `web_search="live"`. 계수는 Claude 웹서치와 같은 `web_search_*` 를 쓴다 — `/health` 로는 둘이 안 갈린다 |
| **그림 끌어내기**(`_hoist_tool_images`) — `tool_result` 안의 `image` 를 같은 user 메시지의 마지막 `tool_result` **바로 뒤**로 옮기고, 옮긴 그림마다 앞에 `[image from tool result <id>]` 이름표를, 빈 자리에 「[image attached after this tool result]」를 적는다. `document`(PDF)는 안 옮긴다(우리 것: 그림만 옮기기) — 옮기기 앞에 아래 「PDF 안내 글」 칸이 글로 바꾼다. 역할 합치기 **뒤**에 돌고, 옮기는 그림의 `cache_control` 은 뗀다 · `/health` 의 `hoisted_tool_images` · `hoist_cache_marks` · `hoist_cache_marks_skipped` · 끄려면 `PGPT_PROXY_HOIST_TOOL_IMAGES=0` | **쓴다** — 게이트웨이가 `tool_result` 안의 그림만 200 에 버리고 같은 바이트가 형제 블록으로 서면 읽는다(눈가림 실측 · #76). ⚠ 그림을 `tool_result` **앞**에 끼우면 짝 검사가 400 을 낸다 — 그래서 뒤로만 간다. 이 자리(이름표 · 뒤따르는 글 앞)는 회사에서 섰다(눈가림 어긋남 0 · Claude Code 가 PNG 글자 `KRAKEN-7391-VOLT` 를 맞혔다 · #193). ⚠ **PDF(`document`)는 옮기지 않는다** — 게이트웨이가 자리와 상관없이 삼킨다(직결 · `tool_result` 안 · 옮긴 자리 셋 다 「안 보인다」). 옮기면 `tool_result` 에 「붙였다」는 표지만 남아 모델이 PDF 가 왔다고 믿는다. 회사에서 PDF 를 읽는 길은 페이지를 그림으로 그려 여는 것이다 — Read 가 poppler(`pdftoppm` · 설치기가 깐다)로 스스로 그렇게 열어 이 그림 옮기기를 탄다(두 판 다 첫 표의 값을 맞혔다 · #193). 감긴 PDF 는 `drm-office-read` |
| **옮긴 그림 묶음의 캐시 표식**(`_mark_hoisted_run`) — 마지막 user 메시지에서 그림을 옮겼으면 그 묶음의 빠진 쪽에 그 메시지의 표식을 본떠 단다(끝에 표식이 있으면 묶음 앞 `tool_result` 에, 앞에 있으면 묶음의 마지막 이름표에). 표식 한도(4)가 찼거나 그 메시지에 표식이 없으면 안 단다 | **쓴다** — 캐시는 표식에서 뒤로 20 칸까지만 앞 요청의 저장 지점을 찾는데, 옮기기가 그림 한 장을 두 칸(이름표 · 그림)으로 늘려 그림 많은 턴이 그 창을 넘기면 대화 전체를 캐시 없이 다시 쓴다. `hoist_cache_marks_skipped` 가 오르면 그 턴들이 그렇다. ⚠ 게이트웨이는 요청을 Bedrock Converse 로 옮긴다 — 캐시 표식은 `cachePoint` 블록뿐이고 게이트웨이 너머 캐시가 걸리는 것은 실측이라(`../ENV-posco.md`) 표식은 `tool_result` 뒤 · 글 뒤에만 단다. 그림 바로 뒤의 `cachePoint` 는 문서에도 실측에도 없다. ⚠ Bedrock 은 잇단 `tool_use` · `tool_result` 를 한 칸으로 안 묶고 블록마다 센다는 남의 실측이 있다 — 그 셈법에서는 도구를 열 개 넘게 병렬로 부른 턴이 그림 없이도 창 밖이고, 그것은 프록시가 못 구한다. 이 덩어리가 구하는 것은 한 도구 결과에 그림이 몰린 턴(PDF 쪽 · 캡처)이다 |
| **PDF 안내 글**(`_note_documents`) — user 턴과 그 안 `tool_result` 의 `document` 블록을 글로 바꾼다. PDF 는 「게이트웨이가 버려 이 파일은 안 보인다 · 짐작하지 마라 · Read 의 `pages` 로 다시 열어라 · 감긴 파일이면 `drm-office-read`」 안내(`_DOCUMENT_NOTE_TEXT`)로, 글 원본(`source.type` 이 text)은 그 글로. `cache_control` 은 제자리에 남긴다 · 역할 합치기 뒤 · 그림 끌어내기 앞에 돈다 · `/health` 의 `documents_noted` · 끄려면 `PGPT_PROXY_DOCUMENT_NOTE=0` | **쓴다** — Claude Code 는 작은 PDF 를 `pages` 없이 읽으면 `document` 블록으로 보내고, 게이트웨이가 그것을 삼켜 모델은 첫 문장도 못 받은 채 붙었다고 믿는다(회사 실측 · `hoisted_tool_images` 0 → 0 · #226 ⑥). 안내 글이 모델을 그림으로 여는 길(위 칸의 `pages`)로 돌린다. 상류의 안내 글은 우리 설치에 없는 스킬을 가리켜 글만 우리 길로 바꿨다 |
| **(우리 것)** **잘린 호출 알림**(`_note_truncated_calls` · `PGPT_PROXY_TRUNCATION_NOTE` · 기본 켬) — user 턴의 `tool_result` 가운데 Claude Code 의 인자 오류(`<tool_use_error>InputValidationError:` 로 시작하고 「could not be parsed as JSON」 이나 「The required parameter」 가 든 것)에 사실 한 줄을 덧붙인다: 이 게이트웨이는 스트림 응답 하나를 출력 상한(생각 포함)에서 끝내고, 거기서 잘린 호출은 같은 크기로 다시 보내도 잘리니 여러 번에 나눠 보내라. 붙이는 글은 오류 글과 상한 값만으로 정해져 같은 메시지가 이력으로 다시 와도 같은 바이트다(캐시 접두사가 안 흔들린다) · 스트림 상한이 꺼져 있으면(`0`) 안 붙인다 · `/health` 의 `truncation_notes` · 끄려면 `PGPT_PROXY_TRUNCATION_NOTE=0` | **쓴다 · 회사 실측 아직** — 출력 상한이 도구 인자를 가운데서 자르면 Claude Code 는 인자 오류를 돌려보내고 모델은 같은 큰 호출을 다시 짓는다(회사 하루에 둘 · #294). 오류 글은 「잘렸을 수 있다」까지만 말하고 상한이 있다는 것은 프록시만 안다. 잘렸다고 단정하지 않는다 — 같은 오류는 상한과 무관하게 깨진 인자에도 온다. 미리 나눠 짓게 하는 쪽은 코드 룰 [Small Writes] 가 들고, 이 칸은 룰이 안 실리는 턴과 못 피한 끊김을 받는다 |
| **짝 없는 `tool_result` 를 글로**(상류에서 좁혀 빌림) — 맨 앞 assistant 턴을 뗀 뒤 첫 user 턴의 `tool_result` 를 `[earlier tool result <id>]` 머리 뒤에 안의 글을 이은 글 블록으로 바꾸고, 안의 그림 따위는 그 뒤에 그대로 둔다 · `cache_control` 은 그 글 블록으로 옮긴다 · 그림 옮기기 앞에서 그 손잡이와 상관없이 돈다 · `/health` 의 `orphan_tool_results` | **쓴다** — 첫 user 턴 앞에는 assistant 턴이 없어 거기 남은 결과는 다 짝이 없고, Bedrock 은 그것을 400(`Expected toolResult blocks at messages.0.content`)으로 거절해 그 대화가 같은 오류만 되풀이한다(상류 실측). 짝이 맞는 요청은 첫 user 턴에 결과가 없어 바이트째 그대로다 |
| 상류 연결 — 요청마다 새로 열고 응답을 다 읽으면 닫는다(`UpstreamTarget` · **(우리 것)** 상류의 keep-alive 풀을 걷었다) | **쓴다** — 다시 써서 아끼는 것이 접속 한 번의 손잡기뿐이다(회사 실측 p50 15.1 ms · #226 ⑧ — 게이트웨이가 요청에 쓰는 평균 6.9초의 0.2%). 다시 쓰면 앞단이 쉬는 연결을 **정확히 30.0초**에 닫는 것과 겨루고(`front closed idle connection after 30.0s: EOF (FIN)`), 꺼낸 연결이 응답 전에 끊기면 다시 보내야 한다. 실패한 요청은 다시 보내지 않는다 — 게이트웨이가 이미 처리 중일 수 있어 생성이 두 번 돈다. 클라이언트(Claude Code · Codex)는 오류를 받으면 스스로 다시 보낸다(`cli-log` `attempt 1/11`) |
| Anthropic · OpenAI SSE 가 침묵하면 `KEEPALIVE_SEC`(기본 15초)마다 `: keepalive` 주석 한 줄을 클라이언트에 흘린다 — 게이트웨이가 생각 조각을 안 흘려 Claude Code 의 바이트 유휴 워치독이 끊던 자리. **완성된 이벤트 사이에만 끼운다.** `PGPT_PROXY_KEEPALIVE_SEC=0` 이면 끈다 | **쓴다 · 132회** (Claude Code · 옛 판 실측). ⚠ 180초 벽은 못 넘는다 — 유휴가 아니라 요청 실행 시계다(`../ENV-posco.md`) |
| **스트림 무결성** — SSE 는 늘 chunked 로 다시 싼다 · 끝 이벤트(`message_stop` · `response.completed`)를 확인하고, 없이 닫히면 끝 표시 없이 닫아 클라이언트가 잘린 응답으로 안다 · 오류 이벤트는 그대로 넘기고 센다 | **쓴다** — 가짜 게이트웨이로 재현한 결함 둘을 막는다: 이벤트 도중에 쉬면 주석이 이벤트 한가운데 끼어 그 이벤트가 깨지던 것 · 길이를 선언한 SSE 에 주석이 얹혀 끝 이벤트가 잘리던 것. 실제 게이트웨이에서 얼마나 잦은지는 모른다 |
| **(우리 것)** **캐시 수명 묶음 채움**(`PGPT_PROXY_FILL_CACHE_TTL` · 기본 켬) — Claude 응답의 `usage` 에 캐시 쓰기 총량(`cache_creation_input_tokens`)만 있고 수명별 묶음(`cache_creation`)이 없으면 `{"ephemeral_5m_input_tokens": 총량, "ephemeral_1h_input_tokens": 0}` 을 채운다. 스트림은 `message_start` · `message_delta` 이벤트를, 압축 길은 지어 내는 답을 고친다. 게이트웨이의 `message_start` 는 캐시 칸 없이 오는데(실제 값은 `message_delta` 에만 온다), 확장 웹뷰는 스트림 동안 `message_start` 의 사용량으로만 타이머를 다시 맞춘다 — 그래서 그 이벤트에 자리표를 싣는다(`fill_stream_start_usage`): 캐시 쓰기 `START_CACHE_WRITE_PLACEHOLDER`(5분 칸) · `input_tokens` 는 같은 세션 앞 턴의 총 입력. CLI 는 `message_delta` 의 칸이 0보다 크면 그 값으로 덮어 세션 기록 · 비용 셈은 실제 값이 된다. 묶음이 이미 있으면(직결) 안 건드리고, 그대로 중계하는 비스트리밍 응답(자동 모드 분류기 등)은 길이를 안 바꾸려고 안 고친다 · `/health` 의 `cache_ttl_filled` | **쓴다 · 회사 실측 아직** — 게이트웨이는 총량만 싣고 수명별 묶음을 뺀다. VS Code 확장은 그 묶음의 5분 · 1시간 칸으로 캐시 수명을 정해 남은 시간 타이머를 띄우고, 묶음이 없으면 수명을 모른다고 보고 안 띄운다. 5분 칸에 싣는 까닭은 게이트웨이의 캐시 수명이 5분이라서다(`../ENV-posco.md` 「캐시 1시간」). 회사에서 `cache_ttl_filled` 가 오르는데 타이머가 안 뜨면 확장이 읽는 칸이 바뀐 것이다 |
| **(우리 것)** **캐시 데우기**(`PGPT_PROXY_CACHE_WARM_CYCLES` · 기본 3 · `0` 이면 끈다 · 간격 `PGPT_PROXY_CACHE_WARM_INTERVAL_SEC` · 기본 270초) — 끝까지 받은(200) Claude 스트림 턴의 상류 몸을 대화마다(세션 번호 · 모델 · `system` 지문 · 첫 메시지 지문 · 레인이면 `x-claude-code-agent-id` 의 레인 번호) 하나씩 대화 여덟까지 메모리에만 담고(넘치면 몸이 가장 작은 대화가 빠진다), 그 대화가 간격만큼 쉬면 같은 몸에서 `max_tokens` 를 1 로 · `stream` 을 끄고 다시 보내 캐시를 읽히고 마지막 실제 요청 뒤 세 번에서 멈춘다. 레인(`x-claude-code-parent-agent-id` 의 부모 포함)이 요청을 보내는 동안, 그리고 러너(claude-background · agy-background · codex-copilot-background)가 로컬 문 `POST /runner-wait {"session", "lane"}` 으로 60초마다 알려 오는 동안은 그 세션의 메인과 레인의 횟수를 처음부터 센다. 담는 조건 — 세션 번호 · 몸 100 KB 이상 · `cache_control` 표식 · 생각이 예산 꼴(`enabled`)이 아님 · 압축이 아님; 레인과 러너가 띄운 `claude -p`(`x-agent-runner`)는 도구 결과를 기다리며 멈췄을 때만 담고 답하고 끝났으면(`SubagentHandback` 포함) 안 담는다. 그 머리의 값이 `; returns` 로 끝나면(Teams 로 일을 맡는 나의 에이전트 — 말마다 `claude -p` 가 떴다 꺼진다) 사람의 창처럼 답한 뒤에도 담고 프로세스가 끝나도 데우며, 일을 맺으면 `POST /runner-wait {"session", "over": true}` 를 받아 걷는다. 캐시를 못 읽혔거나(`cache_read` 0) 200 이 아니면 그 대화는 버린다. 담을 때 루프백 접속의 상대 포트로 클라이언트 프로세스(PID)를 찾아 두고 그 프로세스가 끝났으면 안 데운다 · `/health` 의 `cache_warm_*` · `runner_waits` · `cache_warm_alive_until`(응답 번호마다 캐시가 산다고 이미 확보한 끝 시각 — 이어 묻기 훅이 이 값으로 캐시가 산 레인을 통과시킨다) · 기록 줄 `cache warm …`(HTTP · `cache_read` · `bytes` · 멈춘 레인 `skip` · 클라이언트가 끝나 `drop` · 러너 알림 `runner wait` · 이 열쇠에서 처음 보는 갈래의 `shape`) | **쓴다 · 회사 실측 아직**(#258) — 게이트웨이의 캐시는 5분이면 사라져(`../ENV-posco.md` 「캐시 1시간」), 잠깐 자리를 비우거나 레인을 기다린 뒤의 첫 요청이 대화 전체를 다시 쓴다(회사 9일에 25건 · #258). 「5분 안에 읽히면 수명이 새로 선다」와 「`max_tokens: 1` · 적응형 생각 꼴을 게이트웨이가 받는다」는 상류의 회사 실측이다 — 우리 프록시 너머로는 안 쟀다. ⚠ **사람이 보내지 않은 요청이 그 사람의 키로 나간다** — 큰 대화가 쉴 때마다 최대 세 번이고(레인 · 러너를 기다리는 동안은 계속), 클라이언트 프로세스가 끝난 대화에는 안 나간다(그 프로세스를 못 찾은 대화와 `; returns` 대화에는 나간다). ⚠ 확장의 캐시 타이머는 데우기를 모른다 — 5분에 「식었다」로 보이는 동안에도 캐시는 살아 있다. ⚠ 간격을 300초 가까이 늘리면 늦게 닿은 요청이 캐시를 읽지 않고 대화를 다시 쓴다 — 고르는 틱 5초와 게이트웨이의 첫 바이트(회사 실측 2~21초 · #237)가 그 안에 들어야 한다. 270초는 여유가 30초다 — 기록에 `cache_read=0` 으로 버린 줄이 보이면 240초로 내린다 |
| **출력 상한** — Claude 요청의 `max_tokens` 를 그 요청이 타는 길의 시한 안으로 **낮춘다**(안 올린다): 스트리밍 12,500(`PGPT_PROXY_STREAM_MAX_TOKENS`) · 비스트리밍 18,000(`PGPT_PROXY_NONSTREAM_MAX_TOKENS`) · `enabled` thinking 예산은 상한의 절반 이하로. `0` 이면 그 길은 클라이언트 값 | **쓴다** — 회사 실측(#226 ④ ⑦): 64,000 으로 와 10,000 으로 깎인 217건 가운데 상한에 닿은 턴이 0건이고, 같은 꼴을 프록시 없이 보낸 생각 턴은 앞단 300초 벽에 504 로 졌다(n=1) — 상한은 생각 예산도 함께 눌러 그 벽 앞에서 끝낸다. 긴 턴이 180초에 `HTTP 500` 으로 잘리면 Claude Code 가 같은 요청을 최대 10번 다시 보냈다. 상한에 닿으면 `stop_reason=max_tokens` 로 끝나 Claude Code 가 나눠서 이어 쓴다. 스트리밍 12,500 은 상류 실측(Opus 턴 1.2초 + 토큰당 13.77ms)으로 셈하면 약 173초라 180초 벽 바로 앞이다. ⚠ 코드의 잰 최악값(토큰당 15.0ms)으로는 약 189초라 벽을 넘을 수 있다 — `/health` 의 `execution_cuts` · `max_tokens_hits` 로 가린다. ⚠ 12,500 토큰이 넘는 도구 호출 하나(큰 `Write`)는 못 끝난다 — 상한이 없어도 약 12,900 에서 벽이다. 그렇게 잘린 턴은 `cache_usage_report.py` 의 `도구끊김` · `인자오류` 가 세고, 돌아온 오류에는 위 「잘린 호출 알림」 칸이 상한의 사실을 붙인다 |
| **압축만 비스트리밍**(`PGPT_PROXY_COMPACT_UNSTREAM` · 기본 켬) — Claude Code 의 압축 요청을 알아보면(마지막 user 글이 `CRITICAL: Respond with TEXT ONLY` 로 시작하고 앞 4,000자 안에 요약 과제 문장) 상류엔 `"stream": false` 로 보내고 답을 다 받아 SSE 로 지어 낸다. 압축 안의 「Output token limit hit」 이어 쓰기도 같은 길(`kind=compact_continue`) | **쓴다 · 회사 실측 아직** — 비스트리밍 경로에는 180초 상한이 없다(앞단 300초까지 산다). 압축은 도구를 안 부르니 그 경로의 도구 인자 유실과 무관하고, 압축 답에 도구 호출이 섞여 오면 내보내지 않고 오류로 돌린다. ⚠ **응답 머리가 올 때까지(최대 300초) 클라이언트로 바이트가 안 간다** — Claude Code 의 바이트 유휴 워치독이 그보다 길어야 하고, 자리 파일이 10분으로 심는다 |
| **진단** — 시한 근방의 절단을 `execution_cuts`(스트림 180초) · `execution_cuts_300`(비스트리밍 300초) 으로 · 오류 이벤트 · 잘린 스트림을 `stream_errors` · `stream_incomplete` 로 센다. 생성 요청마다 `request …`(모델 · effort · thinking · `max_tokens`) · `stream …`(첫 이벤트 · 첫 글자 시각 · 출력 토큰 · 종료 사유 · 사용량) · `complete …`(머리 · 상류 · 전체 초) 줄과 게이트웨이 요청 번호(`gw=`)를 `proxy.log` 에 남긴다. 사용량은 Claude 응답의 `in=` · `cache_read=` · `cache_write=` 세 칸이다 — 스트림은 `stream …` 줄에, 그대로 중계한 비스트리밍과 압축은 `complete …` 줄에 실린다. 요청 하나가 30초 넘게 걸리면 `slow …` 줄과 `slow_requests`. 상류가 4xx · 5xx 로 답하면 `complete …` 가 `result=http_error` 이고 오류 본문에서 뽑은 `error_code=` · `error_type=` · `error_message=` · `error_detail=`(JSON 봉투) 또는 태그를 걷은 `error_body=`(앞단의 HTML) 를 싣는다. 생성 요청이 같은 모델에서 잇달아 지면 그 줄에 `failures_in_row=N` 이 붙고 그 모델의 다음 성공에 `recovered … after N failed request(s) …` 한 줄이 선다. 자동 모드 분류기의 비스트리밍 답은 `classifier answer … severity_tags=N chars=N tail="…"`(판정 꼴 수 · 글 끝 300자) | **쓴다** — 위 상한과 압축 길이 맞나를 회사에서 재는 자다. 사용량 칸은 어느 턴이 캐시를 놓치나(`cache_write` 가 대화 크기만큼 튄다) · 곁 호출이 캐시를 타나 · 1시간이 서나를 가리는 자다. 회사 실측(#206) — 분류기 곁 호출은 매번 약 5만을 읽는다(`cache_write` 는 비스트리밍이라 `unknown`). 프롬프트 · 응답 글자 · 인증 헤더는 안 남긴다 — 예외 하나, 위 분류기 답의 끝 300자: Claude Code 가 판정 꼴을 못 읽으면 「could not evaluate」로 거절하고 그 답 글은 어디에도 안 남겨, 막힌 까닭을 가를 자리가 이 줄뿐이다. 그 글은 명령 속 글귀를 따올 수 있어 밖에 붙일 때는 그 줄을 발췌한다. 오류 칸은 칸마다 200자까지 싣고, 앞단의 차단 · 오류 HTML 에는 사내 주소가 들 수 있어 밖에 붙일 때는 코드와 `gw=` 만 발췌한다. 요청 번호는 게이트웨이 팀이 제 장부를 찾는 열쇠다 |
| **(우리 것)** **백엔드 신호**(`_note_backend_block`) — 상류 Claude 응답의 내용 블록에서 도구 호출 id 의 꼴(`tooluse_` 는 `converse_tool_ids` · `toolu_` 는 `native_tool_ids` · 그 밖은 `other_tool_ids`)과 생각 블록(`thinking_blocks`)을 `/health` 에 센다. Converse 꼴이 아닌 신호는 처음 볼 때 `proxy.log` 에 `BACKEND SIGNAL first …` 한 줄을 남긴다. 스트림은 `content_block_start` 에서, 압축의 비스트리밍 답은 메시지 본문에서 센다 — 그대로 중계하는 비스트리밍 답은 안 센다 | **쓴다** — 게이트웨이는 Messages 를 Bedrock Converse 로 옮겨 처리해 지금은 `converse_tool_ids` 만 오른다. 게이트웨이 팀은 바꾼 것을 알리지 않으므로, 본문을 옮기지 않는 길(Bedrock mantle · InvokeModel)로 바뀐 날을 이 칸이 요청을 따로 안 보내고 알린다. 다른 칸이 오르면 이 표의 메움(그림 끌어내기 · PDF 안내 글 · 캐시 수명 묶음 채움 · keepalive)을 회사에서 다시 재 걷을 것을 가른다. 웹서치 메움 · `temperature`/`top_p` 떼기 · 출력 상한은 그 길에서도 남는다(mantle 은 서버 도구가 없고, 샘플링 값 거절은 모델의 규칙이며, 시한은 게이트웨이의 시계다). 생각 블록이 오기 시작하면 Opus 5.5 · Sonnet 5.5 의 이력 편집 검사가 걸려 이력을 고치는 칸(맨 앞 assistant 떼기 · 역할 병합 · 그림 끌어내기)이 400 을 낼 수 있으니 그것부터 잰다 |
| **기록 보존** — `proxy.log` 가 1 MB 를 넘으면 `proxy.log.1` 로 넘기고, 넘기기가 막히면 2 MB 에서 멈춘다 · 처리기에서 안 잡힌 예외를 `unhandled error …` 한 줄로, 클라이언트 끊김을 짧은 한 줄로 남긴다 · 숫자 아닌 · 음수 `Content-Length` 와 짧은 본문은 넘기지 않고 400 · `Transfer-Encoding` 이 붙은 요청은 본문을 안 읽고 411(`Length Required`)로 돌린다 — 이 문을 지나는 클라이언트 둘은 큰 본문도 `Content-Length` 로 올린다(Codex 64 KB · 회사 실측 #226 ⑨) · `/health` 의 `max_request_bytes` | **쓴다** — 요청 바이트는 안 바뀐다. `pythonw` 아래에는 stderr 가 없어 안 잡힌 예외가 어디에도 안 남던 자리다. 180초 절단 줄을 몇 시간 뒤에 읽어도 남는다 |
| 입력 크기로 출력 상한 낮추기(`PGPT_PROXY_INPUT_READ_SEC_PER_MTOK` · 기본 `0`) | **논다** — 꺼져 있다. 값은 회사 `/health` 가 큰 `max_request_bytes` 곁에 `execution_cuts` 를 보인 뒤에 가른다. ⚠ 본문 바이트에는 base64 그림이 들어 그림 많은 대화를 길게 잰다 |
| 응답 머리를 기다리다 클라이언트가 끊으면 상류 연결도 닫는다 · `/health` 의 `client_cancellations` | **쓴다** — 게이트웨이가 이미 시작한 생성까지 멈춘다는 보장은 없다 |
| **(우리 것)** **머리 기다림 한도** — 상류로 스트림을 보낸 Claude 요청(`/v1/messages` · 상류 몸 `stream: true`)이 `HEAD_WAIT_LIMIT_SEC`(손잡이 `PGPT_PROXY_HEAD_WAIT_LIMIT_SEC` · 기본 120초) 안에 응답 머리를 못 받으면, 상류 연결을 버리고 게이트웨이의 180초 절단과 같은 꼴(`500` · `api_error`)로 답한다 · 기록 `result=head_cut` · `/health` 의 `head_cuts` 로 센다(게이트웨이 절단 셈 `execution_cuts` 와 따로). 압축의 비스트리밍 길 · 비스트리밍 요청 · 웹서치 메움은 한도 없이 기다린다 · 그 손잡이나 시한(`PGPT_PROXY_EXECUTION_LIMIT_SEC`)을 0 으로 끄면 이 한도도 꺼진다 | **쓴다** — 게이트웨이가 제 시한에 안 끊고 머리 없이 235 · 271초 섰던 판이 있다(회사 VDI · 그 판 내내 5xx 0 · #237). 클라이언트(Claude Code 의 유휴 워치독 10분)는 그동안 안 끊는다. 500 이면 Claude Code 가 스스로 다시 보낸다 — 프록시는 다시 보내지 않는다 |
| **(우리 것)** **머리 없이 선 판의 알림** — 위 한도로 끊었거나 머리 전에 클라이언트가 끊은 Claude 요청이 `STALL_NOTE_MIN_SEC`(30초 · `PGPT_PROXY_STALL_NOTE_MIN_SEC`) 넘게 섰으면, 요청 몸 `metadata.user_id` 의 세션 번호로 `notes/<세션>.txt` 에 사실 한 줄을 잇는다. 훅 `.claude/hooks/stall-note.sh` 가 그 세션의 다음 프롬프트에 그 줄을 모델 곁에 싣고 지운다 · 쓰다 지면 기록만 남긴다 | **쓴다** — 첫 바이트를 못 받은 판은 모델 쪽에서 한 글자도 안 쓴 판이라, 그 멈춤을 아는 것은 프록시뿐이다(#237). ⚠ 폴더 자리(프록시 곁 `notes`)는 그 훅이 읽는 자리와 짝이다 |
| `/v1beta` 그대로 넘기기 — 이 문으로 온 Gemini 요청은 경로 · 머리 · 본문을 안 고치고, 스트림은 바이트 그대로 옮긴다(keepalive 주석 · 끝 이벤트 확인 · chunked 로 다시 싸기를 안 한다) | **논다 · 걷을 것이 없다** — 경로를 가리지 않고 넘기는 문이라 따로 지닌 코드가 스트림 가르기 한 줄뿐이다. 우리 클라이언트 가운데 이 길을 타는 것이 없다 — 안티그래비티(`agy`)는 게이트웨이에 바로 붙는다. 주소를 아직 이 문에 둔 agy 도 본 턴은 선다 — 게이트웨이가 `x-goog-api-key` 를 받고(`../Gemini-Posco.setting.md` 인증 절), Gemini 스트림을 `data:` 줄 여럿으로 쪼개지 않는다(회사 실측 · #226 ⑱). 제목 짓기 곁 호출의 400 은 직결과 같다 |
| `x-api-key` 만 온 Anthropic 호환 요청에 같은 키를 `Authorization: Bearer` 로 덧붙이기 | **논다** — Claude Code 는 Bearer 로 보낸다 |
| 개인 `x-api-key` 헤더 누출 방지 — `Authorization` 이 이미 있으면 `x-api-key` 제거 | **쓴다** (Claude Code) — 사용자 환경에 개인 `ANTHROPIC_API_KEY` 가 있어도 평문 HTTP 로 사내 게이트웨이에 새지 않는다 |
| 짝 없는 surrogate(`\ud83d` 등) JSON 인코딩 보호 | **쓴다** — 이모지 반쪽에서 잘린 문자열이 와도 예외로 죽지 않고 `\uXXXX` 로 되돌린다 |
| 경로 순회(`..` 및 `.`) 차단 | **쓴다** — `/gpgpta01-gpt/../other` 처럼 허용 접두어를 빠져나가 게이트웨이의 다른 서비스로 가려는 경로는 403 으로 막고 연결을 닫는다(`Connection: close`) |
| 청크 전송(`Transfer-Encoding: chunked`)의 끝 표시 | **쓴다** — 상류 응답을 끝까지 받았을 때만 끝 표시(`0\r\n\r\n`)를 보낸다. 상류가 도중에 끊기면 끝 표시 없이 닫아서, 클라이언트가 잘린 응답(`IncompleteRead`)으로 알아채게 한다. SSE 는 끝 이벤트까지 와야 「끝까지 받았다」로 친다(위 무결성 칸) |
| 포트 잡기를 15초 동안 다시 시도 | **쓴다** — 재설치 · 키 교체로 프록시를 다시 띄울 때 옛 프록시의 연결이 아직 닫히는 중이면 포트 바인드가 잠깐 실패한다. 그 자리에서 죽으면 다음 로그인까지 프록시가 없으므로 15초 동안 다시 시도한다 |
| `PGPT_PROXY_PORT` 환경변수 | **쓴다** — 기본은 `18901`. 시험(`Test-ProxyFaults.py` · `pair_check.py`)은 이 값으로 다른 포트에 띄워, 떠 있는 프록시와 부딪히지 않는다 |
| `/health` 에 `pid` 포함 | **쓴다** — 설치기 · 검사기가 포트를 쥔 프로세스가 방금 제가 띄운 것인지 확인한다(한 PC 를 여럿이 쓰면 남의 프록시가 포트를 쥘 수 있다) |
| **(상류에서 빌림)** **토큰 세기**(`PGPT_PROXY_COUNT_TOKENS_LOCAL` · 기본 켬) — `POST …/v1/messages/count_tokens` 는 본문을 읽은 뒤 게이트웨이로 넘기지 않고 `404`(`not_found_error`)로 답한다. 기록 줄은 안 남기고 `/health` 의 `count_tokens_answered` 가 센다 · `0` 이면 그대로 넘긴다 | **쓴다** — 게이트웨이에 그 길이 없어 늘 404(`E006`)다(`../ENV-posco.md` · 옛 판 실측 775회). Claude Code 는 이 호출이 지면 제 어림셈으로 넘어가(「count unavailable, estimating locally」) 누가 404 를 내든 같다 — 본문을 싣고 게이트웨이까지 다녀오는 왕복만 없앤다. 상류는 호출마다 기록 줄을 남기지만 우리는 안 남긴다 — 턴마다 오는 호출이라 1 MB 에서 넘어가는 기록을 그만큼 빨리 넘긴다. ⚠ 게이트웨이가 그 길을 열어도 이 문 너머로는 안 보인다 — 손잡이를 끄거나 직결로 잰다 |
| **(상류에서 빌림)** **월 비용 한도 429 는 다시 보내지 않게** — 상류가 429 로 답하고 본문 길이가 `ERROR_BODY_LOG_BYTES`(8 KB) 안이면 본문을 미리 읽어, `error.message` 에 `SPEND_LIMIT_MARKERS`(「비용 한도」 · `spend limit`)가 서면 상류의 `x-should-retry` 를 떼고 `x-should-retry: false` 하나를 붙여 본문 그대로 넘긴다 · 기록 줄에 `spend_limit` · `/health` 의 `spend_limit_hits`. 다른 429(분당 한도 따위)와 길이를 모르는 본문은 손대지 않는다 · 본문을 못 읽으면 502 | **쓴다** — Claude Code 의 SDK 는 429 를 늘 다시 보내고 `x-should-retry: false` 일 때만 멈춘다. 그 한도는 그 달 안에 안 풀려, 다시 보내는 몇 분 동안 사람과 레인이 같은 오류를 기다리기만 한다(상류 실측 — 한 세션이 9분 동안 20번). 프롬프트가 아니라 게이트웨이의 오류 글만 읽는다 |
| 응답 | **거의 그대로 중계한다** — 스트리밍 포함, 생각 낱말도 안 건드린다. 손대는 것은 위 칸들뿐이다: 침묵 동안 끼우는 keepalive 주석 · 비스트리밍 갈래의 SSE 짓기 · 웹서치 하위 요청과 Codex 검색의 답 짓기(위 웹서치 칸 둘) · 응답 `model` 칸 되돌리기 · Claude 사용량의 캐시 수명 묶음 채우기. 180초 벽을 중계로는 못 넘는다(`../ENV-posco.md`) — 넘는 길은 비스트리밍 갈래뿐이고(압축은 기본으로 그 길이다), 그 길의 `/v1/messages` 응답은 중계가 아니라 프록시가 지은 것이다 |

## 실행 규약

- 듣는 자리 `127.0.0.1:18901` (환경변수 `PGPT_PROXY_PORT` 로 바꿀 수 있다 · 포트를 받는 명령 인자는 없다) · 받는 경로는 `/gpgpta01-gpt/` 아래뿐
- 상류는 `PGPT_PROXY_UPSTREAM` (기본 `http://aigpt.posco.net`) — 사내 `HTTP_PROXY` 를 **안 탄다**(직결). 게이트웨이 말고는
  어디로도 나가지 않는다.
  ⚠ 상류를 바꾸면 이 프록시를 타는 세션이 끊긴다 — 되돌리기를 같은 명령에 묶을 수 없으면 바꾸지 않는다.
- `proxy.log` · `proxy.log.1` 과 `opus5_proxy.pid` 를 **제 파일 곁에** 쓴다 — 그래서 설치기는 이 파일을 실행 폴더로 복사해 띄운다.
  저장소·홈 사본에서 바로 띄우면 그 곁에 남고, 저장소는 `.gitignore` 가 받는다
- `GET /health` — `status` · `service` · `version` · `pid` · 계수 · 모델 목록 · 지금 걸린 손잡이. 칸의 이름과 값은 `stats()`(`opus5_proxy.py`)가 들고, 계수 칸은 `_COUNTS` 의 이름 그대로다

## 재는 법

```bash
python -X utf8 posco/pgpt-proxy/Test-ProxyFunctions.py       # 보정 함수 단언 — 어디서나
python -X utf8 posco/pgpt-proxy/pair_check.py                 # 400 이 사라지나 — 어디서나 (가짜 게이트웨이)
python -X utf8 posco/pgpt-proxy/codex_websearch_check.py     # Codex 검색 메움 — alpha/search 요청 · SearchResponse — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyFaults.py          # 비정상 응답·스트림 단절 등 결함 내성 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyStreaming.py       # 스트림 무결성 · 진단 줄 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyCompaction.py      # 압축 알아보기 · 출력 상한 — 어디서나 (망 없음)
python -X utf8 posco/pgpt-proxy/Test-ProxyUnstream.py        # 비스트리밍 갈래 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyImages.py          # 그림 끌어내기 · PDF 안내 글 — 본문 모양 · 계수 · 스위치 — 어디서나 (망 없음)
python -X utf8 posco/pgpt-proxy/Test-ProxyModelMap.py        # 모델 대체 — 목록 조회 · 실패 때 규칙 — 어디서나 (가짜 게이트웨이)
python -X utf8 posco/pgpt-proxy/Test-ProxyWebSearch.py       # Claude 웹서치 메움 — 알아보기 · 답 짓기 · 오류 갈래 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyChunkedBody.py     # Transfer-Encoding 본문 411 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyCacheWarm.py       # 캐시 데우기 — 고르는 차례 · 나가는 몸 · 멈추는 조건 — 어디서나
python -X utf8 posco/pgpt-proxy/Test-ProxyRunnerWait.py      # 러너를 기다리는 대화 · 러너가 띄운 대화 — 러너 부품과 맞물려 — 어디서나
MOCK_SLOW_SEC=4 MOCK_ANSWER=tool_use python -X utf8 posco/pgpt-proxy/mock_gateway.py 18902
#   느린 비스트리밍 답 — 답 꼴은 text·tool_use·error500 · 상류가 받은 몸은 GET /gpgpta01-gpt/_mock/last
PGPT_API_KEY=<회사 키> python -X utf8 posco/pgpt-proxy/Test-AllPgptModels.py   # 회사 · 프록시가 떠 있어야

# 그림이 정말 보이나 — **회사** · 별 포트에 이 판을 띄워 두고 잰다 (새 판을 들일 때의 회사 실측은 #193)
PGPT_PROXY_PORT=18907 python -X utf8 posco/pgpt-proxy/opus5_proxy.py &
python -X utf8 posco/pgpt-proxy/hoist_live_check.py 18907      # 보정 없는 판은 못 보고 이 판은 맞히나
python -X utf8 posco/pgpt-proxy/image_lane_probe.py claude-opus-5 gpt-5.2   # 어느 자리의 그림을 보나
python -X utf8 posco/pgpt-proxy/image_tail_probe.py claude-opus-5           # tool_result 가 마지막일 때
python -X utf8 posco/pgpt-proxy/cache_ttl_probe.py                         # 캐시 1시간이 서나 — 8분 남짓 걸린다
python -X utf8 posco/pgpt-proxy/cache_usage_report.py                      # 오늘 세션이 캐시를 읽었나 · 어디서 다시 썼나

```

⚠ **눈가림 셋(`hoist_live_check.py` · `image_lane_probe.py` · `image_tail_probe.py`)은 정답을 화면에 안 찍는다** — 직결 갈래는 프록시의 `GATEWAY_BASE`
(`PGPT_PROXY_UPSTREAM`, 없으면 프록시의 기본값)로 게이트웨이에 곧바로 간다. 사내 PC 의 `ANTHROPIC_BASE_URL` 은 그림을 옮기는 로컬 프록시를 가리켜 직결이 못 된다. 정답은
곁 파일에만 적는다(`%TEMP%\*-answer.txt`). 재는 사람도 정답을 먼저 보지 않는 것이 요점이다: 아는 값을
맞히는 것은 재는 것이 아니다. `hoist_live_check.py` 는 정답과의 대조까지 스스로 하고 판정 한 줄을 낸다.

⚠ **출력 상한과 압축 길은 회사에서만 갈린다** — 집에서 초록인 것은 중계 코드까지다. 회사에서는 이 판으로 긴 턴과
압축을 돈 뒤 `/health` 를 본다: `execution_cuts`(180초 근방 절단)가 늘면 스트리밍 상한이 벽 밖이다 ·
`max_tokens_hits` 가 늘었으면 그 세션이 이어 쓰기로 넘어갔나 본다 · `compact_unstream: true`.
`proxy.log` 의 `kind=compact … transport=unstream` 줄과 그 `complete …` 의 `upstream=` 초가 압축 한 번의 길이다.

전수 스모크는 키를 `PGPT_API_KEY` 나 홈 `.claude/settings.json` 의 `ANTHROPIC_AUTH_TOKEN` 에서 읽는다.

시험들은 바탕 `proxy_rig.py`(프록시 싣기 · 빈 포트 · 가짜 게이트웨이와 프록시 띄우기 · 판정 찍기)를 곁에서 싣는다 — 위 줄을 이 폴더 밖에서 돌려도 된다.
시험은 어느 문(커밋 · 푸시 게이트)에도 안 올라 있다 — 사람이 이 줄들을 손으로 돈다.

## 상류를 볼 때

상류는 **따라가지 않는다** — 새 판을 통째로 받아 우리 덩어리를 다시 얹는 일은 없다. 같은 게이트웨이를 쓰는 이웃이라, 상류 저장소의 변경 이력(docs 폴더의
CHANGELOG)에서 프록시 줄을 가끔 읽고 우리에게 없는 고침이 보이면 그 고침만 빌려 온다(스킬 `borrow-spec-as-pair`). 빌린 것은 우리 판의 뒤 칸을 올리고
위 쓰임 표에 「(상류에서 빌림)」으로 적는다. ⚠ 빌릴 때 같은 이름의 함수 · 상수가 이미 있나 먼저 본다 — 파이썬은 뒤에 정의한 것이 조용히
이긴다. 커밋 게이트의 ruff(F811)가 그 덮어쓰기를 잡는다. 상류 판마다 빌린 것 · 안 빌린 것과 그 까닭은 `docs/research/2026-12-08-pgpt-proxy-history/README.md` 가 든다

## 안 담은 것

상류의 설치기(`Install-*.ps1` · `START-*.bat` · `PGPT.*.ps1` · `Update-Proxy.ps1` · `Reset-ClaudeCompaction.ps1`)와 Hermes · Paseo · Grok 갈래, 문서.
우리 설치는 PAISetup `install.ps1` 이 들고, 이 폴더는 그 설치가 복사해 가는 **재료**다. 상류 설치기의 압축 설정(1M 문맥 끄기 · 창 200K · 압축 비율)도 안
받는다 — 우리는 창을 1M 으로 열어 그 설정이 푸는 원인이 없다.
