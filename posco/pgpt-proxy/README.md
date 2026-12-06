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

| 파일 | 온 자리 | 무엇 |
|---|---|---|
| `opus5_proxy.py` | 상류 `app/opus5_proxy.py` v33 + 우리 덩어리 | 프록시 본체. 표준 라이브러리만 쓴다 |
| `mock_gateway.py` | 상류 `tests/` + 우리 칸 하나 | 가짜 게이트웨이 — prefill 에 400 을 내 프록시의 끝 assistant 떼기가 도는지 드러낸다(실물 게이트웨이는 지금 prefill 을 받는다 · #226). 사내망 밖에서 프록시를 끝까지 돌려 볼 때 |
| `Test-AllPgptModels.py` | 상류 `tests/` | 모델 전수 스모크 — 프록시 너머로 모델마다 「Reply OK」 한 줄. 결과는 곁 `model-results/` |
| `Test-ProxyFaults.py` | 상류 `tests/` | 비정상 응답·스트림 단절·413·surrogate·180초 절단 계수 · 머리 기다림 한도(머리 없는 스트림만 500 · 압축 · 비스트리밍은 기다린다) · 깨진 본문 400 · 모델 대체 표시 등 결함 내성 검사 |
| `Test-ProxyStreaming.py` | 상류 `tests/` | 스트림 무결성 — 이벤트 경계의 주석 · 길이 선언 SSE · 끝 이벤트 검증 · 진단 줄 |
| `Test-ProxyCompaction.py` | 상류 `tests/` | 압축 알아보기 · 출력 상한 · thinking 예산 |
| `Test-ProxyUnstream.py` | 상류 `tests/` | 비스트리밍 갈래 — 압축이 비스트리밍·18,000 으로 가나 · 짓는 SSE · 압축 답의 도구 호출과 깨진 답은 오류 |
| `Test-ProxyImages.py` | 상류 `tests/` + 우리 칸 | 그림 끌어내기 — 본문 모양 · 짝 · 계수 · 끄는 스위치 · PDF 가 제자리에서 안내 글로 바뀌나 · 옮긴 묶음의 캐시 표식(Claude Code 실물 꼴로 앞 저장 지점이 20 칸 안에 드나) (망 없음) |
| `Test-ProxyModelMap.py` | 상류 `tests/` | 모델 대체 — 게이트웨이 목록 조회 · 담아 두기 · 못 읽을 때의 규칙 · `PGPT_PROXY_MODEL_MAP` |
| `Test-ProxyWebSearch.py` | 상류 `tests/` | Claude 웹서치 메움 — 알아보기 · 답 짓기 · 안 건드릴 요청 · 오류 갈래 |
| `Test-ProxyChunkedBody.py` | (우리 것) | 본문 받기 — `Transfer-Encoding` 이 붙은 요청이 바르든 깨졌든 411 이고 상류로 안 가나 · 기록에 본문 바이트가 안 남나 |
| `Test-ProxyCacheWarm.py` | (우리 것) | 쉬는 대화의 캐시 데우기 — 간격마다 세 번에서 멈추나 · 나가는 몸이 상류 몸에서 `max_tokens` 1 · 비스트리밍만 다른가 · 캐시를 못 읽힌 답과 진 답에 멈추나 · 곁 호출과 작은 몸은 안 담나 · 같은 세션의 형제 레인 · 부모와 자식 레인 · 메인과 레인을 다른 대화로 보고 한 대화의 다음 턴은 같은 대화로 보나 · 멈춘 레인은 안 담고 메인과 도구 결과를 기다리는 레인만 데우나 · 레인이 요청을 보내는 동안 기다리는 메인 · 부모 레인이 세 번에서 안 끊기고 조용해지면 멈추나 · 러너의 알림이 오는 동안 기다리는 메인 · 부른 레인이 이어지고 다른 세션 · 곁 레인은 제 횟수대로인가 · 러너가 띄운 대화는 답하고 끝나면 안 담나 · 클라이언트 프로세스가 끝난 대화는 버리고 담은 턴이 보낸 프로세스를 아나 |
| `Test-ProxyRunnerWait.py` | (우리 것) | 러너를 기다리는 대화 — 맡기기 러너의 공유 부품(`runner_common.py`)과 이 프록시를 맞물려, 러너 한 판이 도는 동안 알림이 나가 메인 · 부른 레인이 이어지나 · 부른 레인을 명령에 든 답 파일 이름으로 하나일 때만 짚나(긴 경로 포함) · Claude 가 안 불렀거나 루프백 프록시가 아니면 안 알리나 · 답 없는 · 옛 · 꺼진 프록시 앞에서 러너가 안 붙잡히나 · Claude 러너가 싣는 머리를 이 프록시가 알아보나 |
| `pair_check.py` | (우리 것) | 프록시와 가짜 게이트웨이를 함께 띄워 「직결 400 · 프록시 200 · prefill 1번 뗐다」를 잰다 |
| `codex_websearch_check.py` | (우리 것) | Codex 검색 메움 — `/v1/alpha/search` 요청이 Responses 웹 검색으로 가고 `SearchResponse` 로 돌아오나 · 상류로 가는 `web_search` 도구가 손대지 않은 꼴인가 |
| `hoist_live_check.py` | (우리 것) | 그림 끌어내기를 **실호출로** — 직결은 못 보고 프록시 너머는 그림을 맞히나 (눈가림) |
| `image_lane_probe.py` | (우리 것) | 게이트웨이가 **어느 자리**의 그림을 보나 — 다섯 갈래를 한 그림으로 재는 눈가림 프로브 |
| `cache_ttl_probe.py` | (우리 것) | 캐시 1시간이 게이트웨이 너머에서 서나 — 1시간 갈래와 대조 갈래를 시작 간격 8분으로 두 번씩 스트리밍으로 부른다(캐시 쓰기 항은 스트리밍에만 온다 · 회사 · 결정 0174). 결과는 곁 `cache-ttl-probe-<시각>.json` |
| `cache_usage_report.py` | (우리 것) | 실제 세션이 캐시를 얼마나 읽고 다시 썼나 — Claude Code 대화 기록(`~/.claude/projects`)의 사용량을 요청마다 읽어 5분 안의 다시 쓰기(깨짐)와 5분 넘게 쉰 뒤의 읽기(1시간)를 센다. 메인이 레인(서브에이전트)을 기다리며 쉰 판(`레인대기`) · 출력 상한을 생각에만 다 쓴 응답(`생각만끊김`) · 출력 상한 뒤의 이어 쓰기 글(`이어쓰기`)도 센다(#258). 출력 상한이 도구 인자를 쓰는 도중에 자른 응답(`도구끊김`)과 그 가운데 잘린 호출이 Claude Code 의 인자 오류로 돌아온 수(`인자오류`)도 센다. 프록시 판과 무관하다 |
| `image_tail_probe.py` | (우리 것) | `tool_result` 가 **마지막**일 때(= `Read` 의 실제 꼴) 어디에 두면 보나 |
| `watchdog.ps1` | (우리 것 · PAISetup `284757c`) | 감시자 — 5초마다 `opus5_proxy.py` 를 돌리는 파이썬 프로세스가 있나 보고, 없으면 `pythonw` 로 창 없이 다시 띄운다. 뮤텍스(이름 `PGPTProxy-Supervisor`)로 한 개만 돌고, 프록시 파일과 같은 폴더에 감시 기록(watchdog.log)을 남긴다 |

## 판과 우리 덩어리

- **판 번호는 두 칸이다**(`opus5_proxy.py` 의 `VERSION_UPSTREAM` · `VERSION_OURS` — 지금 값은 거기서 읽는다). 앞 칸은 마지막으로 받은 상류 판이라
  33 에 선다. 뒤 칸은 그 위에 우리가 얹은 덩어리 수고, 앞으로 우리 고침은 이 칸이 센다
  ⚠ **`/health` 는 사람이 읽기 좋게 「33.N」 꼴 한 줄을 내지만, 판을 견주는 설치기는 두 수를 따로 정수로 읽는다** —
  점 찍힌 문자열을 그대로 견주면 `"9" > "10"` 이 되기 때문이다. 설치기는 그렇게 견주어 낮으면 갈아 끼운다
  (`install.ps1` 프록시 칸)
  ⚠ **정수 한 칸(`17`·`26`)이 도는 자리도 받는다** — 옛 판과 상류 판은 두 이름이 없어 「못 읽었다」로 떨어지고,
  그때는 **갈아 끼우는 쪽으로 기운다.** 반대로 두면 옛 프록시가 영영 안 바뀐다
- 작성자 허락 2026-09-14 (라이선스 파일은 상류에 없다 — 허락으로 든다)
- **우리 덩어리 여덟** — 상류 v33 에 없는 것이다.
  ⑴ **Codex 검색 메움**(`codex_web_search` 부터 `responses_web_search_to_codex` 까지의 함수 묶음 · `is_generation_request`
  의 `/v1/alpha/search` 줄 · `_forward_request` 의 `codex_fill` 갈래들 · 머리 설명 한 칸) — Codex 의 독립
  `/v1/alpha/search` 는 게이트웨이에 없어, 같은 게이트웨이의 `/v1/responses` + `web_search` 로 바꾸고
  `SearchResponse` 로 되돌린다(이슈 #121 · 결정 0096). 못 닿음 · 시한 · 상태 코드 가르기는 Claude 웹서치 메움의 갈래를
  함께 타되, 답은 Codex 꼴로 짓는다
  ⑵ **페이블 그대로 보내기**(`needs_model_list` · `_CLAUDE_FALLBACK_FAMILIES` 에 `claude-fable-*` 가 없다) — 상류는
  목록에 없는 페이블을 오퍼스로 바꿔 보내지만, 사람이 고르는 이름을 조용히 구해 주면 400 이 보여야 할 자리에 다른
  모델이 200 으로 답한다(결정 0164). 그래서 다른 판으로 갈지 않고 목록에 선 철자로만 보낸다(게이트웨이의 페이블은
  `claude-fable-5-1` 하이픈 그대로다). 자체 검사의 페이블 줄과 `Test-ProxyModelMap.py` 의 페이블 검사(옛 목록 400 ·
  실측 목록 200)가 이를 단언한다
  ⑶ **그림만 옮기기**(`_HOISTED_BLOCKS` 가 `{"image"}` · 회사 실측 · 결정 0165) — 상류는 PDF 도 옮긴다. 게이트웨이는
  PDF(`document`)를 자리와 상관없이 삼켜, 옮기면 `tool_result` 에 「붙였다」는 표지만 남고 모델은 PDF 가 왔다고 믿는다.
  자체 검사의 섞인 칸(`[document, image]` 에서 그림만 나간다)과 `Test-ProxyImages.py` 의 PDF 칸 · PDF + PNG 칸이 이를 단언한다
  ⑷ **옮긴 그림 묶음의 캐시 표식**(`_mark_hoisted_run` · 결정 0175) — 마지막 user 메시지에서 그림을 옮겼으면 그 묶음의
  빠진 쪽에 그 메시지의 표식을 본떠 단다(끝에 표식이 있으면 묶음 앞 `tool_result` 에, 앞에 있으면 묶음의 마지막 이름표에). 캐시는
  표식에서 뒤로 20 칸까지만 앞 요청의 저장 지점을 찾는데, 옮기기가 그림 한 장을 두 칸(이름표 · 그림)으로 늘려 그림 많은 턴이
  그 창을 넘긴다 — 그 턴은 대화 전체를 캐시 없이 다시 쓴다. 표식 한도(4)가 찼거나 그 메시지에 표식이 없으면 안 단다.
  ⚠ 게이트웨이는 요청을 Bedrock Converse 로 옮긴다(`../Claude-Posco.setting.md`) — Converse 의 캐시 표식은 `cachePoint` 블록뿐이고
  게이트웨이 너머 캐시가 걸리는 것은 실측이니(`../ENV-posco.md`), 표식은 그 블록으로 옮겨 선다. 그래서 표식은
  `tool_result` 뒤 · 글 뒤에만 단다. 그림 바로 뒤의 `cachePoint` 는 문서에도 실측에도 없다. ⚠ Bedrock 은 잇단 `tool_use` ·
  `tool_result` 를 한 칸으로 안 묶고 블록마다 센다는 남의 실측이 있다 — 그 셈법에서는 도구를 열 개 넘게 병렬로 부른 턴이 그림 없이도
  창 밖이고, 그것은 프록시가 못 구한다. 이 덩어리가 구하는 것은 한 도구 결과에 그림이 몰린 턴(PDF 쪽 · 캡처)이다.
  자체 검사의 표식 칸과 `Test-ProxyImages.py` 의 실물 꼴 칸(Claude Code 2.1.304 의 표식 배치 · 그림 12장에서 고치기 전 28 칸 →
  고친 뒤 20 칸 안 · Read 한 번에 그림 20장은 두 셈법 다 44 칸 → 20 칸 안)이 이를 단언한다
  ⑸ **사용량 칸**(`merge_usage` · `usage_text` · 결정 0175) — Claude 응답의 입력 · 캐시 읽기 · 캐시 쓰기 항을 기존
  `stream …` · `complete …` 줄에 숫자로 싣는다(아래 「진단」 칸). 자체 검사의 사용량 칸(게이트웨이 꼴 · 직결 꼴)과
  `Test-ProxyStreaming.py` 의 진단 줄 시험이 이를 단언한다
  ⑹ **캐시 수명 묶음 채움**(`fill_cache_creation` · `fill_stream_start_usage` · `CacheTtlFiller`) — Claude 응답의 사용량에 수명별 캐시 쓰기 묶음이
  없으면 총량을 5분 칸에 실어 채우고, 캐시 칸이 빈 스트림 첫 이벤트에는 자리표를 싣는다(아래 「캐시 수명 묶음 채움」 칸). `Test-ProxyStreaming.py` 의 채움 시험 둘(이벤트를
  어느 바이트에서 쪼개도 사용량 칸만 바뀌나 · 직결 꼴은 그대로인가 · 첫 이벤트의 추정이 같은 세션 앞 턴에서 오나)이 이를 단언한다
  ⑺ **쉬는 대화의 캐시 데우기**(`CacheWarmer` · `cache_warm_candidate` · `cache_warm_body` · `cache_warm_ping` · `_forward_request` 의
  `warm_key` 갈래) — 큰 대화의 마지막 실제 요청 뒤 270초마다 세 번, 그 요청을 `max_tokens: 1` · 비스트리밍으로 다시 보내 캐시를 읽힌다(아래
  「캐시 데우기」 칸 · 결정 0241). 규칙은 상류 v42 · v43 의 캐시 유지(`proxy-rs/src/warm.rs` · `712ae7f7`)에서 빌렸고 둘을 일부러 갈랐다 —
  데우는 기간(상류는 60분 · 우리는 세 번)과 진 요청 다시 보내기(상류는 20초 뒤 한 번 · 우리는 안 보낸다). 상류가 그 규칙을 고치면 여기도 본다.
  `Test-ProxyCacheWarm.py` 가 고르는 차례 · 나가는 몸 · 멈추는 조건을 단언한다
  ⑻ **오류 칸과 연속 실패 판**(`upstream_error_summary` · `FailureRuns` · `_relay_stream` 의 `error_copy` · `_forward_request` 의
  `http_error` · `failures_in_row` · `recovered` 갈래) — 상류 오류 응답은 바이트 그대로 중계하면서 앞 `ERROR_BODY_LOG_BYTES` 만 곁에 떠
  게이트웨이 오류 코드를 `complete …` 줄에 싣고, 같은 모델의 연속 실패와 그 뒤 성공을 한 줄로 닫는다(아래 「진단」 칸). Codex 는 HTTP 500 을
  본문과 상관없이 고정 문구 「We’re currently experiencing high demand…」로 바꿔 보이므로(openai/codex 의
  [api_bridge.rs](https://github.com/openai/codex/blob/78f6b113039b6cd6119bc857081d726c8924df9d/codex-rs/codex-api/src/api_bridge.rs) 가 500 을 고정 오류 하나로 · [error.rs](https://github.com/openai/codex/blob/78f6b113039b6cd6119bc857081d726c8924df9d/codex-rs/protocol/src/error.rs) 가 그 오류를 이 문구로), 어느 층이
  졌나(P-GPT 코드 — `P003` 프로바이더 응답 · `P099` 게이트웨이 내부 · HTML 은 앞단, `../errors-Posco.setting.md`)는 이 기록에만 남는다.
  ⚠ 진 요청은 이 덩어리도 다시 보내지 않는다(결정 0202) — Codex 가 HTTP 요청 · 스트림 끊김을 제 손으로 다시 보낸다
  (Codex [설정 문서](https://learn.chatgpt.com/docs/config-file/config-reference)의 제공자 키 request_max_retries 기본 4 · stream_max_retries 기본 5). `Test-ProxyStreaming.py` 의
  5xx 기록 시험이 오류 칸(`result=http_error` · `error_code`)을 단언한다. 연속 실패 · `recovered` 줄은 영구 시험이 없다 — 커밋 때 가짜
  게이트웨이로 한 번 쟀다(그 커밋 메시지)
- **우리가 먼저 재고 지은 둘은 상류가 같은 꼴로 들여 상류 코드가 든다** — 그림 끌어내기(v31 · 이슈 #76) · Claude
  웹서치 메움(v27 · 이슈 #118 · 결정 0087). 무엇이 같았고 무엇을 더 받았나는 결정 0163.
  그 가운데 그림 끌어내기가 옮기는 블록은 위 ⑶ 이 바꾼다
- **상류 v33 에서 달라진 곳 — 우리 덩어리 말고** — 주석과 docstring 은 우리 꼴이다(코드 룰 [Comment Shape] · 서술은
  한국어). ruff 고침 다섯(예외를 다시 낼 때 원인 연결 셋 · 람다가 반복 변수를 값으로 묶기 · 안 쓰는 `import`)은 동작을 안
  바꾼다. 그 밖에 시험 파일의 프록시를 찾는 경로 줄(상류는 `app/` 아래, 우리는 같은 폴더) ·
  `Test-ProxyImages.py` 의 가짜 키(`xxxx` 꼴 — 배포본 뽑기의 「새면 안 되는 꼴」을 비켜선다 · `dist.manifest.conf`) ·
  `mock_gateway.py` 의 느린 비스트리밍 답 한 칸(`MOCK_SLOW_SEC` · `MOCK_ANSWER` · `_mock/last` — 비스트리밍 갈래를
  사내망 밖에서 잴 때) · 하이쿠 곁말의 출처 표기에서 뺀 우리 계정 이름(배포본 뽑기가 그 이름을 「새면 안
  되는 글자」로 문다). 상류가 CRLF 인 것은 이 저장소 규칙(`.gitattributes`)이 LF 로 눕힌다
- **ruff** — 이 폴더 전체가 전역 판정을 받는다(뿌리 `ruff.toml` 이 빼는 파일이 없다)

## 무엇을 쓰고 무엇이 노나

칸마다 회사 로그 실측이 든다 — 25시간 3039줄(2026-09-15 08:04 ~ 09-16 09:03) + Gemini·Codex 탐침 한 판씩.
그 실측은 옛 판(`17.x`) 때 것이다. **`26.x` · `33.x` 에서 새로 든 칸은 그 칸이 회사 실측을 따로 적지 않았으면 회사에서
아직 안 쟀다** — 그 칸의 근거는 상류의 회사 실측(같은 게이트웨이)이고, 그렇게 적었다. 무엇을 회사에서 재야 하나는 이슈 #193 이 든다.
**「논다」는 걷을 후보다** — 우리 클라이언트가 안 보내는 요청에만 걸린다. 걷는 근거가 설정 · 코드 · 실측으로 서면 걷고,
클라이언트가 그 꼴을 안 보낸다는 것에만 기대면 회사에서 잰 뒤 걷는다(결정 0201 · 회사 실측 #226).

| 프록시가 하는 일 | 우리 |
|---|---|
| `/v1/messages` — 끝의 assistant 마디 제거 · `system` 역할 마디를 `user` 로 · 같은 역할 병합 · `temperature`/`top_p` 제거 | **쓴다** (Claude Code) — `trimmed_prefills` 가 센다(회사에서 1회 · #226 ②). `temperature`/`top_p` 떼기는 Bedrock 의 400 을 막는다 — Opus 5 는 1 이 아닌 `temperature` 와 모든 `top_p` 를(`deprecated for this model`), sonnet-4.6 은 둘을 함께 보내면(`cannot both be specified`) 거절한다(회사 실측 2026-10-30 · #226). 끝 assistant 떼기와 system→user 는 게이트웨이 탓이 아니다 — 게이트웨이는 prefill 네 꼴과 system 세 꼴을 다 받는다(#226 ⑩). 프록시 안의 압축 알아보기 · 압축 이어 쓰기 알아보기 · 웹서치 질의 알아보기가 「마지막 메시지는 user」에 기대고, system→user 가 맨 앞 system 을 머리 떼기에서 살려서 둔다 |
| **모델 대체**(v32 · `resolve_claude_model`) — 목록이 이름을 정하는 요청(대체 대상 하이쿠 · `claude-sonnet-5*` 와 철자를 고를 대시 이름)일 때만 게이트웨이 `/v1/models` 를 그 요청의 키로 읽어(키마다 10분 · `PGPT_PROXY_MODEL_LIST_TTL_SEC` · 시한 5초 · 못 읽으면 60초 쉰다) 목록에 있으면 그대로, 없으면 대체 대상만 같은 계열의 가장 새 판으로 보낸다. 판 없는 `claude-sonnet-5`(날짜 꼬리 포함 · 자동 모드 분류기)만은 `CLAUDE_SONNET5_SUBSTITUTE` = `claude-sonnet-5.5` 가 목록에 있으면 그리로 가고, 그 이름의 작은 비스트리밍 요청(분류기 1단계 · 상한 64)은 `max_tokens` 를 `CLASSIFIER_S1_MIN_TOKENS`(`PGPT_PROXY_CLASSIFIER_MIN_TOKENS` · 기본 1024 · `0` 이면 끈다)로 올린다(로그 칸 `max_tokens_floor=`). 분류기 요청은 응답 머리를 `CLASSIFIER_HEAD_WAIT_SEC`(`PGPT_PROXY_CLASSIFIER_HEAD_WAIT_SEC` · 기본 20초 · `0` 이면 끈다)까지만 기다리고, 안 오면 `CLASSIFIER_HEAD_RETRIES`(기본 1)번 새 연결로 다시 보낸다(로그 줄 `classifier head wait … attempt=N/M` · `/health` 의 `classifier_head_retries`) — 게이트웨이가 가끔 분류기 요청 하나에 머리 없이 서고 Claude Code 는 70 ~ 120초 뒤 명령을 거절한다. 판정만 하는 글이라 두 번 가도 무엇도 안 바뀌어 생성 턴을 다시 안 보내는 원칙의 밖이다. 다 머리 없이 끝나면 머리 절단과 같은 500 이다. 200 으로 왔는데 판정 꼴(`<severity>`)이 없이 `end_turn` 으로 끝난 답(빈 답 · 열다 만 태그)도 `CLASSIFIER_EMPTY_RETRIES`(`PGPT_PROXY_CLASSIFIER_EMPTY_RETRIES` · 기본 1 · `0` 이면 끈다)번 새 연결로 다시 보내고(로그 줄 `classifier answer without verdict … attempt=N/M` · `/health` 의 `classifier_empty_retries`), 다시 보내도 비면 그 답이 그대로 간다 — 잘림(`max_tokens`)과 오류는 다시 보내지 않는다. 4.6 은 긴 2단계 답에서 생각을 `</thinking>` 밖으로 늘어놓아 Claude Code 가 판정으로 안 읽고, 5.5 는 꼴을 지키지만 64 · 256 상한에서는 글 없이 잘린다(결정 0290). 판 박힌 `claude-sonnet-5-5`(`/model` 의 Sonnet 5.5)는 목록의 5.5 그대로다. 목록을 못 읽으면 고정 규칙(하이쿠는 아래 하이쿠 칸 · 판 없는 `claude-sonnet-5` 는 `claude-sonnet-5.5` · 나머지 `claude-sonnet-5*` 는 `CLAUDE_SONNET_SUBSTITUTE` = `claude-sonnet-5.5`)으로 간다. `-latest` 같은 판을 안 박은 별칭은 대상이 아니다 — 우리 클라이언트는 안 보내고(회사 로그 모델 줄 1,373 에 0 · 2026-10-30 · #226) 보내면 400 이 보인다(0164). `PGPT_PROXY_MODEL_MAP`(`glob=target;…`)이 목록보다 먼저다. `PGPT_PROXY_MODEL_LIST_TTL_SEC=0` 이면 고정 규칙만 | **쓴다 · 758회**(`claude-sonnet-5` · 옛 판 실측) — 그 이름은 자동 모드 분류기다: Opus 5.5 세션에서도 `classifier_request_started model=claude-sonnet-5[1m] stage=xml_s1`(Claude Code 2.1.316 · 서버 검토를 끈 판 · 2026-11-02) — 게이트웨이는 서버 검토를 떨궈 클라이언트 분류기로 물러난다(`../ENV-posco.md`). `ANTHROPIC_MODEL` 은 메인 세션의 모델 하나만 못박고, Claude Code 가 스스로 부르는 곁 호출(서브에이전트·요약·모델 피커의 다른 칩)은 그 못을 안 타고 제 이름을 보낸다. 목록 조회는 회사에서 섰다(2026-10-18 · `model_list_fetches` 1 · `failures` 0 · 목록 28 · `by=list` · #193 ③㉤). 메인 턴은 대시 이름(`claude-opus-5-5`)이라 목록을 읽지만 키마다 10분에 한 번이다. 점 표기 · 판 없는 이름(`claude-opus-5`)은 안 읽는다. `claude-fable-*` 는 대상이 아니라 철자만 고른다(우리 것 ⑵ · 결정 0164) · 회사 실측 2026-11-02 의 목록(Claude 열하나 · `claude-sonnet-5` 없음)은 #228 |
| 하이쿠 → `claude-haiku-5.5` (`CLAUDE_HAIKU_SUBSTITUTE` · 상류 v18) — 위 목록을 못 읽었을 때의 자리 | **쓴다** — 게이트웨이의 하이쿠는 `claude-haiku-5.5` 한 판이다(`GET /v1/models` 실측 2026-11-02 · #228). Claude Code 가 곁 호출에 박는 하이쿠 이름(옛 판 · 날짜박은 판)은 그 판과 어긋나 그대로 보내면 `400`(「모델을 찾을 수 없습니다」)이다. **이름을 목록으로 안 잡고 규칙으로 잡는다** — 클라이언트가 아는 하이쿠 이름이 열둘이라 판이 오를 때마다 샌다. 목록을 읽은 판은 목록이 먼저라 이 규칙은 안 걸린다 |
| 대시 모델 ID 복원 — `claude-opus-5-5` → `claude-opus-5.5` · 목록이 대시 철자를 들면(`claude-fable-5-1`) 그대로 | **쓴다** — 설치기가 심는 이름이 다 대시다(CLI 카탈로그가 아는 철자라야 `[1m]` 이 붙는다). 게이트웨이 철자는 모델마다 달라 목록이 고른다. 목록을 못 읽으면 점 표기로 가 그 판의 페이블은 `400` 이다. 별칭과 한 함수(`normalize_claude_model_id`)라 바뀌면 로그 한 줄이 찍힌다. **응답의 `model` 칸은 답한 모델의 하이픈 꼴로 돌려준다**(`echo_requested_model` · 스트림 `message_start` · 비스트리밍 본문 · 대체한 응답도) — VS Code 확장은 하이픈 꼴만 읽어 `claude-opus-5.5` 를 「The previous model」로 띄웠다(#230 · 회사 실측 2026-11-02) |
| **대체 표시**(v29 · v32) — 바꿔 보낸 호출은 `proxy.log` 에 `SUBSTITUTED <보낸 이름> -> <간 이름> by=list·fixed·config` 로, 철자만 고친 것은 `restored` 로 따로 적는다 · `/health` 의 `model_substitutions` · 응답 머리 `x-pgpt-model-substituted`(`/v1/messages` 만 · Codex 는 안 받는다) | **쓴다** — 바꿔 보낸 200 을 그 모델이 된 것으로 읽지 않게 한다. 모델이 게이트웨이에 있나는 프록시가 아니라 직결로 잰다(`scripts/probe-gateway-models.sh`) |
| 빈 도구 `description` 채우기(`patch_tool_descriptions`) — Claude 의 `/v1/messages` 본문의 최상위 `tools` 만. Responses · `/v1beta` · `/v1/chat/completions` 와 웹서치 · Codex 검색 메움이 지은 본문은 손대지 않는다 | **쓴다 · 6회** (Claude Code) — 게이트웨이가 Messages 를 Bedrock Converse 로 옮기고(`../Claude-Posco.setting.md`) Converse 의 도구 설명은 한 글자 이상이어야 한다. Responses 는 빈 설명을 그대로 받는다 — 최상위 함수 도구도, Codex 가 MCP 도구를 싣는 namespace 의 안쪽 · 바깥도(`gpt-5.6-sol` · `gpt-6-astra` 다 200 · 회사 실측 2026-10-30 · #226 ⑮ ⑰). ⚠ `description` **칸 자체가 없으면** Responses 도 400 이다(`Missing required parameter` · 같은 날 · #226) — 지금 Codex 는 빈 글자를 실어 안 걸린다. 그 400 이 Codex 에 보이면 칸이 없을 때만 채우는 갈래를 Responses 에 되살린다 |
| **Claude 웹서치 메움**(v27 · v28) — 서버 도구 `web_search_*` 를 선언하고 마지막 user 글이 하위 요청 머리(「Perform a web search for the query:」)로 시작하는 요청을 게이트웨이의 제미나이 검색(`googleSearch` grounding · `PGPT_PROXY_WEB_SEARCH_MODEL` · 기본 `gemini-3.8-flash`)으로 메워 `server_tool_use` · `web_search_tool_result` · `text` 세 칸으로 지어 돌려준다. 출처는 구글 경유 주소 그대로 싣고, 허용 · 막는 도메인은 제미나이가 준 도메인 · 제목을 눕혀 견준다. 게이트웨이에 못 닿거나 90초를 넘기면 검색 오류 칸으로 답한다 · `/health` 의 `web_search_filled` · `web_search_failed` · `web_search_empty` · 끄려면 `PGPT_PROXY_WEB_SEARCH=0` | **쓴다** — 게이트웨이가 그 선언을 클라이언트 `tool_use` 로 되돌려 아무도 검색하지 않아 결과 0 건이던 자리다(사내 실측 2026-10-08 · #118). 제미나이 grounding 이 실제 웹을 찾는 것은 실측됐다. 머리로 알아보는 조건과 허용 도메인 견주기는 회사에서 섰다(2026-10-18 · `web_search_filled` 4 · `empty` 0 · `failed` 0 · 허용 도메인 칸의 출처 셋이 다 python.org · #193 ③㉢). 출처를 원래 주소로 풀지 않는 까닭 — 사내 웹필터가 구글 클라우드를 200 차단 페이지로 받아, 3xx 와 `Location` 을 기다리는 풀기가 출처 14 개에 하나도 못 풀었다(결정 0165). Claude 를 안 거치므로 상류 호출은 하나다. ⚠ 게이트웨이가 왜 그 선언을 바꾸는지는 밖에서 안 보여, 게이트웨이가 바뀌면 이 칸이 조용히 어긋날 수 있다 |
| **(우리 것)** Codex 의 `/v1/alpha/search`를 게이트웨이의 `/v1/responses` + `web_search`로 메워 `output` · `results`를 돌려준다(위 ⑴) · 못 닿음 · 90초 · 상태 코드 가르기는 위 칸의 갈래를 함께 탄다 | **쓴다 · 상류 능력 사내 실측 2026-10-09** — 같은 게이트웨이의 Responses 웹 검색이 `search`와 `open_page`를 수행하고 URL 인용을 돌려주는 것을 확인했다(#121). Codex 설정은 루프백 `base_url` · `supports_standalone_web_search=true` · `web_search="live"`. 계수는 Claude 웹서치와 같은 `web_search_*` 를 쓴다 — `/health` 로는 둘이 안 갈린다 |
| **그림 끌어내기**(v31 · `_hoist_tool_images`) — `tool_result` 안의 `image` 를 같은 user 메시지의 마지막 `tool_result` **바로 뒤**로 옮기고, 옮긴 그림마다 앞에 `[image from tool result <id>]` 이름표를, 빈 자리에 「[image attached after this tool result]」를 적는다. `document`(PDF)는 안 옮긴다(우리 것 ⑶) — 옮기기 앞에 아래 「PDF 안내 글」 칸이 글로 바꾼다. 역할 합치기 **뒤**에 돌고, 옮기는 그림의 `cache_control` 은 뗀다 · 마지막 user 메시지의 묶음 양쪽에 캐시 표식을 세운다(우리 것 ⑷) · `/health` 의 `hoisted_tool_images`(옮긴 그림 수) · `hoist_cache_marks`(단 표식 수) · `hoist_cache_marks_skipped`(한도가 차 못 단 수) · 끄려면 `PGPT_PROXY_HOIST_TOOL_IMAGES=0` | **쓴다** — 게이트웨이가 `tool_result` 안의 그림만 200 에 버리고 같은 바이트가 형제 블록으로 서면 읽는다(눈가림 실측 2026-09-22 · 이슈 #76). ⚠ 그림을 `tool_result` **앞**에 끼우면 짝 검사가 400 을 낸다 — 그래서 뒤로만 간다. 이 자리(이름표 · 뒤따르는 글 앞)는 회사에서 섰다(2026-10-18 · 눈가림 어긋남 0 · Claude Code 가 PNG 글자 `KRAKEN-7391-VOLT` 를 맞혔다 · #193 ③㉠). ⚠ **PDF(`document`)는 옮기지 않는다** — 게이트웨이가 자리와 상관없이 삼킨다(직결 · `tool_result` 안 · 옮긴 자리 셋 다 「안 보인다」 · #193 ③㉡ · 결정 0165). 옮기면 `tool_result` 에 「붙였다」는 표지만 남아 모델이 PDF 가 왔다고 믿는다. 회사에서 PDF 를 읽는 길은 페이지를 그림으로 그려 여는 것이다 — Read 가 poppler(`pdftoppm` · 설치기가 Claude 와 함께 깐다)로 스스로 그렇게 열어 이 그림 옮기기를 탄다(회사 실측 2026-10-18 · 두 판 다 첫 표의 값을 맞혔다 · #193 ③㉡ 뒤집기 코멘트). 감긴 PDF 는 `drm-office-read`(결정 0094). ⚠ **옮기면 블록 수가 늘어 캐시가 앞 요청을 못 찾을 수 있다** — 캐시는 표식에서 뒤로 20 칸까지만 찾고, `tool_result` 안에서 한 칸이던 그림이 밖에서는 이름표와 두 칸이 된다. 그래서 묶음 양쪽에 표식을 세운다(우리 것 ⑷). `hoist_cache_marks_skipped` 가 오르면 그 턴들은 대화 전체를 캐시 없이 다시 쓴 것이다 |
| **PDF 안내 글**(상류 v34 `3b1b3ad` · `_note_documents`) — user 턴과 그 안 `tool_result` 의 `document` 블록을 글로 바꾼다. PDF 는 「게이트웨이가 버려 이 파일은 안 보인다 · 짐작하지 마라 · Read 의 `pages` 로 다시 열어라 · 감긴 파일이면 `drm-office-read`」 안내(`_DOCUMENT_NOTE_TEXT`)로, 글 원본(`source.type` 이 text)은 그 글로. `cache_control` 은 제자리에 남긴다 · 역할 합치기 뒤 · 그림 끌어내기 앞에 돈다 · `/health` 의 `documents_noted` · 끄려면 `PGPT_PROXY_DOCUMENT_NOTE=0` | **쓴다** — Claude Code 는 작은 PDF 를 `pages` 없이 읽으면 `document` 블록으로 보내고, 게이트웨이가 그것을 삼켜 모델은 첫 문장도 못 받은 채 붙었다고 믿는다(회사 실측 2026-10-30 · VS Code 확장 2.1.314 · `hoisted_tool_images` 0 → 0 · #226 ⑥). 안내 글이 모델을 그림으로 여는 길(위 칸의 `pages`)로 돌린다. 상류의 안내 글은 우리 설치에 없는 스킬을 가리켜 글만 우리 길로 바꿨다 |
| **(우리 것)** **잘린 호출 알림**(`_note_truncated_calls` · `PGPT_PROXY_TRUNCATION_NOTE` · 기본 켬) — user 턴의 `tool_result` 가운데 Claude Code 의 인자 오류(`<tool_use_error>InputValidationError:` 로 시작하고 「could not be parsed as JSON」 이나 「The required parameter」 가 든 것)에 사실 한 줄을 덧붙인다: 이 게이트웨이는 스트림 응답 하나를 출력 상한(생각 포함)에서 끝내고, 거기서 잘린 호출은 같은 크기로 다시 보내도 잘리니 여러 번에 나눠 보내라. 붙이는 글은 오류 글과 상한 값만으로 정해져 같은 메시지가 이력으로 다시 와도 같은 바이트다(캐시 접두사가 안 흔들린다) · 스트림 상한이 꺼져 있으면(`0`) 안 붙인다 · `/health` 의 `truncation_notes`(붙인 횟수 — 이력으로 다시 실려 온 것도 센다) · 끄려면 `PGPT_PROXY_TRUNCATION_NOTE=0` | **쓴다 · 회사 실측 아직** — 출력 상한이 도구 인자를 가운데서 자르면 Claude Code 는 인자 오류를 돌려보내고 모델은 같은 큰 호출을 다시 짓는다(회사 하루에 둘 — JSON 이 안 읽힌 Edit 와 `command` 가 빠진 Bash · #294). 오류 글은 「잘렸을 수 있다」까지만 말하고 상한이 있다는 것은 프록시만 안다. 잘렸다고 단정하지 않는다 — 같은 오류는 상한과 무관하게 깨진 인자에도 온다. 미리 나눠 짓게 하는 쪽은 코드 룰 [Small Writes] 가 들고, 이 칸은 룰이 안 실리는 턴과 못 피한 끊김을 받는다 |
| 상류 연결 — 요청마다 새로 열고 응답을 다 읽으면 닫는다(`UpstreamTarget` · **(우리 것)** 상류 v33 의 keep-alive 풀을 걷었다) | **쓴다** — 다시 써서 아끼는 것이 접속 한 번의 손잡기뿐이다(회사 실측 p50 15.1 ms · 최대 46.4 ms · #226 ⑧ — 게이트웨이가 요청에 쓰는 평균 6.9초의 0.2%). 다시 쓰면 앞단이 쉬는 연결을 **정확히 30.0초**에 닫는 것과 겨루고(`front closed idle connection after 30.0s: EOF (FIN)`), 꺼낸 연결이 응답 전에 끊기면 다시 보내야 한다. 실패한 요청은 다시 보내지 않는다 — 게이트웨이가 이미 처리 중일 수 있어 생성이 두 번 돈다. 클라이언트(Claude Code · Codex)는 오류를 받으면 스스로 다시 보낸다(`cli-log` `attempt 1/11` · 결정 0202) |
| Anthropic · OpenAI SSE 가 침묵하면 `KEEPALIVE_SEC`(기본 15초)마다 `: keepalive` 주석 한 줄을 클라이언트에 흘린다(상류 v18) — 게이트웨이가 생각 조각을 안 흘려 Claude Code 의 바이트 유휴 워치독이 끊던 자리. **완성된 이벤트 사이에만 끼운다**(v24). `PGPT_PROXY_KEEPALIVE_SEC=0` 이면 끈다 | **쓴다 · 132회** (Claude Code · 옛 판 실측). ⚠ 180초 벽은 못 넘는다 — 유휴가 아니라 요청 실행 시계다(`../ENV-posco.md`) |
| **스트림 무결성**(v23 · v24) — SSE 는 늘 chunked 로 다시 싼다 · 끝 이벤트(`message_stop` · `response.completed`)를 확인하고, 없이 닫히면 끝 표시 없이 닫아 클라이언트가 잘린 응답으로 안다 · 오류 이벤트는 그대로 넘기고 센다 | **쓴다** — 옛 판에서 가짜 게이트웨이로 재현한 결함 둘을 막는다(2026-10-07): 이벤트 도중에 쉬면 주석이 이벤트 한가운데 끼어 그 이벤트가 깨지던 것 · 길이를 선언한 SSE 에 주석이 얹혀 끝 이벤트가 잘리던 것. 실제 게이트웨이에서 얼마나 잦은지는 모른다 |
| **(우리 것)** **캐시 수명 묶음 채움**(`PGPT_PROXY_FILL_CACHE_TTL` · 기본 켬) — Claude 응답의 `usage` 에 캐시 쓰기 총량(`cache_creation_input_tokens`)만 있고 수명별 묶음(`cache_creation`)이 없으면 `{"ephemeral_5m_input_tokens": 총량, "ephemeral_1h_input_tokens": 0}` 을 채운다. 스트림은 `message_start` · `message_delta` 이벤트를, 압축 길은 지어 내는 답을 고친다. 게이트웨이의 `message_start` 는 캐시 칸 없이 `{"input_tokens":0,"output_tokens":0}` 로 오는데(실제 값은 `message_delta` 에만 온다), 확장 웹뷰는 스트림 동안 `message_start` 의 사용량으로만 타이머를 다시 맞추고 CLI 가 내보내는 `assistant` 메시지도 그 값을 싣는다 — 그래서 그 이벤트에 자리표를 싣는다(`fill_stream_start_usage`): 캐시 쓰기 `START_CACHE_WRITE_PLACEHOLDER`(5분 칸) · `input_tokens` 는 같은 세션(`metadata.user_id` 의 세션 번호) 앞 턴의 총 입력. CLI 는 `message_delta` 의 칸이 0보다 크면 그 값으로 덮어 세션 기록 · 비용 셈은 실제 값이 된다. 고치는 이벤트를 다 받아야 다시 쓸 수 있어 Claude 스트림은 완성된 이벤트 단위로 내보낸다 — 그 밖의 바이트는 그대로다. 묶음이 이미 있으면(직결) 안 건드리고, 그대로 중계하는 비스트리밍 응답(자동 모드 분류기 등)은 길이를 안 바꾸려고 안 고친다 · `/health` 의 `cache_ttl_filled`(채운 응답 수) | **쓴다 · 회사 실측 아직** — 게이트웨이는 총량만 싣고 수명별 묶음을 뺀다(결정 0174). VS Code 확장(2.1.325)은 그 묶음의 5분 · 1시간 칸으로 캐시 수명을 정해 남은 시간 타이머를 띄우고, 묶음이 없으면 수명을 모른다고 보고 안 띄운다 — 스트림 중에는 `message_start` 만 보므로 거기 묶음이 없으면 창을 다시 불러올 때(세션 기록을 다시 읽을 때)만 뜨고 턴마다 다시 맞춰지지 않는다. 5분 칸에 싣는 까닭은 게이트웨이의 캐시 수명이 5분이라서다(`../ENV-posco.md` 「캐시 1시간」). 캐시 쓰기가 0인 턴은 수명을 새로 못 정하지만 확장이 앞 턴의 수명을 이어 쓴다. 회사에서 `cache_ttl_filled` 가 오르는데 타이머가 안 뜨면 확장이 읽는 칸이 바뀐 것이다 |
| **(우리 것 · 상류 v42 에서 빌림)** **캐시 데우기**(`PGPT_PROXY_CACHE_WARM_CYCLES` · 기본 3 · `0` 이면 끈다 · 간격 `PGPT_PROXY_CACHE_WARM_INTERVAL_SEC` · 기본 270초) — 끝까지 받은(200) Claude 스트림 턴의 상류 몸을 대화마다(세션 번호 · 모델 · `system` 지문 · 캐시 표식을 뺀 첫 메시지 지문 — 서브에이전트는 부모와 세션 번호가 같고 같은 종류의 형제 레인은 `system` 까지 같아, 레인마다 다른 것은 첫 메시지인 봉투다 · 레인이면 요청 머리 `x-claude-code-agent-id` 의 레인 번호까지 — 메인의 앞머리를 물려받는 포크와 같은 봉투의 레인 둘이 갈린다) 하나씩, 대화 여덟까지 메모리에만 기억한다(셋이면 레인 셋에 메인이 빠진다). 여덟이 넘치면 몸이 가장 작은 대화 — 놓쳤을 때 다시 쓰는 양이 가장 작은 대화 — 가 빠지고, 크기가 같으면 최근 것이 남는다(도구 결과를 기다리는 레인 여럿이 몰려도 봉투 위에 대화를 쌓은 메인 · 자식을 기다리는 부모가 밀려나지 않게. 메인보다 큰 레인이 여덟을 채우면 메인이 빠진다). 그 대화가 간격만큼 쉬면 같은 몸에서 `max_tokens` 를 1 로 · `stream` 을 끄고 다시 보내 캐시를 읽히고, 마지막 실제 요청 뒤 세 번 보내면 멈춘다(4분 30초 · 9분 · 13분 30초에 나가 18분쯤까지 산다). **레인을 기다리는 대화는 그 레인이 요청을 보내는 동안 세 번에서 안 끊긴다** — 레인 번호 머리가 선 요청이 올 때마다 같은 세션의 메인과, 그 요청의 머리 `x-claude-code-parent-agent-id` 가 댄 부모 레인의 횟수를 처음부터 센다(메인 · 부모마다 가장 나중에 담긴 몸 하나만 — 압축 · 모델 바꿈 앞의 옛 몸은 제 횟수에서 멈춘다). 레인이 조용해지면 그 뒤 세 번째에서 멈춘다. **러너(claude-background · agy-background · codex-copilot-background)를 기다리는 대화도 같다** — 러너는 부른 쪽이 Claude 이고(환경의 `CLAUDE_CODE_SESSION_ID`) 요청이 루프백 프록시를 지날 때 60초마다 로컬 문 `POST /runner-wait {"session", "lane"}` 에 알리고(상류로 안 넘긴다), 프록시는 그 세션의 메인과 알림의 레인(러너를 띄운 레인 — 러너가 그 레인의 기록에서 찾는다 · 못 찾으면 빈 글)의 횟수를 처음부터 센다. 꼴이 틀린 알림은 400 이다. 러너가 끝나거나 죽어 알림이 멎으면 그 뒤 세 번째에서 멈춘다. 담는 조건 — 세션 번호가 있다 · 몸이 100 KB 이상이다 · `cache_control` 표식이 있다 · 생각이 예산 꼴(`thinking` 의 `type` 이 `enabled`)이 아니다 · 압축이 아니다. **레인은 도구 결과를 기다리며 멈췄을 때만 담는다** — 요청 머리 `x-claude-code-agent-id` 가 있으면 레인이다(메인의 요청에는 없다). 레인의 응답이 도구 호출에서 멈췄으면(앞에서 기다리는 자식 레인 · 긴 명령) 담고, 턴을 끝냈거나 보고 도구(`SubagentHandback`)만 부르고 멈췄으면 안 담고 그 대화의 옛 몸도 걷는다 — 확보한 수명(`cache_warm_alive_until`)은 남긴다. 메인은 턴을 끝내도 담는다. **러너가 띄운 `claude -p`(요청 머리 `x-agent-runner` — Claude 러너가 루프백 프록시를 지날 때만 싣는다)도 레인과 같다** — 도구 결과를 기다리는 동안만 담고 답하고 끝나면 안 담는다. 사람이 손으로 띄운 `claude -p` 는 메인이다. 클라이언트가 그 머리를 안 보내면 모든 대화가 메인으로 보여 다 담긴다. 답이 200 이 아니거나 캐시를 못 읽혔으면(`cache_read` 0) 그 대화는 버리고 다시 보내지 않는다. 같은 대화의 실제 요청이 지면 담아 둔 몸을 버린다(사람이 끊은 판은 둔다). **창을 닫은 대화는 안 데운다** — 담을 때 루프백 접속의 상대 포트로 그 요청을 보낸 클라이언트 프로세스(PID)를 찾아 두고(`client_pid` · Windows TCP 표), 데울 차례에 그 프로세스가 끝났으면(`process_gone`) 보내지 않고 버리고 `cache warm drop session=… conv=… client ended pid=…` 한 줄을 남긴다. 확보한 수명은 그 끝까지 둔다. PID 를 못 찾았거나 Windows 가 아니면 지금처럼 세 번까지 데운다 · `/health` 의 `cache_warm_cycles` · `cache_warm_sessions` · `cache_warm_sent` · `cache_warm_failed` · `runner_waits`(러너의 알림 수) · `cache_warm_alive_until`(응답 번호마다 캐시가 살아 있다고 이미 확보한 끝 시각 — 진짜 요청이나 캐시를 읽힌 데우기의 시작에 300초를 더하고, 데우기가 못 읽혔거나 진짜 요청이 지면 지운다 · 이어 묻기 훅이 이 값으로 캐시가 산 레인을 통과시킨다) · 기록 `cache warm session=<세션 앞 8자> conv=<대화 열쇠 지문 앞 8자> HTTP 200 cache_read=… bytes=… total=…s` · 멈춘 레인 · 끝난 러너 대화를 안 담을 때 `cache warm skip session=… conv=… lane stopped|runner stopped stop_reason=… id=<응답 번호>` · 러너의 알림마다 `runner wait session=<세션 앞 8자> lane=<레인 번호 · 없으면 -> restarted=<다시 센 대화 수>` · 데울 만한 요청이 그 대화 열쇠에서 처음 보는 갈래 값(effort · 생각 꼴 · 값을 남기는 머리와 user_id 칸 · 도구 묶음)을 들고 오면 `cache warm shape session=… conv=… bytes=… model=… effort=… thinking=… header_values=[…] user_values=[…] tools=… built_in=… mcp=… max_tokens=… headers=… top=… meta=… user_id=… system=<지문>/<길이> system_heads=[…] first=<지문>/<길이> messages=…` 한 줄로 그 요청의 꼴을 남긴다 — 메인 · 레인 · 그 자식 레인 · 한 열쇠를 나눠 쓰는 포크를 요청의 무엇이 가르나를 견주는 재료다(칸의 이름과, 갈래를 가를 만한 이름의 값만 짧게 · 인증 값과 메시지의 글은 없다) | **쓴다 · 회사 실측 아직**(#258) — 게이트웨이의 캐시는 5분이면 사라져(`../ENV-posco.md` 「캐시 1시간」), 잠깐 자리를 비우거나 레인을 기다린 뒤의 첫 요청이 대화 전체를 다시 쓴다(회사 9일에 25건 · #258). 「5분 안에 읽히면 수명이 새로 선다」와 「`max_tokens: 1` · 적응형 생각 꼴을 게이트웨이가 받는다」는 상류의 회사 실측이다(같은 게이트웨이 · 2026-11-13 · 4분 간격으로 12분까지 `cache_read` 유지) — 우리 프록시 너머로는 안 쟀다. ⚠ **사람이 보내지 않은 요청이 그 사람의 키로 나간다** — 큰 대화가 쉴 때마다 최대 세 번이고(레인을 기다리는 대화는 그 레인이 요청을 보내는 동안 · 러너를 기다리는 대화는 러너가 알려 오는 동안 계속), 창을 닫은 대화에는 클라이언트 프로세스가 끝났으면 안 나간다(그 프로세스를 못 찾은 대화에는 나간다). ⚠ 확장의 캐시 타이머는 데우기를 모른다 — 5분에 「식었다」로 보이는 동안에도 캐시는 살아 있다. ⚠ 간격을 300초 가까이 늘리면 늦게 닿은 요청이 캐시를 읽지 않고 대화를 다시 쓴다(쓰기 1.25배) — 고르는 틱 5초와 게이트웨이의 첫 바이트(회사 실측 2~21초 · #237)가 그 안에 들어야 한다. 270초는 여유가 30초다 — 기록에 `cache_read=0` 으로 버린 줄이 보이면 240초로 내린다(상류가 같은 게이트웨이에서 읽히는 것을 잰 간격) |
| **출력 상한**(v26) — Claude 요청의 `max_tokens` 를 그 요청이 타는 길의 시한 안으로 **낮춘다**(안 올린다): 스트리밍 12,500(`PGPT_PROXY_STREAM_MAX_TOKENS`) · 비스트리밍 18,000(`PGPT_PROXY_NONSTREAM_MAX_TOKENS`) · `enabled` thinking 예산은 상한의 절반 이하로. `0` 이면 그 길은 클라이언트 값 | **쓴다** — 회사 실측(2026-10-30 · #226 ④ ⑦): 64,000 으로 와 10,000 으로 깎인 217건 가운데 상한에 닿은 턴이 0건이고, 같은 꼴을 프록시 없이 보낸 생각 턴은 앞단 300초 벽에 504 로 졌다(n=1) — 상한은 생각 예산도 함께 눌러 그 벽 앞에서 끝낸다. 긴 턴이 180초에 `HTTP 500` 으로 잘리면 Claude Code 가 같은 요청을 최대 10번 다시 보냈다. 상한에 닿으면 `stop_reason=max_tokens` 로 끝나 Claude Code 가 나눠서 이어 쓴다. 스트리밍 12,500 은 상류 실측(Opus 턴 1.2초 + 토큰당 13.77ms · 197건 · 2026-10-06)으로 셈하면 약 173초라 180초 벽 바로 앞이다. ⚠ 코드의 잰 최악값(토큰당 15.0ms)으로는 약 189초 · 우리 아뜰리에의 8월 실측(초당 34~58토큰)으로는 216~368초라 벽을 넘을 수 있다 — `/health` 의 `execution_cuts` · `max_tokens_hits` 로 가린다. ⚠ 12,500 토큰이 넘는 도구 호출 하나(큰 `Write`)는 못 끝난다 — 상한이 없어도 약 12,900 에서 벽이다. 그렇게 잘린 턴은 `cache_usage_report.py` 의 `도구끊김` · `인자오류` 가 세고, 돌아온 오류에는 아래 「잘린 호출 알림」 칸이 상한의 사실을 붙인다 |
| **압축만 비스트리밍**(v25 · `PGPT_PROXY_COMPACT_UNSTREAM` · 기본 켬) — Claude Code 의 압축 요청을 알아보면(v26: 마지막 user 글이 `CRITICAL: Respond with TEXT ONLY` 로 시작하고 앞 4,000자 안에 요약 과제 문장) 상류엔 `"stream": false` 로 보내고 답을 다 받아 SSE 로 지어 낸다. 압축 안의 「Output token limit hit」 이어 쓰기도 같은 길(`kind=compact_continue`) | **쓴다 · 회사 실측 아직**(결정 0082 → 0163) — 비스트리밍 경로에는 180초 상한이 없다(앞단 300초까지 산다 · 0051 실측). 압축은 도구를 안 부르니 그 경로의 도구 인자 유실과 무관하고, 압축 답에 도구 호출이 섞여 오면 내보내지 않고 오류로 돌린다. ⚠ **응답 머리가 올 때까지(최대 300초) 클라이언트로 바이트가 안 간다** — Claude Code 의 바이트 유휴 워치독이 그보다 길어야 하고, 자리 파일이 10분으로 심는다(0044 에서 사는 것) |
| 진단(v19 · v21 · v23 · v24 · v29) — 시한 근방의 절단을 `execution_cuts`(스트림 180초) · `execution_cuts_300`(비스트리밍 300초) 으로 · 오류 이벤트·잘린 스트림을 `stream_errors` · `stream_incomplete` 로 센다. 생성 요청마다 `request …`(모델 · effort · thinking · `max_tokens`) · `stream …`(첫 이벤트 · 첫 글자 시각 · 출력 토큰 · 종료 사유 · 사용량 — Codex 의 Responses 스트림은 `response.output_text.delta` 의 첫 조각과 `response.completed` 의 출력 토큰을 집는다 · #226 ⑤d) · `complete …`(머리 · 상류 · 전체 초) 줄과 게이트웨이 요청 번호(`gw=`)를 `proxy.log` 에 남긴다. **(우리 것)** 사용량은 Claude 응답의 `in=`(입력) · `cache_read=` · `cache_write=` 세 칸이다 — 스트림은 `stream …` 줄에, 그대로 중계한 비스트리밍(자동 모드 분류기 등)과 압축은 `complete …` 줄에 실린다. **(상류 v44 에서 빌림)** 요청 하나가 30초 넘게 걸리면 `slow …` 줄을 남기고 `/health` 의 `slow_requests` 로 센다 — 보통 턴이 몇 초라(상류 연결 칸의 평균 6.9초) 그보다 낮은 기준은 거의 모든 턴에 붙는다(상류 실측 — 5초 기준에서 완료 1,167건 중 926건). **(우리 것 · ⑻)** 상류가 4xx · 5xx 로 답하면 `complete …` 줄이 `result=http_error` 이고(본문을 끝까지 옮긴 것은 모델이 답한 것이 아니다 — `complete` 는 2xx 에만 선다), 오류 본문에서 뽑은 `error_code=` · `error_type=` · `error_message=` · `error_detail=`(JSON 봉투) 또는 태그를 걷은 `error_body=`(앞단의 HTML) 와 `error_content_type=` 을 싣는다. 생성 요청이 같은 모델에서 잇달아 지면(5xx · 408 · 429 · 머리 한도 절단 · 못 닿음 · 스트림 오류 · 잘림) 그 줄에 `failures_in_row=N` 이 붙고, 그 모델의 다음 성공에 `recovered … after N failed request(s) since HH:MM:SS (Ts) first_gw=… last_gw=…` 한 줄이 선다 — 이 줄이 없으면 그 판은 아직 안 섰다. 그 밖의 4xx(요청 탓) · 사람이 끊은 판은 그 셈을 안 건드린다 | **쓴다** — 위 상한과 압축 길이 맞나를 회사에서 재는 자다. 사용량 칸은 어느 턴이 캐시를 놓치나(`cache_write` 가 대화 크기만큼 튄다) · 곁 호출(`model=claude-sonnet-5` 등)이 캐시를 타나 · 1시간이 서나를 가리는 자다(결정 0175). 회사 실측(사외 VDI 2026-10-20 · #206) — 분류기 곁 호출은 매번 약 5만을 읽는다(`cache_write` 는 비스트리밍이라 `unknown`). 프롬프트·응답 글자·인증 헤더는 안 남긴다 — 예외 하나, 자동 모드 분류기(판 없는 `claude-sonnet-5`)의 비스트리밍 답은 `classifier answer … severity_tags=N chars=N tail="…"` 줄에 판정 꼴 `<severity>` 의 수 · 답 글 길이와 글의 끝 300자(`CLASSIFIER_TAIL_CHARS` · 글이 없으면 블록 꼴 `[]` · `["thinking"]`)를 싣는다. Claude Code 가 판정 꼴(`<severity>` · `<block>`)을 못 읽으면 「could not evaluate」로 거절하고 그 답 글은 어디에도 안 남겨, 막힌 까닭을 가를 자리가 이 줄뿐이다. 그 글은 명령을 두고 쓴 판정이지만 명령 속 글귀를 따올 수 있어, 밖에 붙일 때는 그 줄을 발췌한다 — 오류 칸은 게이트웨이 · 앞단이 보낸 오류 글을 칸마다 200자까지 싣고, 앞단의 차단 · 오류 HTML 에는 사내 주소가 들 수 있어 밖에 붙일 때는 코드와 `gw=` 만 발췌한다. 요청 번호는 게이트웨이 팀이 제 장부를 찾는 열쇠다(옛 판에서 우리가 얹던 것 · #67) |
| **기록 보존**(v29) — `proxy.log` 가 1 MB 를 넘으면 `proxy.log.1` 로 넘기고, 넘기기가 막히면 2 MB 에서 멈춘다 · 처리기에서 안 잡힌 예외를 `unhandled error …` 한 줄로, 클라이언트 끊김을 짧은 한 줄로 남긴다 · 숫자 아닌 · 음수 `Content-Length` 와 짧은 본문은 넘기지 않고 400 · `Transfer-Encoding` 이 붙은 요청은 본문을 안 읽고 411(`Length Required`)로 돌린다 — 이 문을 지나는 클라이언트 둘은 큰 본문도 `Content-Length` 로 올린다(Codex 64 KB · 회사 실측 2026-10-30 · #226 ⑨ · Claude Code 2.1.314 는 사외 실측) · `/health` 의 `max_request_bytes` | **쓴다** — 요청 바이트는 안 바뀐다. `pythonw` 아래에는 stderr 가 없어 안 잡힌 예외가 어디에도 안 남던 자리다. 180초 절단 줄을 몇 시간 뒤에 읽어도 남는다 |
| 입력 크기로 출력 상한 낮추기(v29 · `PGPT_PROXY_INPUT_READ_SEC_PER_MTOK` · 기본 `0`) | **논다** — 꺼져 있다. 값은 회사 `/health` 가 큰 `max_request_bytes` 곁에 `execution_cuts` 를 보인 뒤에 가른다. ⚠ 본문 바이트에는 base64 그림이 들어 그림 많은 대화를 길게 잰다 |
| 응답 머리를 기다리다 클라이언트가 끊으면 상류 연결도 닫는다(v21) · `/health` 의 `client_cancellations` | **쓴다** — 게이트웨이가 이미 시작한 생성까지 멈춘다는 보장은 없다 |
| **(우리 것)** **머리 기다림 한도** — 상류로 스트림을 보낸 Claude 요청(`/v1/messages` · 상류 몸 `stream: true`)이 `HEAD_WAIT_LIMIT_SEC`(손잡이 `PGPT_PROXY_HEAD_WAIT_LIMIT_SEC` · 기본 120초) 안에 응답 머리를 못 받으면, 상류 연결을 버리고 게이트웨이의 180초 절단과 같은 꼴(`500` · `api_error`)로 답한다 · 기록 `result=head_cut` · `/health` 의 `head_cuts` 로 센다(게이트웨이 절단 셈 `execution_cuts` 와 따로). 압축의 비스트리밍 길 · 비스트리밍 요청 · 웹서치 메움은 한도 없이 기다린다 · 그 손잡이나 시한을 0 으로 끄면 이 한도도 꺼진다(결정 0220 · 0297 · #237) | **쓴다** — 게이트웨이가 제 시한에 안 끊고 머리 없이 235 · 271초 섰던 판이 있다(회사 VDI 2026-11-05 · 그 판 내내 5xx 0). 클라이언트(Claude Code 의 유휴 워치독 10분)는 그동안 안 끊는다. 500 이면 Claude Code 가 스스로 다시 보낸다 — 프록시는 다시 보내지 않는다(결정 0202) |
| **(우리 것)** **머리 없이 선 판의 알림** — 위 한도로 끊었거나 머리 전에 클라이언트가 끊은 Claude 요청이 `STALL_NOTE_MIN_SEC`(30초 · `PGPT_PROXY_STALL_NOTE_MIN_SEC`) 넘게 섰으면, 요청 몸 `metadata.user_id` 의 세션 번호로 `notes/<세션>.txt` 에 사실 한 줄을 잇는다. 훅 `.claude/hooks/stall-note.sh` 가 그 세션의 다음 프롬프트에 그 줄을 모델 곁에 싣고 지운다 · 쓰다 지면 기록만 남긴다 | **쓴다** — 첫 바이트를 못 받은 판은 모델 쪽에서 한 글자도 안 쓴 판이라, 그 멈춤을 아는 것은 프록시뿐이다(#237 ②). ⚠ 폴더 자리(프록시 곁 `notes`)는 그 훅이 읽는 자리와 짝이다 |
| `/v1beta` 그대로 넘기기 — 이 문으로 온 Gemini 요청은 경로 · 머리 · 본문을 안 고치고, 스트림은 바이트 그대로 옮긴다(keepalive 주석 · 끝 이벤트 확인 · chunked 로 다시 싸기를 안 한다). 모델 이름 · `-customtools` 접미사 · 쪼개진 SSE · 인증 머리를 고치는 칸은 없다 | **논다 · 걷을 것이 없다** — 경로를 가리지 않고 넘기는 문이라 따로 지닌 코드가 스트림 가르기 한 줄뿐이다. 우리 클라이언트 가운데 이 길을 타는 것이 없다 — 안티그래비티(`agy`)는 게이트웨이에 바로 붙는다(결정 0203). 주소를 아직 이 문에 둔 agy 도 본 턴은 선다 — 게이트웨이가 `x-goog-api-key` 를 받고(`../Gemini-Posco.setting.md` 인증 절), Gemini 스트림을 `data:` 줄 여럿으로 쪼개지 않는다(생각 서명 thoughtSignature 가 든 13,124 바이트 JSON 까지 한 줄로 · 회사 실측 2026-10-30 · #226 ⑱). 제목 짓기 곁 호출의 400 은 직결과 같다 |
| `x-api-key` 만 온 Anthropic 호환 요청에 같은 키를 `Authorization: Bearer` 로 덧붙이기 | **논다** — Claude Code 는 Bearer 로 보낸다 |
| 개인 `x-api-key` 헤더 누출 방지 — `Authorization` 이 이미 있으면 `x-api-key` 제거 (v16) | **쓴다** (Claude Code) — 사용자 환경에 개인 `ANTHROPIC_API_KEY` 가 있어도 평문 HTTP 로 사내 게이트웨이에 새지 않는다 |
| 짝 없는 surrogate(`\ud83d` 등) JSON 인코딩 보호 | **쓴다** — 이모지 반쪽에서 잘린 문자열이 와도 예외로 죽지 않고 `\uXXXX` 로 되돌린다 |
| 경로 순회(`..` 및 `.`) 차단 | **쓴다** — `/gpgpta01-gpt/../other` 처럼 허용 접두어를 빠져나가 게이트웨이의 다른 서비스로 가려는 경로는 403 으로 막고 연결을 닫는다(`Connection: close`) |
| 청크 전송(`Transfer-Encoding: chunked`)의 끝 표시 | **쓴다** — 상류 응답을 끝까지 받았을 때만 끝 표시(`0\r\n\r\n`)를 보낸다. 상류가 도중에 끊기면 끝 표시 없이 닫아서, 클라이언트가 잘린 응답(`IncompleteRead`)으로 알아채게 한다. SSE 는 끝 이벤트까지 와야 「끝까지 받았다」로 친다(위 무결성 칸) |
| 포트 잡기를 15초 동안 다시 시도 | **쓴다** — 재설치·키 교체로 프록시를 다시 띄울 때 옛 프록시의 연결이 아직 닫히는 중이면 포트 바인드가 잠깐 실패한다. 그 자리에서 죽으면 다음 로그인까지 프록시가 없으므로 15초 동안 다시 시도한다 |
| `PGPT_PROXY_PORT` 환경변수 | **쓴다** — 기본은 `18901`. 시험(`Test-ProxyFaults.py` · `pair_check.py`)은 이 값으로 다른 포트에 띄워, 떠 있는 프록시와 부딪히지 않는다 |
| `/health` 에 `pid` 포함 | **쓴다** — 설치기·검사기가 포트를 쥔 프로세스가 방금 제가 띄운 것인지 확인한다(한 PC 를 여럿이 쓰면 남의 프록시가 포트를 쥘 수 있다) |
| **(상류 v47 에서 빌림)** **토큰 세기**(`PGPT_PROXY_COUNT_TOKENS_LOCAL` · 기본 켬) — `POST …/v1/messages/count_tokens` 는 본문을 읽은 뒤 게이트웨이로 넘기지 않고 `404`(`not_found_error`)로 답한다. 기록 줄은 안 남기고 `/health` 의 `count_tokens_answered` 가 센다 · `0` 이면 그대로 넘긴다 | **쓴다** — 게이트웨이에 그 길이 없어 늘 404(`E006`)다(`../ENV-posco.md` · 옛 판 실측 775회). Claude Code 는 이 호출이 지면 제 어림셈으로 넘어가(「count unavailable, estimating locally」) 누가 404 를 내든 같다 — 본문을 싣고 게이트웨이까지 다녀오는 왕복만 없앤다. 상류는 호출마다 기록 줄을 남기지만 우리는 안 남긴다 — 턴마다 오는 호출이라 1 MB 에서 넘어가는 기록을 그만큼 빨리 넘긴다. ⚠ 게이트웨이가 그 길을 열어도 이 문 너머로는 안 보인다 — 손잡이를 끄거나 직결로 잰다 |
| **(상류 v62 에서 빌림)** **월 비용 한도 429 는 다시 보내지 않게** — 상류가 429 로 답하고 본문 길이가 `ERROR_BODY_LOG_BYTES`(8 KB) 안이면 본문을 미리 읽어, `error.message` 에 `SPEND_LIMIT_MARKERS`(「비용 한도」 · `spend limit`)가 서면 상류의 `x-should-retry` 를 떼고 `x-should-retry: false` 하나를 붙여 본문 그대로 넘긴다 · 기록 줄에 `spend_limit` · `/health` 의 `spend_limit_hits`. 다른 429(분당 한도 따위)와 길이를 모르는 본문은 손대지 않는다 · 본문을 못 읽으면 502 | **쓴다** — Claude Code 의 SDK 는 429 를 늘 다시 보내고 `x-should-retry: false` 일 때만 멈춘다. 그 한도는 그 달 안에 안 풀려, 다시 보내는 몇 분 동안 사람과 레인이 같은 오류를 기다리기만 한다(상류 실측 — 한 세션이 9분 동안 20번 · 상류 PR 726). 프롬프트가 아니라 게이트웨이의 오류 글만 읽는다 |
| **(상류 v61 에서 빌림 · 좁은 판)** **짝 없는 `tool_result` 를 글로** — 맨 앞 assistant 턴을 뗀 뒤 첫 user 턴의 `tool_result` 를 `[earlier tool result <id>]` 머리 뒤에 안의 글을 이은 글 블록으로 바꾸고, 안의 그림 따위는 그 뒤에 그대로 둔다 · `tool_result` 의 `cache_control` 은 그 글 블록으로 옮긴다 · 그림 옮기기 앞에서, 그 손잡이와 상관없이 돈다 · `/health` 의 `orphan_tool_results` | **쓴다** — 첫 user 턴 앞에는 assistant 턴이 없어 거기 남은 결과는 다 짝이 없고, Bedrock 은 그것을 400(`Expected toolResult blocks at messages.0.content`)으로 거절해 그 대화가 같은 오류만 되풀이한다(상류 실측 · 상류 PR 725). 짝이 맞는 요청은 첫 user 턴에 결과가 없어 바이트째 그대로다 |
| 응답 | **거의 그대로 중계한다** — 스트리밍 포함, 생각 낱말도 안 건드린다. 손대는 것은 위 칸들뿐이다: 침묵 동안 끼우는 keepalive 주석 · 비스트리밍 갈래의 SSE 짓기 · 웹서치 하위 요청과 Codex 검색의 답 짓기(위 웹서치 칸 둘) · 응답 `model` 칸 되돌리기 · Claude 사용량의 캐시 수명 묶음 채우기. 180초 벽을 중계로는 못 넘는다(`../ENV-posco.md`) — 넘는 길은 비스트리밍 갈래뿐이고(압축은 기본으로 그 길이다), 그 길의 `/v1/messages` 응답은 중계가 아니라 프록시가 지은 것이다 |

## 실행 규약

- 듣는 자리 `127.0.0.1:18901` (환경변수 `PGPT_PROXY_PORT` 로 바꿀 수 있다 · 포트를 받는 명령 인자는 없다) · 받는 경로는 `/gpgpta01-gpt/` 아래뿐
- 상류는 `PGPT_PROXY_UPSTREAM` (기본 `http://aigpt.posco.net`) — 사내 `HTTP_PROXY` 를 **안 탄다**(직결). 게이트웨이 말고는
  어디로도 나가지 않는다.
  ⚠ 상류를 바꾸면 이 프록시를 타는 세션이 끊긴다 — 되돌리기를 같은 명령에 묶을 수 없으면 바꾸지 않는다.
- `proxy.log` · `proxy.log.1` 과 `opus5_proxy.pid` 를 **제 파일 곁에** 쓴다 — 그래서 설치기는 이 파일을 실행 폴더로 복사해 띄운다.
  저장소·홈 사본에서 바로 띄우면 그 곁에 남고, 저장소는 `.gitignore` 가 받는다
- `GET /health` — `status` · `service` · `version` · `pid` · 계수(`trimmed_prefills` · `hoisted_tool_images` · `documents_noted` · `hoist_cache_marks` · `hoist_cache_marks_skipped` · `web_search_filled` · `web_search_failed` ·
  `web_search_empty` · `model_substitutions` · `execution_cuts` · `execution_cuts_300` · `head_cuts` · `spend_limit_hits` · `orphan_tool_results` · `max_tokens_hits` · `cache_warm_sent` · `cache_warm_failed` · `cache_warm_alive_until` · `slow_requests` · `count_tokens_answered` · `truncation_notes` 등) · 모델 목록(`model_list_size` ·
  `model_list_fetches` · `model_list_failures`)과 지금 걸린 손잡이(`compact_unstream` · `stream_max_tokens` · `hoist_tool_images` · `document_note` · `web_search` ·
  `cache_warm_cycles` · `count_tokens_local` · `truncation_note` · `model_list` 등)
- `--self-test` — 보정 함수를 스스로 검사하고 끝난다(프록시는 안 뜬다)

## 재는 법

```bash
python -X utf8 posco/pgpt-proxy/opus5_proxy.py --self-test     # 보정 함수 — 어디서나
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

# 그림이 정말 보이나 — **회사** · 별 포트에 이 판을 띄워 두고 잰다 (#76 · 새 판을 들일 때의 회사 실측은 #193)
PGPT_PROXY_PORT=18907 python -X utf8 posco/pgpt-proxy/opus5_proxy.py &
python -X utf8 posco/pgpt-proxy/hoist_live_check.py 18907      # 보정 없는 판은 못 보고 이 판은 맞히나
python -X utf8 posco/pgpt-proxy/image_lane_probe.py claude-opus-5 gpt-5.2   # 어느 자리의 그림을 보나
python -X utf8 posco/pgpt-proxy/image_tail_probe.py claude-opus-5           # tool_result 가 마지막일 때
python -X utf8 posco/pgpt-proxy/cache_ttl_probe.py                         # 캐시 1시간이 서나 — 8분 남짓 걸린다 (결정 0174)
python -X utf8 posco/pgpt-proxy/cache_usage_report.py                      # 오늘 세션이 캐시를 읽었나 · 어디서 다시 썼나 (결정 0174 · 0175)

```

⚠ **눈가림 셋(`hoist_live_check.py` · `image_lane_probe.py` · `image_tail_probe.py`)은 정답을 화면에 안 찍는다** —
곁 파일에만 적는다(`%TEMP%\*-answer.txt`). 재는 사람도 정답을 먼저 보지 않는 것이 요점이다: 아는 값을
맞히는 것은 재는 것이 아니다. `hoist_live_check.py` 는 정답과의 대조까지 스스로 하고 판정 한 줄을 낸다.

⚠ **출력 상한과 압축 길은 회사에서만 갈린다** — 집에서 초록인 것은 중계 코드까지다. 회사에서는 이 판으로 긴 턴과
압축을 돈 뒤 `/health` 를 본다: `execution_cuts`(180초 근방 절단)가 늘면 스트리밍 상한이 벽 밖이다 ·
`max_tokens_hits` 가 늘었으면 그 세션이 이어 쓰기로 넘어갔나 본다 · `compact_unstream: true`.
`proxy.log` 의 `kind=compact … transport=unstream` 줄과 그 `complete …` 의 `upstream=` 초가 압축 한 번의 길이다.

전수 스모크는 키를 `PGPT_API_KEY` 나 홈 `.claude/settings.json` 의 `ANTHROPIC_AUTH_TOKEN` 에서 읽는다.

## 상류를 볼 때

상류는 **따라가지 않는다**(결정 0163) — 새 판을 통째로 받아 우리 덩어리를 다시 얹는 일은 이제 없다. 같은
게이트웨이를 쓰는 이웃이라, 상류 저장소의 변경 이력(docs 폴더의 CHANGELOG)에서 프록시 줄을 가끔 읽고 우리에게 없는 고침이 보이면
그 고침만 빌려 온다(스킬 `borrow-spec-as-pair`). 빌린 것은 우리 판의 뒤 칸을 올리고 위 쓰임 표에 「(상류 vNN 에서
빌림)」으로 적는다. ⚠ 빌릴 때 같은 이름의 함수 · 상수가 이미 있나 먼저 본다 — 파이썬은 뒤에 정의한 것이 조용히
이긴다. 커밋 게이트의 ruff(F811)가 그 덮어쓰기를 잡는다

**v35(`5da3136`)에서 빌린 것은 없다** — 안 빌린 것과 그 까닭:

- 재시도 고침 둘(쉬는 사이 닫힌 연결 버리기 · 재시도를 시간으로 가르기) — 우리 판은 연결을 다시 쓰지 않고 다시 보내지도 않는다(위 쓰임 표의
  상류 연결 칸 · 결정 0202)
- 깨진 chunked 본문 400 — 우리 클라이언트 셋이 chunked 로 안 올려(회사 실측 #226 ⑨) chunked 를 읽지 않는다. `Transfer-Encoding` 이 오면
  411 로 돌린다(기록 보존 칸)
- Gemini SSE 조각 잇기 — 게이트웨이가 지금 Gemini 스트림의 JSON 을 안 쪼개고(회사 실측 #226 ⑱), agy 는 이 문을 안 지나
  게이트웨이에 바로 붙는다(결정 0203). 다시 쪼개는 것이 보이면 결정 0203 의 커밋이 되살릴 원본이다
- Responses 가 출력 상한으로 끝난 `response.incomplete` 를 오류가 아니라 `max_tokens_hits` 로 세기 — Codex 는 그 상한 칸을 안 보내
  걸릴 길이 거의 없고, 클라이언트가 받는 바이트는 어느 쪽이든 같다. 우리 판에서는 `stream_errors` 로 센다(결정 0201)

- 날짜 붙은 Claude 이름(`claude-sonnet-4-5-20250929` → `claude-sonnet-4.5`) — 사용자가 고르지 않았다. 우리 클라이언트가 보내는 하이쿠 날짜 이름은 목록 길로 이미 맞게 간다(대조 2026-10-30). 사람이 날짜 붙은 판을 직접 칠 때만 걸린다
- Gemini 차단 · SAFETY 계열을 OpenAI 끝 사유 content_filter 로 — Gemini → OpenAI chat 다리에서만 걸리고, 우리 판에는 그 다리가 없다(아래 「안 담은 것」)
- `codex-auto-review` 를 GPT 기본 모델로 바꿔 보내기 — Paseo 전용이고 우리는 Paseo 를 안 쓴다. 사람이 안 고른 이름을 조용히 구해 주는 꼴이기도 하다(결정 0164)
- Claude Fast(`speed` · `fast-mode-*` 표식) · Codex Speed(`service_tier: "priority"`) 걷어 내기 — 사람이 누른 선택을 조용히 지우면 보이는 실패가 가짜 성공이 된다(결정 0164 의 생각). 회사에서 그 선택이 실제로 지는 것을 보면 그때 가른다

**v36 ~ v43(`712ae7f7`)에서 빌린 것은 하나다** — 쉬는 동안 캐시 데우기(v42 · v43 · 위 쓰임 표의 캐시 데우기 칸 · 우리 것 ⑺).
안 빌린 것과 그 까닭:

- 생각만 하다 상한에 끊긴 턴 뒤의 이어 쓰기에 상한 넓히기(v39) — 회사 대화 기록 9일치(2026-11-02 ~ 11-16 · 58 세션 · #258)에 그런 턴이
  0건이다(`cache_usage_report.py` 의 `생각만끊김`). 한 번이라도 보이면 세션 속도를 기억하지 않는 축소판으로 들인다
- 데우기를 60분 동안 잇기 · 진 데우기를 20초 뒤 한 번 더 보내기(v42 · v43) — 안 돌아온 대화에 버리는 값을 줄이려고 세 번에서 멈추고,
  진 요청은 다시 보내지 않는다(위 쓰임 표의 상류 연결 칸)
- 머리 뒤 침묵 끊기(v43 — 머리가 온 뒤 상류가 말이 없으면 스트림 205초 · 비스트리밍 320초에 끊는다) — 우리 판도 머리 뒤 읽기 시한은
  `UPSTREAM_TIMEOUT`(600초)이고 keepalive 주석이 그 침묵을 클라이언트에게서 가린다. 회사에서 잰 멈춤은 머리 없이 선 판뿐이고(#237)
  상류도 실측 없이 넣었다. `proxy.log` 에 머리 뒤 200초 넘게 서다 끊긴 스트림이 보이면 머리 기다림 한도와 같은 꼴로 들인다
- 비스트리밍 답의 빈 도구 인자를 529 로 돌려 다시 보내게 하기(v43) — 그 유실은 우리 실측이지만(`../ENV-posco.md`) Claude Code 가
  비스트리밍으로 물러선 판이 모아 둔 회사 CLI 기록(`../../cli-log/`)에 두 번(2026-09)뿐이고, 같은 요청이 같은 빈 답을 내는 결함이라
  다시 보내게 해도 되풀이된다
- 캐시 접두사 진단(v43 — 앞 요청과 상류 몸의 지문을 견주어 `prefix=same·changed` 를 기록 줄에 붙인다) — 5분 안에 대화를 다시 쓴
  요청(같은 9일에 10건)의 까닭은 이 기록이라야 갈리는데, 그 몫이 작아 장치를 새로 지을 값이 안 된다
- 접속 시한 5초 · 다 지면 0.3초 뒤 한 번 더 열기(v43) — 접속이 진 기록이 없다(위 쓰임 표의 상류 연결 칸)
- 진단 모드(v43 · 기본 꺼짐) — 사용량 칸은 이미 기록 줄에 든다(위 쓰임 표의 진단 칸)
- 목록을 못 읽었을 때의 실측 모델 표(v36) — 그 표가 고친 페이블 철자는 목록을 읽는 길이 이미 맞게 보낸다. 목록만 못 읽는 판은
  게이트웨이에 못 닿거나 키가 없어 본 요청도 함께 지는 판이고, 한 번 읽은 목록은 조회가 실패해도 계속 쓴다
- 분류기 모델 대체(v37) · 응답 머리 기다림 한도(v38) — 상류가 우리 33.17 · 33.19 를 가져간 판이다
- Gemini → OpenAI 변환 고침 · Codex 검색 모델 별칭(v40) — 우리 판에는 그 다리도 별칭 체계도 없다. 같은 판의 환경 변수 읽기
  다듬기는 이상한 값을 넣는 사람이 없어 걸릴 일이 없다
- Rust 실행 파일(v41) — 우리 덩어리와 덜어낸 판을 다 다시 지어야 하고, 상류의 대조 시험은 상류 파이썬 판을 기준으로 잰다

**v44 ~ v48(`83f890b8`)에서 빌린 것은 둘이다** — 토큰 세기를 여기서 404 로 답하기(v47 · v48 · 위 쓰임 표의 토큰 세기 칸) ·
`slow` 기준 30초(v44 · 진단 칸). 읽은 범위는 상류 파이썬 판의 v43 → v48 차이 전부 · 프록시 커밋의 메시지 · Rust 설명서의 고침 표다 —
Rust 소스 본문은 안 읽었다. 안 빌린 것과 그 까닭:

- 출력 상한에 잘린 도구 호출을 다시 쓸 때 상한 넓히기(v46) — 회사 하루(2026-11-18 · #294)에 그런 턴이 둘 났다(`cache_usage_report.py` 의
  `도구끊김`). 그 두 턴은 12,500 토큰에 약 110 ~ 120초가 걸렸고(#294 코멘트의 시각으로 어림), 그 속도로 상류의 셈을 돌리면 넓힌 상한이
  약 14,500 ~ 15,400 이라 2,000 ~ 3,000 토큰만 는다 — 그보다 큰 호출은 넓혀도 잘린다. 큰 고침을 나눠 짓게 하는 쪽(#294 ② 가)이 먼저고,
  그 뒤에도 같은 세션에 `도구끊김` 이 잇달아 서면 들인다
- 하루 집계(v45 — 날짜 · 모델마다 건수 · 오류 · 첫 응답과 전체 지연의 눈금 · 토큰을 프록시 곁 파일 한 줄로 이어 쓴다) · 기록 보고
  도구(v47 — 첫 응답이 느린 요청을 `gw=` 와 함께 뽑기 · 출력 토큰당 걸린 시간의 분포) — 아직 안 들였다. 부르는 물음은 #294 에 있다(머리 없는 판의 요청 번호를 게이트웨이 팀에 넘기기 · 날마다 그만큼인가 ·
  머리 시각의 분포) — 그 갈래를 열 때 들인다
- 머리 없이 끊은 500 에 `x-should-retry` 머리(v45) — 500 은 Claude Code 가 스스로 다시 보낸다(위 쓰임 표의 머리 기다림 한도 칸)
- Responses · Chat 스트림의 사용량 칸 · 취소 줄의 보낸 바이트 · 시작 줄의 앞 프로세스 번호(v44 · v47) — Codex 쪽 캐시와 프록시가 거듭 뜨는
  까닭을 묻는 일이 없다. 사용량 칸의 이름 기록(v47)은 안 들인 진단 모드의 것이다
- v47 의 검토 고침 — 본문 딸린 `/health` 에 연결 닫기는 그렇게 부르는 클라이언트가 없고, 세션 속도 표 · SSE 가 아닌 Gemini 스트림의 빈 답 ·
  하루 집계의 토큰 누락은 우리 판에 그 코드가 없으며, surrogate 조각 경계 · nan/inf 손잡이는 Rust 판의 것이다

**v49 ~ v63(`529070a7`)에서 빌린 것은 둘이다** — 월 비용 한도 429 를 다시 보내지 않게(v62 · `ffa954c1`) · 짝 없는 `tool_result`
를 글로 바꾸기의 좁은 판(v61 · `00ac5cd3` · 둘 다 위 쓰임 표의 그 칸).
읽은 범위는 프록시 커밋의 메시지 · 상류 PR 725 · 726 의 본문 · v60 ~ v62 의 Rust 설명서와 claude.rs · server.rs 의 그 고침 차이다.
v49 ~ v53 · v56 · v58 · v59 · v63 의 본체는 상류가 우리 33.20 ~ 33.41 을 가져간 판이고, v55 는 파이썬 판을 걷은 판이다. 안 빌린 것과 그 까닭:

- v61 의 넓은 판(모든 user 턴에서 빠진 결과를 `is_error` 로 채우고 앞 턴에 없는 id 의 결과를 글로) — 그 길(압축 · 기록 잘림이
  짝을 깨는 요청)은 상류에도 실제로 난 사례가 없고, 회사 기록 이틀에 `Expected toolResult` 가 0 건이다(#355 코멘트). messages.0
  이 아닌 자리에 그 오류가 보이면 들인다
- 스트림 머리 한도 135초(v62 앞 절반) — 우리 한도는 이미 120초다. 상류 실측의 최대 머리(112초)가 그 안에 선다
- 분류기 답 글자를 기록에서 빼고 classifier-miss 폴더를 기본으로 끄기(v60) — 개인정보만을 위한 고침이다. 그 글은 분류기가 막힌
  까닭을 가를 자리라 일부러 남기고(위 진단 칸), 기록은 이 PC 밖으로 안 나간다
- 다시 보낸 분류기 요청이 지면 첫 판의 200 답을 돌려주기(v60) — 어느 답을 돌려주든 그 판정은 안 서 얻는 것이 적다
- 몰아 보낸 스트림 세기(v54) · 기록 회전과 하루 집계 다듬기(v57) · 독립 검토 고침(panic 문구 · accept 반복 · 청크 파서) — 앞의 것은
  동작을 안 바꾸는 진단이고, 나머지는 우리 판에 그 코드가 없거나 Rust 판의 것이다. 요청의 chunked · Content-Length 겹침은 우리가
  `Transfer-Encoding` 이 오면 411 로 돌려 이미 막혀 있다(위 기록 보존 칸)
- 미뤄진 프록시 교체를 업데이트 감시자가 다시 시도하기(설치기 v2.3.13) — 우리 설치에는 그 감시자가 없고 프록시는 설치를 돌릴 때 갈린다

## 안 담은 것

상류의 설치기(`Install-*.ps1` · `START-*.bat` · `PGPT.*.ps1` · `Update-Proxy.ps1` · `Reset-ClaudeCompaction.ps1`)와
Hermes·Paseo·Grok 갈래, 문서. 우리 설치는 PAISetup `install.ps1` 이 들고, 이 폴더는 그 설치가 복사해 가는 **재료**다.
프록시 코드에도 우리 클라이언트(Claude Code · Codex)가 안 타는 상류 v33 의 갈래는 없다 — chat 문(`/v1/chat/completions`)의
`gemini-*` 요청을 Gemini 네이티브로 옮기는 다리 · Grok 4 가 거부하는 필드 떼기 · GPT-5 · o 계열의 `max_tokens` 이름 바꾸기 ·
큰 요청 줄 세우기 · 압축 지시 끝의 간결 지시 · 압축이 아닌 턴까지 비스트리밍으로 보내는 스위치 · 웹서치 출처 주소 풀기.
⚠ **상류 설치기의 압축 설정은 안 받는다** — 1M 문맥 끄기(`CLAUDE_CODE_DISABLE_1M_CONTEXT`) · 창 200K
(`CLAUDE_CODE_AUTO_COMPACT_WINDOW`) · 압축 비율(`CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 45·60). 창을 200K 로 묶고 압축을
당겨 압축이 되풀이되던 것을 상류가 그 판들에서 수습했는데, 우리는 창을 1M 으로 열어(결정 0049 → 0207) 그 원인이 없다(결정 0082 → 0163)
