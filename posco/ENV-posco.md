# 사내 환경 (POSCO) — 기록·관리용

> 전역 규범은 `.claude/CLAUDE.global.md` 가 든다. 이 문서는 세션마다 읽히는 규범이 아니라, 사내 환경 정보가 필요할 때
> 열어 보는 기록이다. 파일은 `posco/` 폴더째 홈(`~/.claude/posco/`)과 설치본(PAISetup)에 함께 깔린다.

**사용자**: 초심자. 한 번에 한 명령씩, 성공 확인 후 다음 단계. 한국어로 설명.

**LLM API**: Anthropic API 직접 호출 불가 → 사내 게이트웨이 P-GPT 사용

> **명세는 여기 안 적는다** — 사내 문서를 그대로 옮겨 둔 이 폴더의 `*.setting.md` 가 원본이다:
> [`Claude-Posco.setting.md`](Claude-Posco.setting.md) (Messages API · Claude Code 연동) ·
> [`OpenAI.-Posco.Setting.md`](OpenAI.-Posco.Setting.md) (chat/completions · responses · Codex CLI 연동) ·
> [`Gemini-Posco.setting.md`](Gemini-Posco.setting.md) (Gemini 네이티브 API · Gemini CLI 연동) ·
> [`errors-Posco.setting.md`](errors-Posco.setting.md) (오류 코드 카탈로그) ·
> [`LangGraph-Posco.setting.md`](LangGraph-Posco.setting.md) (LangGraph 연결 가이드).
> 주소·헤더·파라미터·오류 코드·모델 목록은 전부 그쪽이 든다. **베껴 적으면 어긋난다.**
>
> ⚠ **다만 그 문서가 곧 사실은 아니다.** 아래 절이 그 차이를 든다.
>
> ⚠ **게이트웨이 앞에 한 겹이 더 있다.** 우리가 받는 504 중에는 P-GPT 가 낸 것이 아닌
> 것이 있다 — [`gateway-front-haproxy.md`](gateway-front-haproxy.md) 가 그 층을 든다.
> **사내 문서 어느 장도 그 층은 안 든다.**

- 백엔드는 **AWS Bedrock**이다 (문서가 밝힌다) — Anthropic 고유 기능 중 Bedrock 이 가진
  것만 건너간다고 보면 관측이 대체로 맞아떨어진다
- 우리가 쓰는 인증 — 사내 PC 에서 Claude Code CLI 와 Anthropic SDK 앱은 `ANTHROPIC_AUTH_TOKEN` 을 읽어
  `Authorization: Bearer` 로 보내고(자리 파일 `secrets.d/posco.env`), atelier 는 제 배관이 `x-api-key` 로 보낸다. 회사 문서는 `ANTHROPIC_API_KEY` →
  `x-api-key` 길도 적는다(`Claude-Posco.setting.md` 헤더 표). **게이트웨이는 둘 다 받는다** — 클라이언트마다
  읽는 이름이 다를 뿐이라, 하나를 「이게 아니다」로 못 박으면 다른 클라이언트를 못 붙인다.
  ⚠ 둘이 함께 실리면 프록시가 `x-api-key` 를 뗀다 — 개인 키가 평문 HTTP 로 사내에 새지 않게(`pgpt-proxy/README.md`)
- 우리가 쓰는 모델 — **Opus 5.5 가 기본이고 `opus` 별칭도 그것이다**(Claude Code · 결정 0206).
  Claude Code 에는 `claude-opus-5-5` 로 심는다(`ANTHROPIC_MODEL` ·
  `ANTHROPIC_DEFAULT_OPUS_MODEL`) — 접미사 `[1m]` 없이도 1M 창으로 열린다(결정 0207). `/model` 에서 고를 목록(Sonnet 5.5 · Haiku 5.5 · Fable 5.1 · Opus 5 포함)은 설치기가
  사내에서만 홈 설정의 `modelPicker` 로 쓴다(결정 0048) — 옛 Custom 칸(`ANTHROPIC_CUSTOM_MODEL_OPTION`)은 걷었다.
  ⚠ **게이트웨이의 철자는 모델마다 다르다** — `claude-opus-5.5` · `claude-haiku-5.5` 는 점, `claude-fable-5-1` 은 하이픈이고,
  다른 철자는 직결로 `400` 이다(실측 2026-11-02 · #228). 우리는 하이픈으로 심고 프록시가 목록에 선 철자로 고쳐 보낸다.
  새 판 다섯(Haiku · Sonnet · Opus 5.5 · Fable 5.1 · Opus 4.8)은 20만 토큰을 넘는 입력을 다 받았다(같은 날)
  ⚠ **`claude-opus-5` 는 사내 문서 「지원 모델」 표에 없지만 실제로 돈다**
  (사용자 확인 2026-08-20) — **문서가 뒤처진 것이다.** 목록을 의심할 일이 있으면
  문서가 아니라 `GET /v1/models` 에 묻는다 — 묻는 자는 설정 저장소의
  `sh scripts/probe-gateway-models.sh` 다
  ⚠ **Claude Code 가 곁 호출에 제 손으로 박는 이름은 게이트웨이 목록과 어긋날 수 있다** — `GET /v1/models` 실측 2026-11-02:
  Claude 는 `opus-4.5`·`4.6`·`4.7`·`4.8`·`5`·`5.5` · `sonnet-4.5`·`4.6`·`5.5` · `haiku-5.5` · `fable-5-1` 열하나이고
  `claude-sonnet-5` 는 여전히 없다(`400`). 곁 호출(분류기 · 요약)이 그런 이름을 보내면 **프록시가 목록에서 같은 계열의
  가장 높은 판으로 갈아 보낸다**(`pgpt-proxy/README.md` 의 모델 대체 칸) — 하이쿠 옛 판은 Haiku 5.5 로 간다. 판 없는 `claude-sonnet-5`(분류기)는 Sonnet 5.5 로 가고 1단계 답 상한을 1024 로 올린다 — 4.6 은 긴 판정 답의 꼴을 깨고, 5.5 는 작은 상한에서 글 없이 잘린다(결정 0290)
  ⚠ **목록은 늘기만 하지 않는다** — 실측 2026-10-06 에 `gpt-6-astra`(azure)가 새로 섰고(도는 것까지
  사용자 확인), 전체 수는 **9-17 의 37 에서 32 로 줄었다.** 빠진 이름이 무엇인지는 못 짚었다 — 그때
  목록을 안 남겨 뺄셈할 상대가 없었다. **그래서 여기에 전체 목록을 적지 않는다**(머리글의 규율):
  박아 두면 낡고, 낡은 사본은 「빠진 것」을 가려 준다. 쓰는 이름을 **고르는** 자리는 자리 파일
  (`secrets.d/posco.env`)과 `modelPicker` 다.
  **지금 목록은 탐침이 묻는다 — 설정 저장소에서 `sh scripts/probe-gateway-models.sh`**(주소·키·프록시
  비낌을 제 손으로 챙긴다 · `--raw` 는 이름만 내 두 번 찍어 뺄셈하는 자리다). ⚠ 홈 사본에는 그 탐침이
  **없다** — 배포가 이 폴더만 민다. 홈에서 이 줄을 읽었으면 설정 저장소로 가서 돌린다.

## 우리가 잰 것 — 문서가 안 드는 것

⚠ **이 게이트웨이는 모르는 것을 거절하지 않고 삼킨다.** 400 이 아니라 **200 에 조용히
무시**다. 그래서 *"규격에 있으니 되겠지"* 가 안 통하고, **안 재고 쓰면 안 먹는 줄도
모른다.** 새 계약 낱말·새 블록 종류를 쓰기 전에 프로브로 먼저 잰다.

| 무엇 | 실측 |
|---|---|
| `tools` + `tool_use`→`tool_result` 루프 | 돈다. **실패(`is_error`)를 돌려주면 스스로 고쳐 온다** |
| **`tool_choice: {"type":"none"}`** | **삼킨다** — 200·오류 없이 도구를 그대로 부른다. `system` 유무와 무관 |
| `image` 블록 (user content) | **본다** — 픽셀로 그린 숫자를 읽어 냈다 (찍어서 못 맞히는 값) |
| `image` 를 **`tool_result` 안**에 | **삼킨다** — 받아 놓고 버리고 **색을 지어낸다**(빨강을 「흰색」). ⚠ **여기가 `Read` 가 그림을 싣는 자리다** — 그래서 사내에서 그림을 여는 것이 통째로 눈멀어 있었다. **프록시가 비켜간다**(아래 ⚠) |
| `document` 블록 (PDF·워드·엑셀 원형) | **삼킨다** — 입력 토큰이 첨부 없을 때와 **같다** |
| **오류 코드의 HTTP 상태** | **문서의 매핑을 안 따를 수 있다.** 오류 명세는 `P003`(프로바이더 응답 오류)을 **502** 로 두는데, 실측은 **503** 으로 왔다 — 프로바이더가 낸 상태(구글 `503 UNAVAILABLE` · `Deadline expired before operation could complete.`)를 **그대로 흘린 꼴**이다. **OpenAI 봉투 경로는 코드로 갈라야지 상태로 갈리면 안 된다** — Claude 경로(`/v1/messages`)의 거절 본문에는 코드가 없어 상태와 본문 `error` 의 type 으로 가른다(`errors-Posco.setting.md` 「Messages API 에는 P-GPT 코드」) |
| **스트림 180초 컷** (문서에 없다 · **게이트웨이가 제 입으로 든다**) | 스트림이 열려도 **요청부터 180.1초**에 신호(`stop_reason`) 없이 끊긴다. **생성량과 무관하다** — 초당 51토큰이 쉬지 않고 흐르던 판(9,182토큰)도, **한 토큰도 안 나온 판**도 같은 자리에서 잘렸다. 절단의 마지막 바이트가 사유를 적는다: `{"type":"error","error":{"type":"api_error","message":"내부 서버 오류: HTTP request execution did not complete before the specified timeout configuration: 180000 millis"}}` (회사 PC 실측 2026-09-17 · 직결 `stream:true` · 26,836바이트가 흐르던 중). 아래 ⚠ 절이 「어느 겹인가」를 든다 |
| **`cache_control`** (문서에 없다) | **걸린다.** 프로브 쓰기 8,355 → 재호출 읽기 8,355. 실사용에서도 — 렌더가 계획이 데운 판을 읽었다(`cache_read` 35,857 · `cache_write` 0), 도구 루프 왕복도 읽는다(바퀴1 쓰기 36,190 → 바퀴2 읽기 36,190) · 자동 모드 분류기 곁 호출도 매번 약 5만을 읽는다(사외 VDI 2026-10-20 · 프록시 33.7 로그 · #206) |
| **캐시 1시간** (`ttl: "1h"` · `anthropic-beta: extended-cache-ttl-2025-04-11`) | **안 선다 — 수명은 5분이다.** 1시간 갈래가 8분 뒤 읽기 0 · 쓰기 7,522 로 접두사를 통째로 다시 써, 표식 없는 대조 갈래와 같았다(사외 VDI 2026-10-20 · `claude-opus-5` · `pgpt-proxy/cache_ttl_probe.py` · #206). 회사 PC 에서 `claude-opus-5.5`(다시 쓰기 7,518)와 `claude-sonnet-4.6`(다시 쓰기 4,875)도 같았다(2026-11-16 · 같은 프로브). 설치기는 사내에 1시간을 안 심는다(결정 0174) |
| **캐시 사용량 항** (문서에 없다) | **쓰기 항은 스트리밍의 `message_delta` 에만 싣는다** — 같은 본문을 비스트리밍으로 부르면 `usage` 에 캐시 쓰기 항(`cache_creation_input_tokens`)이 없다. 읽기 항은 비스트리밍에도 실린다(분류기 곁 호출의 `cache_read` 약 5만 · `cache_write` 는 비었다). TTL 별 쓰기 항(`cache_creation`)은 어느 쪽에도 안 싣는다 — 그래서 1시간이 서나는 응답 하나로 못 가리고, 간격을 둔 두 번의 읽기로만 가린다(같은 측정) |
| **비스트리밍의 큰 `tool_use.input`** (문서에 없다) | **삼킨다** — `stream:false` 로 받으면 큰 도구 인자가 `{}` 로 오면서도 `stop_reason` 은 정상 `tool_use` 다. 출력 토큰이 한도에 한참 못 미쳐도(78/64,000) 그렇고, 같은 답의 작은 인자(163B)는 멀쩡하다. 같은 요청을 **스트림**으로 보내면 온전히 온다 — 경로가 갈리는 자리다(실측 2026-09-17 · 재현 3회 · `pgpt-proxy` 결함 추적). ⚠ **오류가 안 나므로 거절하지 않는 클라이언트는 빈 인자로 도구를 실행한다** — 파일을 빈 내용으로 덮을 자리다 |
| **Codex 의 창 크기** (문서에 없다) | **안 두면 작게 잡힌다** — Codex 가 회사 모델의 창을 몰라 258,400 으로 잡는다. `model_context_window = 1000000` 을 두면 828,400 으로 잡히고, 50만 토큰(502,486) 입력에서 앞 · 중간 · 끝에 넣은 표식을 다 돌려줬다(실측 2026-10-19 · Codex CLI 0.163.0 · `gpt-6-astra` · PAISetup #54). 다른 모델 · 자동 압축이 실제로 도는 자리는 안 쟀다. 프롬프트 한 덩이는 1,048,576 자에서 모델 요청 전에 거절된다 — 토큰 한도와 별개다 |

⚠ **그림은 프록시로 비켜 갔다 — 그림을 어디에 두느냐 하나가 갈랐다.** 위 표의 두 줄이 한 사실의 앞뒤다: 게이트웨이는
`tool_result` **안**의 그림만 버리고, **같은 바이트가 그 블록의 형제로 서면 그대로 읽는다.** 그래서
프록시가 `tool_result` 안의 `image` 를 빼서 같은 메시지의 `tool_result` **뒤**로 내놓고 빈 자리에 옮겼다는
표지를 적는다 — 그것만으로 `Read` 가 사내에서 선다(claude-config #76 · 프록시 판 `17.6` 부터 · 지금 판의 자리는
`pgpt-proxy/README.md` 의 그림 끌어내기 칸).
- **블록을 지우지도, 앞에 끼우지도 않는다** — 짝이 깨지면 400 이고(`tool_use ids were found without
  tool_result blocks`), 짝 검사는 **위치를 본다.**
- **OpenAI 라우트의 `image_url` 은 우회가 아니다** — 200 을 내면서 색은 맞히고 **자리를 틀렸다**.
  반쯤 보는 것이 못 보는 것보다 비싸다: 틀린 답을 자신 있게 낸다.
- **프록시를 안 지나는 자리는 그대로 눈멀어 있다** — 사외·구독 로그인은 애초에 이 벽이 없고, `17.6`
  보다 옛 판 우리 프록시와 **정수 한 칸 번호 `17`~`30` 을 내는 프록시**(우리 옛 판이든 상류 판이든 그림
  끌어내기가 없다 — 상류는 v31 부터 든다)를 든 기계는 여전히 못 본다. 판은 `/health` 가 댄다.
- 재는 스크립트와 그것이 어디까지 재나는 `pgpt-proxy/README.md` 의 「재는 법」이 든다 — 눈가림 검체라 답을 화면에
  안 찍는다.

⚠ **그 180초는 요청 시작부터 재는 시계지, 글을 쓰는 시간이 아니다.** 두 관측이 정반대라 깨끗하게 갈린다 —
생성 시간의 벽이라면 0토큰 판이, 침묵 시한이라면 초당 51토큰이 흐른 판이 안 잘렸어야 한다.
둘을 함께 설명하는 것은 **요청부터의 절대 벽** 하나뿐이다.

⚠ **배치로 옮겨진 것이 아니다.** 앤트로픽 Message Batches 는 **별도 엔드포인트**
(`POST /v1/messages/batches`)이고, 호출자가 요청마다 `custom_id` 를 달아 **비스트리밍
파라미터로 싸서** 보낸 뒤 `batch.id` 로 폴링해 따로 받아 간다 — **스트리밍 단건 호출을
조용히 배치로 바꿀 자리가 프로토콜에 없고**, 클라이언트가 그 id 를 모르면 결과를 받을
길도 없다. 완료도 *"most batches complete within 1 hour; maximum 24 hours"* 라 3분 규모가
아니고, 50% 할인의 대가가 비동기인 계약이라 4.8초에 돌려주는 배치도 아니다.
**사내가 제 나름의 큐를 뒀다면 그건 앤트로픽 배치 API 가 아니라 사내 구현이다** — 밖에서 못 잰다.

⚠ **요청이 지나는 층은 셋이고, 180초에 끊는 것은 가운데 층이다** — 게이트웨이가 끊으면서 남긴 사유(위 표)로 갈렸다.

| 층 | 시한 | 어느 길을 끊나 |
|---|---|---|
| 앞단 HAProxy | **300초** (`timeout server`) | 스트림·비스트리밍 **둘 다**. 돌아온 본문이 JSON 이 아니라 HTML(`504 Gateway Time-out`)이라 그 층이 낸 것이 드러난다 |
| **P-GPT 앱** (Bedrock 변환) | **180초** · `180000 millis` | **스트림 길에서만.** 같은 앱의 비스트리밍은 300초까지 산다 — 왜 경로마다 다른지는 그쪽 안이라 밖에서 못 본다 |
| AWS Bedrock | 모른다 | 안 쟀다. 회사 문서의 `C055`(`/agent` 시한 「기본 ≥60초 · 운영팀이 조정」)로 보아 **엔드포인트마다 제 시한이 있고 운영이 조정한다** |

⚠ **290초에 끊는 시계가 하나 더 있다** — 사유 문장이 `Client execution did not complete before the specified timeout configuration:
290000 millis` 인 HTTP 500 이다(아뜰리에 회사 PC 기록 2026-10-20 · 응답 머리 없이 290초). 180초 줄의 `HTTP request execution` 과
문장이 달라 다른 시계이고, 위 셋 가운데 어느 층인가는 밖에서 못 갈랐다. 아뜰리에는 이 문구의 500 을 시한 초과로 읽어 한 번
되보낸다(아뜰리에 결정 0309).

⚠ **유휴(침묵) 시한이 아니다 — 요청 실행 시한이다.** 게이트웨이가 남긴 사유 문장이 `HTTP request execution` 이다:
앱이 **밖으로 나가는 호출**을 기다리는 시계이고, 침묵과 무관하게 걸린다. 26,836바이트가 쉬지 않고
흐르던 판이 같은 자리에서 잘린 것이 그 증거다. ⚠ **그래서 심장박동(keepalive)으로는 안 넘는다** —
주석은 클라이언트 쪽으로만 흐르고 게이트웨이의 시계를 못 되감는다(결정 0044(→ 0163)가 이미 그렇게 판정했다).
넘는 길은 **스트림이 아닌 길로 보내는 것**(결정 0051(→ 0163) 실측 · 프록시의 비스트리밍 갈래 — 압축은 기본으로 이 길이다 ·
결정 0082 → 0163), 또는 **한 번에 내는 양을 벽 안쪽으로 잘라 이어 쓰는 것**(게이트웨이 씨앗의 `WALL_MAX_TOKENS` · Claude Code 는
프록시의 출력 상한 · 결정 0082 → 0163)이다 — 뒤엣것은 생각이 길어 침묵하는 판에는 안 통한다.

**표본 하나 — 2026-08-27, 우리가 안 만든 클라이언트**(Claude Code VS Code 확장)가 같은
게이트웨이에서 `message_start` 하나만 받고 180초를 조용히 있다가 끊겼고, **스트리밍을 접고
다시 부르니 4.80초에 왔다** — 사람 손 없이. 되받기가 빨랐던 것은 그 길에 180초 시한이 없어서다.

**둘째 표본 — 2026-09-09 15:57, 같은 클라이언트(Claude Code 2.1.266 · claude-opus-4.7).** 첫 바이트
268ms 에 `message_start` 267바이트, 그 뒤 조각 없음 → **180.0초**(로그 시각 UTC 06:56:56.175 → 06:59:55.958)에
스트림이 빈 채 끝났고, 클라이언트가 비스트리밍으로 다시 불러 **10.4초**에 왔다. 값이 8-27 판과
같다 — 벽은 클라이언트와 무관한 게이트웨이 시계다. 로그에서 함께 드러난 것이 둘 있다. 그 클라이언트의
「150초 idle warning」은 **경고 줄일 뿐, 비스트리밍으로 되부르게 만든 것이 아니다**(제 유휴 시한은 300초라
벽이 먼저 왔다). 그리고 옵션 없이 생각을 켜는 모델(opus)에서 **생각하는 동안의 조각이 이 게이트웨이를 안
넘어온다** — gemini 는 흘려 달라 하면 흘러오는데(생각 조각 심장박동 · AI-prompt-helper 결정 0033), Claude
쪽은 같은 날 잰 값이 아래와 같다.

**Claude 쪽에서 생각을 하느냐는 모델이 정한다 — 요청에 적은 `thinking` 설정은 모델에 안 닿고, 생각 조각은
스트림으로 안 넘어온다(2026-09-09 18:18, atelier `_check/claude_thinking_probe.py` · `capture_proxy.py`).**
같은 물음(셈 셋)을 두 모델에, `thinking` 설정을 넣은 판과 뺀 판으로 보냈고, Claude Code 가 실제로 보내는
본문도 중계로 잡아 그대로 다시 보냈다. **다시 재는 스크립트는 씨앗에 있다** —
`seeds/gateway/_check/claude_thinking_probe.py`(설치본은 `~/.claude/seeds/gateway/`)이고 앱 없이 돈다.
본문을 중계로 잡는 `capture_proxy.py` 만 아뜰리에 것이라 설치본만 받은 사람은 못 연다. 생각을 재는 눈금은
초과 토큰(출력 토큰 − 눈에 보이는 글자 몫)이다:

- **`claude-opus-4.7` 은 어떤 본문으로 보내도 생각을 안 한다** — 앱 봉투에 `thinking` 을 켜도(초과 15) 꺼도(15)
  같고, Claude Code 의 본문(adaptive · effort high · 베타 여덟)을 모델만 4.7 로 바꿔 보내도 같다(34).
  옛 꼴 `enabled+budget_tokens` 는 4.7 이 문서상 400 으로 되받는데 200 이 온다 — 낱말이 모델에 닿기
  전에 떨어진다
- **`claude-opus-5` 는 어떤 본문으로 보내도 생각을 한다** — 켜도(90) 꺼도(91) Claude Code 의 본문으로도(142)
  앱 봉투에 `thinking` 설정 없이도(98). Opus 5 는 문서상 생각이 기본으로 켜진 모델이라 **모델 기본값이 켠 것**이다.
  Claude Code 의 `opus` 별칭은 이 게이트웨이에서 `claude-opus-5` 로 풀린다(중계로 잡은 본문)
- **생각 조각은 어느 판에도 없다** — Opus 5 가 생각한 판(18:18 판의 초과 78~148 · 첫 바이트 뒤 2~4초 침묵)에도
  `thinking` 블록·`thinking_delta` 가 0 이다. 바깥 API 는 같은 본문에 신호를 준다(리모트 실측 · 초과 97 과
  신호 99 가 맞는다 · 원형 기록은 안 남았다). 즉 **모델이 생각하는 동안 게이트웨이는 아무 조각도 안 흘린다.** 게이트웨이는
  요청을 Bedrock Converse 로 옮긴다(`Claude-Posco.setting.md` · 도구 호출 id 가 Converse 꼴 `tooluse_` + 22자 — 결정 0175) —
  Converse 스트림의 생각 조각(`reasoningContent`)을 게이트웨이가 안 옮기는 꼴과 맞는다
- **자동 모드의 서버 검토는 이 게이트웨이 너머로 못 온다 — 그래서 자리 파일이 서버 검토를 끈다(2026-10-27 · #215 · 2026-11-07).**
  Claude Code 2.1.278 부터 자동 모드의 분류기 판정을 Anthropic 서버가 본 요청 안에서 대신하는데, 그 부탁(`safeguards` 요청
  항목 · 짝인 `anthropic-beta` 값)과 답(응답의 safeguard_results 항목)은 그대로 통과하는 게이트웨이에서만 산다. Converse 변환은 그 항목을
  못 싣고 도구 호출 id 도 바꿔 쓰므로 부탁이 떨어지고, Claude Code 는 종전처럼 제 분류기 요청(`claude-sonnet-5` → 프록시가
  Sonnet 5.5 로 · 결정 0290)으로 물러난 뒤 경고를 띄운다. 루프백 프록시는 헤더 · 모르는 본문 항목 · 응답 이벤트를 그대로 통과시키므로 막는 쪽이
  아니다. **2.1.319 부터는 물러나지 않는다** — 경고에 Continue 가 없고 「Auto mode can't check actions in this session」으로
  검토가 필요한 도구 호출을 모두 거절한다(2026-11-07 · 회사 PC). 그래서 **자리 파일이 끄는 손잡이(`CLAUDE_CODE_AUTO_MODE_SERVER=0`)를
  심는다** — 서버 검토를 안 부탁하고 종전처럼 제 분류기로 판정한다. 그 대가로 경고라는 탐침은 사라진다: 게이트웨이가 통과시키게
  됐는지는 손잡이를 잠시 빼고 `/status` 의 「Auto mode server」 행으로 잰다. 문서는 그 손잡이를 임시라고 적는다 — 이름이
  없어지면 이 칸을 다시 본다
- **따라서 위 두 표본(Claude Code · `claude-opus-4.7`)의 180초 침묵은 생각이 아니다.** 4.7 은 이 게이트웨이에서
  생각을 안 한다. 첫 바이트 뒤 아무것도 안 온 채 벽에 닿은 원인은 게이트웨이 안쪽이고 밖에서 못 가른다.
  잡는 길은 하나다 — VS Code 를 `capture_proxy.py serve` 너머로 두면 멈추는 그 요청이 본문과 응답 시각
  (첫 바이트 · 첫 글자 · 벽)을 함께 남긴다
- **게이트웨이 팀에 낼 보고** — `gateway-report-claude-thinking-2026-09-09.md`(관측 사실 · 여쭙는 것 셋 · curl 재현 ·
  설치본에는 안 실린다). 답이 오면 이 절을 그 답으로 고친다. 이 절의 결함을 다른 보고들과 한 표로 묶어 「Bedrock InvokeModel 꼴
  끝점을 곁에 열면 무엇이 풀리고 무엇이 안 풀리나」로 다시 물은 것이 `gateway-report-bedrock-passthrough-2026-11-02.md` 다 — 끝점이
  어렵다면 지금의 변환기가 `thinking` · `output_config` 를 Converse 의 `additionalModelRequestFields` 로 넘기는 길도 함께 물었다
- atelier 는 회사에서 `claude-opus-5` 를 쓰므로 **생각이 켜진 채 조용히 돈다.** 렌더 봉투에서
  그 생각이 180초를 넘으면 스트림 벽 → 접은 비스트리밍이 300초를 더 태우고 504 (2026-09-07 14:07~14:15 실측,
  atelier `output/_fail/fail-141502`). 이 게이트웨이에서 침묵을 없애는 손잡이는 **모델 이름**뿐이다 — 4.7 은
  생각을 안 한다
- **동료 도구 `pgpt-one-click-connect` 에서 우리 프록시가 갈라 나왔다** — 사내 다른 사용자(sejuone-cloud)가 배포한
  원클릭 설치기(비공개)다. `127.0.0.1:18901` 에 파이썬 프록시(`app/opus5_proxy.py`)를 세우고 클라이언트의 base URL 을
  거기로 돌린다. 그 프록시가 처음 푼 것은 **Opus 5 직결 때의 400**(「assistant message prefill」 거절 — 그 저장소 README ·
  `docs/수동-설정.md`)이고, 우리 실패의 다수인 **200 뒤 침묵 → 504** 와는 층이 다르다(atelier
  `output/_fail/fail-141502`·`190126`·`191131` · 09-10 은 4.7 로도 504). atelier 는 prefill 로 끝나는 봉투를 안 보낸다 —
  이어받기(`llm._post` resume)도 user 「이어서」 마디로 끝난다. 상류는 그 뒤 이 벽을 제 회사 PC 에서 재며 프록시를
  v26 까지 올렸고(180초 절단 계수 · 압축만 비스트리밍 · 출력 상한 — 근거는 그 저장소의 `docs/CLAUDE-180초-실측.md` ·
  `docs/CLAUDE-장기작업-가이드.md`), 우리는 그 v33 을 마지막으로 받고 갈라섰다(결정 0163). 그쪽 설치기의 압축 설정(1M
  끄기 · 창 200K · 압축 비율)은 안 받는다 — 우리는 창을 1M 으로 연다(결정 0049 → 0207).
  **우리 판은 `posco/pgpt-proxy/`** — 무엇을 쓰고 무엇이 놀고 있나와 상류를 볼 때는 그 폴더의 README 가
  든다(결정 0041).
  - 건질 것 — 그쪽 `docs/P-GPT_연동_노하우.md` 가 「Claude 경로는 내부적으로 Bedrock Converse 로 변환」이라 적는다 — 제조사
    문서(`Claude-Posco.setting.md`)와 우리 로그의 도구 호출 id 꼴이 같은 사실을 든다. 그쪽 설치기는 Claude Code 에
    `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1` 을 심고 별칭(`opus`) 대신 명시 ID 만 쓰라 한다. `claude-sonnet-5` 는
    게이트웨이에 미등록이라 프록시가 `claude-sonnet-5.5` 로 바꿔 보낸다(결정 0290)
  - **실측 2026-09-14(회사) — 프록시는 벽을 안 넘는다.** 아뜰리에를 `ATELIER_GATEWAY_URL` 로 프록시 너머에
    두고 Opus 5 렌더 한 판: 첫 글자 없이 180초에 끊겼다(사용자 실측). 같은 날 Claude Code(VS Code 2.1.270 ·
    `claude-opus-5` · 프록시 너머) 75 요청 중 짧은 도구 루프는 첫 바이트 0.4초로 흘렀고, 셋은 60초 유휴
    워치독(`CLAUDE_BYTE_STREAM_IDLE_TIMEOUT_MS`)에 끊겨 비스트리밍으로 되받아 각 65초쯤에 성공, 13:50 의
    한 턴은 180초 벽 → 비스트리밍 300초 초과 → 재시도 300초 초과 → 14:04 포기(14분). 자동 압축 요청
    (`source=compact`)도 첫 바이트 뒤 멈췄다 — 압축을 다른 모델로 돌릴 설정은 문서에 없다. 원형은
    `cli-log/2026-09-14 132157.593 *` · `cli-log/autocompact problem.txt`. 그래서 프록시가 Opus 5 의 문(400)을
    연다(결정 0041). 별칭을 어디 두나는 그 뒤 결정 0046 → 0206 이 든다 — 기본도 `opus` 별칭도 Opus 5.5 다. 4.7 을 고르는
    자리는 결정 0048 이 `modelPicker` 로 옮겼다
  - **워치독 둘은 끊는 쪽이 Claude Code 일 때만 효과가 있다 — 실제로 끊던 것은 게이트웨이였다(2026-09-17 실측).**
    자리 파일이 유휴 워치독 둘(`CLAUDE_BYTE_STREAM_IDLE_TIMEOUT_MS` · `CLAUDE_STREAM_IDLE_TIMEOUT_MS`)을 10분으로
    심고, 프록시가 상류 침묵 15초마다 SSE 주석을 흘린다(`/health` 의 `keepalives` · 결정 0082 → 0163). **둘 다 그대로 두지만
    이 벽에는 안 통한다** — 까닭은 위 층 표가 든다. 워치독 10분은 압축의 비스트리밍 길을 받치는 난간이기도 하다 — 그
    길은 답이 다 올 때까지(최대 300초) 클라이언트로 한 바이트도 안 보낸다(결정 0082 → 0163). ⚠ **바이너리 실측 2026-09-17**: 값으로 읽히는 것은
    `CLAUDE_BYTE_STREAM_IDLE_TIMEOUT_MS` 하나고, `CLAUDE_STREAM_IDLE_TIMEOUT_MS` 는 **`>0` 인지만 보는 스위치**다
    (원격 설정을 무시하라는 뜻 · 첫 변수가 이미 이겨 그 갈래는 안 밟힌다). 클램프도 있다(`Math.min(Math.max(…))`).
    압축 모델을 따로 두는 설정은 문서에 없다(claude-code-guide 재확인 2026-09-15)
  - **머리를 끝내 안 보내는 스트림 요청은 프록시가 머리 기다림 한도에서 대신 끊는다(결정 0220 · 한도 0297).** 게이트웨이가 180초 절단도 안 하고
    응답 머리 없이 서는 판이 있다(회사 VDI 2026-11-05 · 235 · 271초 · 그 판 내내 5xx 0 · #237). 그동안 워치독 10분과 프록시의
    600초 기다림이 둘 다 안 끊어 세션이 사람의 ESC 까지 섰다. 그래서 프록시가 상류로 스트림을 보낸 Claude 요청에 머리
    기다림 한도(값은 `pgpt-proxy/README.md` 쓰임 표 · 결정 0297)를 두고, 넘기면 게이트웨이 절단과 같은 꼴의 500 으로 답해 Claude Code 가 다시 보내게 한다. 압축의 비스트리밍 길은
    한도 없이 기다린다 — 워치독 10분을 그대로 두는 까닭이 그 길이다. 머리 없이 30초 넘게 선 판은 그 세션의 다음 프롬프트에
    한 줄로 알린다(훅 `stall-note.sh`)
  - **끊는 쪽이 게이트웨이(180초 스트림 상한)면 셋째 방법 — 프록시가 스트림을 비스트리밍으로 받아 SSE 로 지어
    낸다(결정 0051 실측 · 지금 구현은 상류 v25 · 결정 0082 → 0163).** 회사 PC 실측 2026-09-16(이슈 #46): 직결 `stream:false` 는
    119초에 `200`, 300.04초에야 **앞단 HAProxy** 가 `504`(HTML) — 비스트리밍 경로에는 180초 상한이 없다. 그래서
    프록시는 **압축 요청**의 `stream:true` 를 상류엔 `stream:false` 로 보내고 답을 다 받아 SSE 로 짓는다(`/health` 의
    `compact_unstream` · 기본 켬). 압축이 아닌 턴은 그 길로 안 보낸다(결정 0201). 다음 벽은 앞단의 300초다.
    ⚠ **압축이 아닌 턴까지 비스트리밍으로 보내면 큰 도구 인자가 빈다 — 그래서 그 길을 두지 않는다**(실측 2026-09-17 ·
    재현 3회). 켠 판에서 `Edit` 호출이 `input={}` 로 오고(`out=78/64000` 이라 한도와 무관 · `stop_reason` 은 정상
    `tool_use`) 같은 판의 작은 `Bash`(163B)는 멀쩡하다. **SSE 를 짓는 코드 탓은 아니다** — 그때 6,642자 도구 입력이 SSE
    왕복해 글자 대 글자로 살아남았다. 까닭은 게이트웨이 안이라 밖에서 못 본다. 곧 **스트림 경로와 비스트리밍 경로가
    다르게 도는 증거가 둘**이다(180초 시한 · 이 인자 유실). 도구를 안 부르는 압축만 기본으로 그 길에 보내는 까닭이
    이것이다. 도구를 안 쓰는 아뜰리에는 켜서 벽을 비껴갈 수 있다
  - **안티그래비티 CLI(터미널의 `agy`)는 로그인 없이 회사 키로 선다** — VS Code 확장 `Google.google-antigravity` 의
    사이드바는 아니다: 누르면 Google 계정 · Google Cloud(법인) 로그인을 요구해 회사 키로는 안 선다(사용자 확인 —
    개인 구독으로 로그인하면 회사에서도 쓴다). 그래서 설치기는 그 확장을 사외에서만 깐다. 회사 키를 읽는 자리는
    `agy` 쪽에 셋이 있다 — `~/.gemini/antigravity-cli/settings.json` 의 `modelProvider: "gemini"` ·
    `GEMINI_API_KEY` · `GOOGLE_GEMINI_BASE_URL`(Gemini CLI 와 **같은 이름을 공유한다** — 값이 게이트웨이 주소라 `agy` 는
    로컬 프록시를 안 지나고, 프록시가 꺼져도 선다 · 결정 0203).
    그 셋으로 `agy` 가 `authenticated via gemini_api_key` 를 찍고 게이트웨이가 답했다(실측 2026-09-17 ·
    `gemini-3.6-flash --effort medium`). **게이트웨이가 답했다는 근거**는 게이트웨이만 내는 이 문구다 —
    「모델을 찾을 수 없습니다 … 회사코드: 02」
    ⚠ **`GOOGLE_API_KEY` 가 사용자 환경에 있으면 회사 키를 제친다** — `agy` 가 스스로 알린다(`Both GOOGLE_API_KEY and
    GEMINI_API_KEY are set. Using GOOGLE_API_KEY.`). 그러면 **답은 오는데 구글에서 온다** — 답이 왔다는 것과
    게이트웨이가 답했다는 것이 다른 명제다. 가르는 것은 위의 게이트웨이만 내는 문구다
    ⚠ **제목 짓기는 못박힌 이름으로 나가 `400` 으로 진다 — 제목만 안 붙고 본 턴은 선다.** `agy` 가 대화 제목 생성에
    `gemini-3.1-flash-lite-preview` 를 쓰는데 게이트웨이에는 `-preview` 없는 판만 있다(직결 `400 P002 모델을 찾을 수
    없습니다` · 회사 실측 2026-10-30 · #226 ⑯). 고를 모델을 바꿔도 이 이름은 그대로다(실측: `3.6-flash` · `3.1-pro-low` ·
    `3.8-flash-low` 세 판 다 같은 이름) — 바이너리 상수라 `agy` 쪽에 갈 손잡이가 없다. 프록시가 이름을 갈아 보내는 길은
    `agy` 를 프록시에 매어 두는 값이라 안 둔다(결정 0203).
    ⚠ **`-preview` 라고 다 없는 것이 아니다** — `gemini-3.1-pro-preview` 는 게이트웨이에 실제로 있고 본 턴이 그 이름으로
    통한다
  - **게이트웨이는 `POST /v1/messages/count_tokens` 를 404(`E006`)로 되돌린다** — 같은 로그. Claude Code 는
    「count unavailable, estimating locally」로 넘어가 해는 없다. 게이트웨이 팀 보고에 얹을 한 줄. 프록시 너머의 Claude Code 는
    이 404 를 게이트웨이가 아니라 프록시에게서 받는다(`pgpt-proxy/README.md` 쓰임 표의 토큰 세기 칸)
  - ⚠ **회사 문서가 「기본 추천」으로 드는 `gemini-2.5-flash` 는 우리 회사 코드(02)에서 안 돈다** — 직결로 `P002 모델을 찾을 수
    없습니다` 이고 `gemini-2.5-flash-lite` 도 같다(실측 2026-10-30). `Gemini-Posco.setting.md` 의 예시 코드를 그대로 베끼면 여기서 걸린다.
    같은 날 `gemini-3-flash-preview` · `gemini-3.1-flash-lite` · `gemini-3.1-pro-preview` · `gemini-3.5-flash` 는 200 으로 답했다
  - **Gemini 길(`/v1beta`)의 답은 Gemini API(AI Studio) 꼴이다 — Vertex AI 꼴이 아니다(회사 실측 2026-10-30 · #226 ⑯).** 맨 위 칸이
    candidates · modelVersion · responseId · usageMetadata 넷이고 usageMetadata 에 serviceTier · thoughtsTokenCount 가 실린다.
    Vertex 의 답에 서는 createTime · usageMetadata.trafficType 은 없다 — 이 길의 답을 견줄 공개 문서는 Gemini API 의 것이다
  - **게이트웨이 앞단의 타이머는 둘이다(회사 실측 2026-10-30 · #226 ⑦ ⑧).** 쉬는 keep-alive 연결은 30.0초에 닫고(FIN),
    응답이 300초 안에 안 끝나면 `504 Gateway Time-out` HTML 을 낸다 — 프록시 없이 보낸 `max_tokens=64000` 생각 턴이 300.1초에
    그렇게 졌다(n=1). 프록시는 연결을 요청마다 새로 열어 앞엣것을 안 만나고, 뒤엣것을 출력 상한으로 피한다(`pgpt-proxy/README.md`)
  - **라우터는 `/gpgpta01-gpt` 아래를 둘로 가른다 — Bedrock 꼴 끝점은 없다(회사 실측 2026-10-28 · #215).**
    `/gpgpta01-gpt/**`(루트 포함)는 세션 · SSO 영역이라 모르는 경로가 302 → SSO 로그인 오류 페이지(errors/ssoLoginError)로, Bearer 를 주면
    `C090`(토큰 꼴 거절)으로 온다 — 지어낸 경로와 구별되지 않아 거기서 두드린 400 은 아무것도 안 가른다.
    `/gpgpta01-gpt/v1/**` 는 API 키 영역이라 **아는 길은 400 · 405, 모르는 길은 404 `E006`** 으로 갈린다(위 `/v1/messages/count_tokens`
    의 404 도 같은 자). 그 영역에 Bedrock 꼴(`/v1/model/<모델>/invoke` · `…/invoke-with-response-stream` · `/v1/bedrock/…` ·
    `/v1/converse`)을 넣으면 전부 404 라, Claude Code 의 Bedrock 길(`CLAUDE_CODE_USE_BEDROCK=1` · `ANTHROPIC_BEDROCK_BASE_URL`)
    로 붙을 끝점은 P-GPT 가 열어야 생긴다. `/v1` 이 아닌 다른 접두사에 사는지는 밖에서 못 본다

⚠ 위 두 표본(2026-08-27 · 09-09)에서 비스트리밍 재요청이 빨리 온 것(4.80초 · 10.4초)은 둘 다 캐시나 짧은 답
덕일 수도 있다 — 스트림을 접은 길이 정말 빠른지는 표본 둘로 못 가른다.

## 아직 안 잰 것 — 다음에 잴 자리

- **`anthropic-beta` 의 `output-128k-2025-02-19`(128K 출력)가 서나.** 이 헤더는 문서 헤더 표에 없고, 같이 싣는
  `extended-cache-ttl-2025-04-11`(캐시 1시간)은 게이트웨이가 안 옮긴다는 것을 쟀다(위 표 「캐시 1시간」). 128K 출력도
  흘려 버리면 출력 상한은 옛 값이다 — 상한 근방까지 쓰는 답을 따로 재야 가린다
- `tool_choice` 의 나머지 세 값 · `metadata.user_id` · `temperature`·`top_p`·`top_k`

**재는 자리** — `atelier/_check/` 의 프로브들: `tool_probe.py`(도구·이미지·`tool_choice`) ·
`cache_probe.py --live`(캐시 쓰기/읽기) · `attach_probe.py`(첨부 블록). 원형 응답은
`atelier/_check/log/` 에 남는다. **여기 수치를 손으로 옮기지 말고 그 프로브를 다시
돌린다** — 게이트웨이는 예고 없이 바뀐다.

## 네트워크 접근

- GitHub **HTTPS만 가능** (`github.com`, `api.github.com`, `raw.githubusercontent.com` 전부 200). 프록시 없음, 직결.
- GitHub **SSH는 차단** (22번, 443번 대체 포트 모두 타임아웃) → 리모트는 반드시 `https://...` 형식
- **`code.claude.com`(Claude Code 공식 문서)은 차단** — 차단 장비가 카테고리 「Claude」 · `[차단][전사] 기본정책` 으로 막아
  HTTPS 는 TLS 가 아예 안 서고(`WRONG_VERSION_NUMBER`) 평문은 안내 페이지가 온다(2026-10-27 · #215). docs.claude.com ·
  platform.claude.com · anthropic.com 은 열린다. 그 문서가 필요하면 사외에서 `.md` 를 붙여 받는다
  (`https://code.claude.com/docs/en/<쪽>.md`) — 해제 요청은 자주 읽게 되는 날 낸다
- **chatgpt.com 도 같은 기본정책에 막힌다** — HTTP 200 · `Server: ePrism` · 안내 iframe HTML 이 온다(회사 PC 실측 #302).
  모델 요청은 루프백 프록시 → 게이트웨이로 가 이 차단과 무관하지만, **Codex VS Code 확장은 사용자 정의 제공자로 써도
  chatgpt.com 의 ces/v1/rgstr · ces/v1/telemetry/intake · ces/statsc/flush(사용 통계) · /wham/usage(사용량 표시)를 webview 에서
  직접 부르고, 진 것을 `[error] Error fetching` 으로 몇 초마다 남긴다**(같은 실측). [확장 설정 문서](https://learn.chatgpt.com/codex/developer-settings?surface=ide)
  에는 이것을 끄는 설정이 없다. **Codex 설정 파일(config.toml)의 `[analytics] enabled = false` 가 그 가운데 ces/* 셋을 끈다** —
  문서상으로는 Codex 본체의 지표 내보내기를 끄는 키인데(openai/codex [otel/src/config.rs](https://github.com/openai/codex/blob/78f6b113039b6cd6119bc857081d726c8924df9d/codex-rs/otel/src/config.rs)) 확장 화면의 호출에도
  먹는다: 대화가 도는 동안 ces/v1/rgstr 오류가 1 분에 43 ~ 160 줄이던 것이 키를 넣고 VS Code 를 다시 연 뒤 0 줄이다(회사 PC 실측
  2026-11-20 · #302). Codex 서버가 뜰 때 읽는 값이라 이미 떠 있던 창에는 안 먹는다. 그래서 회사 Codex 틀(`posco/Codex-CLI.setting.toml`)이
  이 키를 든다. /wham/usage(3 분에 10 줄 남짓)와 ab.chatgpt.com/v1/initialize(창이 뜰 때 3 줄)는 이 키로 안 꺼지고 끄는 설정도 없다 —
  같은 증상의 상류 이슈는 [openai/codex#19371](https://github.com/openai/codex/issues/19371)(열림)
- **Codex 는 게이트웨이의 HTTP 500 을 본문과 상관없이 「We’re currently experiencing high demand…」로 바꿔 보인다**
  (openai/codex [api_bridge.rs](https://github.com/openai/codex/blob/78f6b113039b6cd6119bc857081d726c8924df9d/codex-rs/codex-api/src/api_bridge.rs) 가 500 을 고정 오류 하나로 · [error.rs](https://github.com/openai/codex/blob/78f6b113039b6cd6119bc857081d726c8924df9d/codex-rs/protocol/src/error.rs) 가 그 오류를 이 문구로).
  그 문구는 과부하의 증거가 아니고, 어느 층이 졌나(P-GPT 코드)는 루프백 프록시의 `complete …` 줄 오류 칸에만 남는다
  (`pgpt-proxy/README.md` 「진단」 칸)
- Git 인증 세팅 완료: `credential.helper=manager` (GCM + OAuth 방식, PAT 불필요, 첫 push 때 브라우저 로그인)
- Git 신원·기본 브랜치·`core.autocrlf` 는 **세션 훅이 심는다** — 원본은 훅 몸통
  `claude-config/.claude/hooks/session-start-body.sh` 의 개인 칸(`deploy_personal`)이다(`session-start.sh` 는
  몸통을 찾아 넘기는 문지기다). 여기 옮겨 적으면 어긋난다
- Supabase 접근 가능
- Google Drive, Gmail 발신은 사내망에서 불가
- **사내 메일은 릴레이 `antispam.posco.net:25` 에 바로 넣으면 나간다 — 인증이 없다.** STARTTLS 는 광고되지만 핸드셰이크에서
  서버가 연결을 끊어, 평문으로 다시 붙어야 보낸다 — 본문이 사내망을 평문으로 지난다. 회사 메일 가이드(회사 GitLab 원본의
  `docs/guides/futurem-smtp.md`)는 서버 값을 안 주고 587 · STARTTLS · 인증서 검증을 기본으로 적어, 그대로 짜면 이
  릴레이에서 진다. 회사 PC 실측 · intelligence `8abc68c`(사내 PC 발행기 · 2026-11-02) — 스킬 company-mail 이
  깔린 PC 의 코드는 그 스킬의 보내는 손 `mailer.py` 를 불러 쓰고(`scripts/README.md` 「앱에서 쓰기」), 그 스킬이 없는 자리의 앱은 이 값으로 짓는다
- **사내 메일함은 Lotus Notes(HCL Domino) 웹메일이고, 받는 길은 웹뿐이다.** 메일함 서버(`pcfma0b.posco.net` 을 비롯한 클러스터 — 메일 파일은 사람마다 그 가운데 한 서버에만 산다 · 웹메일
  주소창의 `…/이름.nsf`)는 80 · 443 만 열려 있고 IMAP · POP3 · Notes(1352)는 닫혀 있다. 앞에 사내 SSO(`swpsso.posco.net`
  → ADFS `adfs.m365.posco.net`)가 서고, 끊긴 세션에는 오류 대신 200 에 SSO 로 보내는 HTML 을 준다. **회사 데스크톱은 새
  브라우저로 `…/saml_login.jsp?companyCode=shared` 를 먼저 열면 입력 없이 넘지만, 도중의 「다른 PC에서 EP 접속 정보」 창을
  「확인」해야 넘고 그것이 다른 쪽 세션을 끊는다** — 메일 서버 세션도 SSO 세션에 묶여 함께 죽는다. 사람의 세션을 안 깨고
  읽으려면 그 사람의 Edge 를 디버깅 포트(`127.0.0.1`)로 띄워 CDP 로 붙는다(회사 데스크톱 실측 · mail-secretary #1 · 2026-11-03)
  — **VDI 는 ADFS 의 통합 인증(`/adfs/ls/wia`)이 401 로 지고**, 사람이
  브라우저에서 로그인해야 세션이 선다. 세션 쿠키로 목록(`XML_Inbox?ReadViewEntries` — XML · `outputformat=JSON` 도 된다)
  · 본문 조각(`/0/<unid>/Body/M1.1`(평문) · `M1.2`(HTML)`?OpenElement`) · 첨부(`/0/<unid>/$FILE/<이름>` · 바이트 그대로 ·
  한글 이름도)를 받고, **이 셋은 메일의 읽음 표시를 안 바꾼다. 문서를 여는 `?OpenDocument` 는 바꾼다.** 읽음은 목록의
  `read` 열이 든다(`ico-nomail` 이 안 읽음). REST(`/api/data`)는 서버에는 서 있지만 메일 문서에 403 이다. 회사 VDI
  실측(2026-11-03 · 제 주소로 보낸 첨부 둘의 시험 메일) — 받는 손은 스킬 company-mail 의 `scripts/inbox.py`, 세션은 스킬 ep-login 의 `scripts/edge_session.js`
  — 폴더 · 보낸편지함 · 받는 사람 목록(보기 `!전체목록추출용`) · 사내 주소록 · 읽기 전용 막(`ChangeRefused`) · 읽음 반영 손(`mark_read` · `mark_unread`)의 주소와 실측은 `.claude/skills/company-mail/references/SOURCES.md` 「inbox.py」가 든다(#235 ④)
- npm 레지스트리 접근 가능
- 신규 패키지는 **유료 라이선스인지만** 본다 — 설치 시점에 이미 걸리는 확인이다. 무료면 그대로 깐다.
  ⚠ **개인 도구 · PC 에서 도는 앱 이야기다** — 회사 방식(SR → 회사 GitLab)으로 배포하는 앱은 사내 승인 패키지만 쓴다(스킬 `inhouse-app`)

## 환경

- Windows 11 Enterprise, PowerShell (Git Bash 병행), VS Code
- Node.js v24.x (npm 11), Python 3.14.6, Git 2.55
- PostgreSQL CLI(`psql`) 미설치 — 로컬 DB 필요시 설치 안내 요청
- 기계 범위 설치(MSI · winget `--scope machine`)도 관리자 승인 창(UAC) 없이 지나간다(사용자 확인) — 설치 길을 고를 때 승인 창을
  피하려고 느린 길을 고르지 않는다
- `.env` 로드 시 항상 `load_dotenv(override=True)` — **`.env` 가 이미 선 환경변수를 덮는다**(우선순위 `.env` > `$env:` · 시스템).
  이미 선 값을 이기게 하려면 `override` 를 빼야 한다
- 근무 외 시간 PC 종료 → 야간 자동화 스케줄러는 별도 협의 전 가정 금지

## 보안

- API 키는 사람마다 P-GPT 앱 안의 API 신청 절차로 신청해 받는다 — 설치 창의 「API 키」 입력란에 넣는 값이 이것이다
- API 키를 채팅/파일/커밋에 절대 노출 금지. 유출 시 IT 재발급 요청
- PII, 계약, HR 문서는 처리 대상 아님

## 구현 범위 (전역)

⚠ **사내 PC 에서 도는 도구 이야기다.** 회사 방식(SR → 회사 GitLab → CI/CD)으로 배포하는 사내 앱은 회사 기준을 따른다 —
스택은 Python + FastAPI 로 고정이고, 인증이 필요하면 SSO 로 붙인다(자체 구현 금지). 그 길은 스킬 `inhouse-app` 이 든다.

- 로그인/인증/권한 구현 불필요 — 별도 시스템에서 처리됨. 요청 없으면 만들지 말 것
- 기본 스택 권장: **Node.js + PostgreSQL** (Supabase 사용 가능하니 자연스럽게 매칭)
- 모바일 앱 개발은 범위 밖 — 웹만

## 기타

- 에러 발생 시 원인 한 줄로 먼저, 고치기 전에 확인
- 프로젝트별 CLAUDE.md가 있으면 그쪽 규칙 우선 (atelier, intelligence 등)
