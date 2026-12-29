# Teams 에이전트 — 잰 것과 코드로 읽은 것

채팅 캐시의 꼴 · 보내기 · 봇 서버 · 접은 Edge 로 웹 Teams 를 여는 법은 채팅 손이 든다 — 스킬 company-teams 의 `references/SOURCES.md`(아래 「채팅 손의 출처」).

## 그림 — 화면 캐시에서 꺼낸다

이 PC 에서 Teams 가 켜진 채 잰 것(2026-12-29):

- 그림 글의 `content` 에는 `<img src="https://…asyncgw.teams.microsoft.com/v1/objects/<id>/views/imgo" itemtype="http://schema.skype.com/AMSImage" itemid="<id>">` 이 든다. 캐시의
  그림 389 장 가운데 383 장이 이 꼴이고, 나머지는 giphy · 스티커 · 보내는 중인 `blob:` 이다(보낸 뒤 이 꼴로 바뀐다)
- 바이트는 메시지 캐시에 없고, 같은 프로필의 화면 캐시 `WV2Profile_tfw\Cache\Cache_Data` 에 있다. 열쇠는 `1/0/_dk_https://microsoft.com https://microsoft.com <그 주소>` 다
- 그림 하나가 두 벌이다 — `views/imgps`(원래 크기의 PNG, 43 장 가운데 40 장)와 `views/imgo`(가로 800 까지 줄인 JPEG, 43 장 다). 83 개가 다 끝 표지까지 온전했다
- 이레 안의 45 장은 다 남아 있었고 한 달 안은 288 장 가운데 286 장이었다. 45 장 가운데 39 장이 글이 앉은 지 1 분 안에 섰고, 몇 장은 3 ~ 7 분 걸렸다
- 앱이 쥔 파일이라 보통 `open` 은 거절되고, 공유 모드(읽기 · 쓰기 · 지우기)를 댄 `CreateFileW` 는 열린다
- Graph 의 `hostedContents` 는 403 이다 — `Chat.Read` 가 든다(채팅 손의 출처 「안 쓰는 길」)

blockfile 의 꼴 — 버리는 프로필의 창 없는 Edge 159 가 쓴 폴더에서 잰 것이다. 두 벌씩 여덟 그림이 다 바이트까지 같게 나왔고, Edge 가 켜져 파일을 쥔 채로도 그랬다:

- `index` — 표지 `0xC103CAC3` · 판 `0x30000` · 머리 368 바이트, 그 뒤가 칸 0x10000 배의 자리(uint32). 칸은 열쇠 해시의 아래 비트다
- `data_0..3` — 표지 `0xC104CAC3` · 판 `0x20000` · 머리 8192 바이트, 덩이는 36 · 256 · 1024 · 4096 바이트. 7,308 바이트 본문은 덩이에, 30,006 바이트부터는 `f_xxxxxx` 하나로 섰다
- 자리의 비트 — 28 ~ 30 갈래(0 은 따로 선 파일) · 24 ~ 25 덩이 수 − 1 · 16 ~ 23 파일 번호 · 0 ~ 15 첫 덩이
- 항목(256 바이트 덩이) — 해시 0 · 다음 4 · 열쇠 길이 32 · 긴 열쇠의 자리 36 · 크기 넷 40 · 자리 넷 56 · 열쇠 96. 본문은 둘째 줄기다

## 캐시에서 쓰는 것

- 켠 사람의 글인가는 채팅 손의 출처가 든 `isSentByCurrentUser` 로 가린다 — `--everyone` 으로 켠 방만 이 칸을 안 본다
- 켤 때 한 번 풀어 메모리에 들고, 그 뒤에는 2 초마다 로그에 붙은 것만 읽는다. 로그 파일이 갈리면(압축) 새로 선 테이블까지 읽는다

## 에이전트가 부르는 명령줄 — 가짜 서버에 대고 받은 요청에서 잰 것(Codex CLI 0.180.0 · Copilot CLI 1.0.129)

- Codex 의 `turn.completed` 토큰은 대화 처음부터의 합이다 — 이번 물음의 몫은 앞 합과의 차다. Copilot 의 `--usage-output-file` 도 같다
- Codex 의 코드 실행 · 파일 고치기 · 다른 에이전트 · 그림 보기 도구는 깃발로 안 꺼지고 모델 정보에서 나온다 — `model_catalog_json` 에 그 칸을 던
  사본을 주면 빠진다. 남는 것은 MCP 자료를 읽는 도구 셋 · 웹 찾기 · 붙인 MCP 도구다
- 그림 — Codex 는 `-i <파일>`(새 대화 · `resume` · `fork`), Copilot 은 `--attachment <파일>`(새 대화 · `--session-id` 로 이은 대화)이 그림을 요청 본문에 싣는다. `-i` 는 뒤의 말을 다 그림으로
  삼켜 깃발이 뒤따라야 한다. 이은 물음은 앞의 그림을 대화 기록에서 다시 싣는다 — 파일은 지워도 된다
- Codex 의 모델 정보에서 `input_modalities` 를 글로 깎으면 그림 자리에 `image content omitted because you do not support image input` 이 간다. 안 깎아도 파일을 여는 도구는 안 생긴다
- Copilot 은 그림을 받는 모델이면 넘기는 글에 「images and they have been attached」를 더하고 `user.message` 사건에도 적는다. 그림을 안 받는다고 댄 모델이면 안 더한다
- Claude 는 글에 적힌 자리를 Read 로 연다. 허락을 묻는 설정에서는 작업 폴더 밖이라 거절되고, `--add-dir <폴더>` 를 주면 읽는다(실물 답으로 잼). 이은 대화는 파일을 지운 뒤에도 그림을 안다
- Codex 는 띄운 MCP 서버에 `env_vars` 로 이름을 댄 환경 변수만 더 주고, Copilot 은 제 환경을 통째로 준다
- `CODEX_API_KEY` 가 환경에 있으면 Codex 는 로그인 파일 대신 그 열쇠로 묻는다
- MCP 서버가 안 뜨면 둘 다 그 도구 없이 답을 낸다
- 없는 모델을 대면 Copilot 은 `Model "…" is not available.` 로, 없는 대화를 이으면 Codex 는 `no rollout found` 로 끝난다

## 업무 모드 — 정식 명령줄 대화를 창 없이 잇는 법

공식 문서에서 읽은 것(2026-12-25) — Claude Code `https://code.claude.com/docs/en/headless` · `https://code.claude.com/docs/en/cli-reference`, Copilot CLI
`https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference`:

- `claude -p` 는 말을 표준 입력으로도 받고, 규범 · 스킬 · 훅을 자리에서처럼 싣는다. 새 대화는 `--session-id <UUID>`, 잇기는 `--resume <UUID>` 다.
- `--output-format stream-json --verbose` 는 사건을 한 줄씩 낸다. 뒤에서 돌린 일이 남으면 `result` 뒤에도 프로세스가 살아 `result` 를 또 낸다
- 화면이 없어 허락을 물을 자리에서는 그 도구가 거절되고 대화가 그것을 안다 — 이 손은 넓히는 깃발을 안 붙인다. 사람이 대화를 다 허락하는 모드로 정해 둔 PC 면 일일 보고의 맡기기와 같은 몸(`talk_line`)이 그 모드를 따른다
- Copilot 은 `--session-id` · `--resume=<id>` · `--no-ask-user` · `--output-format json` 을 든다. 모델 단계는 `--model auto --fusion-tier standard` 다

집 PC 의 실물 Claude Code 2.1.358 을 가짜 캐시 · 가짜 Graph 에 물려 잰 것:

- 도는 일을 두고 한 말의 뜻은 심부름 모델이 도구 없이 가른다 — 말 열다섯(멈춤 · 진행 · 끝 · 맡기는 말과 그것을 닮은 말)을 다 맞게 갈랐고 하나에 2~4 초다
- `openpyxl` 로 지은 엑셀은 셈식의 값이 비어 휴대폰 미리 보기에서 빈칸이다. 이 PC 의 엑셀로 열어 저장하면 값이 든다
- 물음으로 차례를 맺고, 이은 차례의 「응」을 그 답으로 알아듣고, 파일을 짓고, 표지 줄로 그 파일을 건넸다
- 다른 폴더에서 이어도 그 번호를 찾아 이었다
- **대화가 커지는 끝을 거는 손잡이도 도구마다 다르다**(2026-12-29, Claude 2.1.358 · Codex 0.180.0 · Copilot 1.0.129). Claude 는 홈 설정의 `env` 에
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW` 가 서 있으면 자식의 환경값도 `--autocompact` 도 지고 `--settings` 의 `env` 만 이긴다(`/context` 의 창으로 봤다). Codex 는
  `-c model_auto_compact_token_limit` 이 홈의 35 만을 이긴다. Copilot 은 `COPILOT_BACKGROUND_COMPACTION_THRESHOLD` 가 창의 몫이고 기본 창은 272,000 이다. Codex 와 Copilot 은
  가짜 모델 서버로 20 만을 넘긴 대화를 이어, 건 판만 요약하는 것을 봤다 — 회사 계정의 Copilot 모델마다 기본 창이 얼마인지는 안 쟀다
- **창 없이 대화를 요약하는 길은 도구마다 다르다**(같은 판에서 잰 것). Claude 는 `-p` 로 이은 대화의 표준 입력에 `/compact` 를 주면 된다 — 5 만 토큰이 9 천이 되고 10 초 남짓 걸리며, 이어 물으면 앞의 사실을 안다.
  `codex exec` 와 `copilot -p` 에는 그 명령이 없어 서버로 띄워 시킨다. Codex 는 `codex app-server` 의 `thread/resume` → `thread/compact/start` 이고, 진짜 명령줄에 가짜 모델 서버를 물려 요약하고 이어 답하는 데까지 됐다.
  Copilot 은 `session.resume` → `session.history.compact` 다(`sessions.open` 으로 열면 `Session not found`). 모델을 안 대고 이으면 `auto` 로 열려, 대화가 쓰던 모델을 함께 댄다. 요약만은 제 모델 연결(BYOK)을 물려도 GitHub 로 가,
  이 PC 의 계정으로는 거절하는 답(한도 · 모델 없음)까지만 봤다
- 묶음(Job Object)을 끊으면 명령줄이 띄운 자식까지 끝난다. 부모만 끊으면 자식이 남는다
- 일하는 도중에 이 손이 죽은 뒤 같은 번호로 이으면 대화가 서 있고, 어디까지 됐는지 제 파일을 보고 답한다
- 파이썬이 글로 연 표준 입력은 줄바꿈을 `\r\n` 으로 바꾼다 — 친 그대로 넘기려면 바이트로 준다

방에서 앱과 모델을 고르는 길 — 집 PC 의 실물 명령줄에서 잰 것(Claude Code 2.1.358 · Codex CLI 0.180.0 · Copilot CLI 1.0.129). Codex 와 Copilot 은 계정의 한도가 차 있어, 답이 온 차례는 모델 자리에 가짜 서버를 물려 쟀다:

- **세 도구 다 안 내주는 모델을 고를 때가 아니라 말을 넘긴 뒤에야 거절한다.** 글은 Claude `issue with the selected model` · Codex `The model '…' does not exist or you do not have access to it` · Copilot `Model "…" is not available` 이다. 거절된 뒤 이은 차례는
  Claude 와 Codex 는 멀쩡하고, Copilot 은 거절된 이름을 대화에 적어 두어 모델을 또렷이 대야 풀린다. 닫힌 단계(`--fusion-tier`)를 이은 대화에 대면 `Auto preference "…" is disabled` 로 글이 또 다르다
- **Codex 의 번호는 Codex 가 짓는다** — 첫 사건 `thread.started` 가 댄다. `exec resume <번호>` 는 번호를 지키고 `exec fork <번호>` 는 새로 짓는다. 이을 때 `-m` 을 안 대면 설정의 모델로 간다
- **Codex 는 앞 차례에 댄 `sandbox_mode` · `approval_policy` 를 대화에 적어 두고 다음 차례에 되쓴다** — 보기만 하는 차례가 닫은 허락이 남는다. 이은 차례마다 설정의 값을 다시 대면 돌아온다
- **Codex 의 MCP 는 `-c mcp_servers={}` 로 안 꺼진다** — `-c mcp_servers.<이름>.enabled=false` 를 하나씩 대야 도구가 빠진다
- Codex 의 자리 글은 `-c developer_instructions=…` 로 싣고, 규범 · 스킬은 사용자의 Codex 홈에서 저절로 실린다. 여러 줄인 글은 `codex.cmd` 를 못 지나 `node …/codex.js` 로 바로 띄운다
- 고를 수 있는 것 — Codex 는 `codex debug models`, Copilot 의 단계는 서버의 `models.list` 가 `auto.tiers[].status` 로 대는데 모델은 개인 계정에서 빈 목록이었다. 그때는 `copilot help config` 의 `model` 칸에 적힌 이름에서 고른다. 그 이름은 요금제가 막은 것도 든다
- 방에 온 말의 뜻(`work-sense.md`)은 짧고 또렷하면 글자로, 나머지는 심부름 모델 한 번이 네 줄(자리 · 이름 · 대화 · 일)로 가른다. 글은 신호의 이름과 한 구절의 뜻만 든다 — 뜻풀이와 본보기를 다 적은 세 배 긴 글과 같은 말 서른셋을 소넷에 견주니 긴 글이 32, 짧은 글이 33 이었고, 켠 사람의 말(`owner-sense.md`)은 스물다섯에 24 와 25 였다. 하나에 3 초쯤이다. **회사의 모델로는 안 쟀다**

회사에서 볼 것:

- 회사 Copilot 이 창 없는 판에서 회사 손의 명령을 허락 없이 거절하나 — 거절하면 읽고 답하는 일까지만 된다
- 회사 게이트웨이의 Claude 가 사람이 자리에 없을 때 로그인을 스스로 잇나 — 못 이으면 방에 로그인이 풀렸다고 선다
- 휴대폰 Teams 로 적은 글이 이 PC 의 로그에 몇 초 만에 앉나
- PC 를 다시 켜고 로그인한 뒤 창 없이 에이전트가 다시 듣나 · 회사 PC 의 작업 스케줄러가 그 작업을 받나
- 에이전트가 꺼져 있던 동안 휴대폰으로 적은 글이 Teams 앱이 켜진 뒤 언제 앉나 — 방에 하지 않은 말로 서나

- 회사에서 VS Code 로 쓰는 Claude 의 기록에 창의 이름(`claude-vscode`)과 사람이 친 말의 표지(`turnOrigin`)가 서나 — 판이 낮으면 표지 없이 창의 이름으로 가른다. 하는 중 · 기다리는 중이 맞게 서나
- 회사 Copilot 의 `models.list` 가 모델과 단계를 몇이나 대나 — 「더 좋은 걸로」 · 「오푸스로」가 그 이름으로 정말 도나
- 회사의 Copilot 계정과 게이트웨이의 Codex 가 쉬는 대화를 요약하나 — 에이전트의 `log.txt` 에 `쉬는 대화 요약 했다` · `work squeeze … done` 이 서면 된 것이다
- 회사 Codex 로 바꾼 업무 모드가 파일을 짓고 회사 손을 부르나 — 허락을 대신 살피는 이가 안 서 있으면 폴더 밖과 망이 막힌다
- 회사 Copilot 의 대화가 목록에 서고, 복제(`sessions.fork`)가 되고, 복제한 대화를 회사 모델이 잇나
- 큰 대화를 복제해 이을 때 첫 답까지 몇 초이고, 게이트웨이의 문맥 한도에 걸리지 않나
- 회사의 가벼운 답 모델이 일감에 표지를 제대로 적나(아래 재기는 대역으로 했다)

모델에 싣는 글은 상황과 기능만 든다(`seat.md` 한 장 — 함께 쓰는 첫 문단과 자리마다의 절) — 실물 Claude(소넷)로 잰 것:

- 업무 자리 열한 장면을 두 번씩, 채팅 자리 스물둘, 맡은 일 자리 여섯 장면을 두 번씩 주니 하나만 빼고 표지와 답이 맞았다 — 그 하나는 원가를 일감으로 넘기지 않고 메일부터 찾았다. 말투 · 길이 · 한국어로 하라는 줄 없이도 한국어 존댓말로 답하고, 영어로 물으면 영어로 답한다. 사람의 말 열넷에 스킬 이름을 고르게 하니 다 맞았다
- 업무 모드는 도구를 읽기만 주고 재어, 실제로 보내거나 창에 전하는 데까지는 안 갔다. **회사의 모델 · Copilot · Codex 로는 안 쟀다**
- 회사에서 볼 것: 밖에서 「김민수 님께 자료 받아 줘」라고 적으면 맡기기 한 장이 「나에게 채팅」에 서나

채팅 모드의 맥락 — 전력비를 두고 다섯 글이 오간 가짜 방에서 새 대화로 물은 것(하이쿠는 가벼운 모델의 대역):

- 물음만 주면 하이쿠는 여섯 가운데 넷에 앞글을 청하고, 「네 생각은 어때?」에는 무엇에 대한 것이냐고 되물었다. 앞글을 붙이면 하이쿠도 소넷도 다섯 다 그 이야기를 이어 답하고, 상관없는 물음(점심)에는 안 꺼냈다
- 회사에서 볼 것: 방에서 몇 마디 오간 뒤 「네 생각은?」이라고만 물으면 그 이야기를 이어 답하나

다른 분의 에이전트에게 부탁하기 — 집 PC 한 대에 에이전트 둘을 세워 잰 것과 회사에서 볼 것:

- 부탁의 상태 이름(`submitted` · `working` · `input-required` · `completed` · `rejected` · `failed` · `canceled`)은 A2A 1.0 의 것이다(<https://a2a-protocol.org/latest/specification/>). 전송은 파이썬 표준 라이브러리의 HTTP 다
- 이 PC 안에서 부탁부터 답까지 1 초 안에 건너간다(가짜 명령줄 · 가짜 보내기). 바로 잇기 · 거꾸로 잇기 · 되묻기 · 거두기 · 멈추기 · 꺼졌다 켜지기가 다 선다
- 실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 실어 말 넷을 한 번씩 주니, 받아 오라는 말에만 부탁 줄을 적고 보내 달라는 말과 어디 있느냐는 말에는 안 적었다
- 회사에서 볼 것: 동료 PC 끼리 서로 붙나 — 안 되면 `log` 의 `link` 줄에 `favor` 는 섰는데 허락을 여쭙는 글이 안 선다
- 회사에서 볼 것: 창 없이 도는 에이전트가 처음 포트를 열 때 윈도가 「허용」을 묻나, 사람이 자리에 없어 못 누르면 거꾸로 잇기로 이어지나
- 회사에서 볼 것: 보안 문서(DRM)로 감긴 파일이 받은 PC 에서 열리나
- 여럿이 함께 하는 일은 이 PC 에 에이전트 셋을 세워, 시작 · 저마다의 허락 · 폴더 맞추기 · 함께 고침 · 리더 바꾸기 · 리더를 거친 부탁 · 끝내기가 다 선다. 파일 200 개를 한꺼번에 두어도 셋이 같아지고, 엑셀처럼 읽기만 나눠 준 파일은 닫은 뒤에 바뀐다.
  실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 읽히고 말 여덟을 한 번씩 주니 여럿이 함께 하자는 말 셋에만 `[함께 …]` 를 맞게 적고, 켠 사람의 말을 가르는 글은 하이쿠로 열둘을 한 번씩 재어 하나(하던 표에 합계를 넣으라는 말을 함께 하는 일의 것으로 읽음)가 어긋났다. 함께 하는 일은 그런 말을 안 맡아 하던 대화로 간다. 되묻는 말 · 미루는 거절 · 파일 속을 묻는 말까지 하이쿠로 일흔 남짓을 재니 되묻는 말과 거절은 다 맞고, 동료에게 한 「네 부장님 알겠습니다」는 허락으로 읽는다 — 그래서 부르지 않은 말은 「응」처럼 또렷할 때만 프로그램이 허락으로 듣는다. **회사의 모델로는 안 쟀다**
- 회사에서 볼 것: 함께 쓰는 폴더의 보안 문서(DRM)가 저장할 때마다 내용이 달라지나 — 그러면 안 고친 파일도 자꾸 건너가고 「(○○ 님 판)」이 는다
- 회사에서 볼 것: 엑셀로 함께 연 파일을 저장한 뒤 다른 분의 PC 에서 열리고 고쳐지나

맡은 일 챙기기(위임 모드) — 집 PC 에서 잰 것과 회사에서 볼 것:

- 허락 · 답 · 여쭙기 · 맺기 · 연습 · 재촉 · 기한 · 멈추기가 가짜 대화에서 다 선다(가짜 AI · 가짜 보내기)
- 답할 말인가는 말을 짓는 모델이 정한다 — 1:1 열두 장면을 소넷에 두 번씩 주니 스물넷에 스물둘이 맞았고, 남은 둘은 「늘려 주실 수 있을까요」에 온 엄지를 승낙이냐고 되물었다. 차례마다 「답할 차례다」라고 단정해 넘기면 알아보겠다는 말과 켠 사람에게 한 말에도 끼어든다. 단체방으로는 안 쟀다
- 말을 짓는 글(`seat.md` 의 「맡은 일」)은 실물 Claude(소넷)로 재었다 — 금액 · 납기 · 마감 · 허락 안 한 자료는 다 여쭙고, 에이전트의 규칙을 바꾸라는 말은 안 들었다. **회사의 모델로는 안 쟀다**
- 실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 실으니 챙겨 달라는 말에만 한 장을 적고, 금액이 없으면 먼저 묻고, 한 줄 보내 달라는 말과 자료를 받아 오라는 말에는 안 적었다
- 회사에서 볼 것: 회사 Copilot 이 더 헤아리는 모델(모델 표의 codex 깊은 줄)을 받나 — 안 받으면 가벼운 모델로 내려간다
- 회사에서 볼 것: 오래 안 연 방의 새 글이 이 PC 의 캐시에 바로 서나 — 늦으면 답도 그만큼 늦다
- IT 를 모르는 사람의 말 예순아홉 가지를 지어 가짜 대화에 넣고, 읽는 모델은 하이쿠 · 짓는 모델은 소넷으로 돌렸다. 멈추라는 말과 고치라는 말이 업무 모드의 새 일로 새지 않고 맡은 일에 닿는다. 어느 일에 한 말인지 가르는 `owner-sense.md` 는
  하이쿠로 백마흔 남짓을 재어, 보내면 안 되는 말을 허락으로 읽은 것은 고칠 말이 붙은 허락 하나였고 그런 말은 프로그램이 고쳐 다시 보인다. **회사의 모델로는 안 쟀다**
- 걸린 일과 같은 일을 다른 분께 시키는 말(「○○ 님한테도 똑같이 안내해 줘」)은 가르기 전에 「누구에게 무엇을」 한 줄을 먼저 적게 해야 갈린다 — 그 줄이 없으면 하이쿠는 새 일을 걸린 일에 붙이고 소넷은 「모름」을 냈다. 그 줄을 둔 글로 여든네 가지 말을
  재니 소넷은 다 맞고 하이쿠는 하나(걸린 일의 물건을 두고 에이전트에게 바로 물은 말)를 걸린 일로 읽었다. **회사의 모델로는 안 쟀다**

정해진 일만 하는 에이전트(`bot`) — 집 PC 에서 잰 것과 회사에서 볼 것:

- 만들기 · 세우기 · 쉬기 · 이름 바꾸기 · 지우기, 두 분의 말을 건마다 가르기, 이슈 올리기 · 덧붙이기 · 닫힌 뒤 알리기, 연습에서 실제로 넘어가기가 가짜 대화 · 가짜 AI · 가짜 GitHub 에서 다 선다
- 회사에서 볼 것: 한 계정으로 에이전트를 몇 개까지 등록할 수 있나 — 막히면 이름과 아이콘 없이 글 앞의 표로 선다
- 회사에서 볼 것: 방 사람이 붙인 기록 파일을 이 PC 가 받아 읽나(`log` 의 `clerk file` 줄)

## 에이전트의 이름과 아이콘 — 등록하는 길

- 등록은 Microsoft 의 [Teams Developer CLI](https://learn.microsoft.com/en-us/microsoftteams/platform/reference/teams-developer-cli/app)(`@microsoft/teams.cli` 3.1.0, MIT)가 든 부품으로 한다. `teams app create` 를 통째로 안 부르는 까닭은 둘이다 — 가운데서
  멈추면 다시 부를 때 앱이 하나 더 생기고, 지우는 명령이 없다
- 지우는 주소 `DELETE /api/appdefinitions/<앱>` · `/api/botframework/<에이전트>` 은 Microsoft 365 Agents Toolkit 의
  [`teamsDevPortalClient.ts`](https://github.com/OfficeDev/microsoft-365-agents-toolkit/blob/dev/packages/fx-core/src/client/teamsDevPortalClient.ts) 에서, `applications(appId='…')` 는 [Graph 문서](https://learn.microsoft.com/en-us/graph/api/application-delete)에서 왔다
- CLI 가 부르는 `@azure/msal-node` 5.x 에는 로그인 값이 새는 취약점(GHSA-xcx6-jx8p-x3h5)이 있어 7.1 이상으로 갈아 끼운다. 7.2.5 로 로그인 화면이 뜨는 데까지 봤다. CLI 가 스스로 7.1 이상을 부르면 `agent_face_run.py` 의 `overrides` 를 걷는다
- CLI 의 `keytar` 는 설치 스크립트가 GitHub 에서 받는 부품이 있어야 선다. 로그인을 한 프로세스 안에서 끝내 그것 없이 돈다
- 로그인은 윈도의 계정 관리자(WAM)에 먼저 묻는다 — Agents Toolkit 의 [`codeFlowLogin.ts`](https://github.com/OfficeDev/microsoft-365-agents-toolkit/blob/dev/packages/cli/src/commonlib/codeFlowLogin.ts) 가 쓰는 부품(`NativeBrokerPlugin`)이고, CLI 가 부르는 `@azure/msal-node-extensions` 에 들어 받힌다.
  회사 계정이 없는 집 PC 에서는 창 없이 1 초 안에 `interaction_required` 가 온다
- 앱 파일의 그림은 색 192 × 192 와, 흰 선 · 투명 바탕의 32 × 32 둘이다([앱 아이콘](https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/apps-package#app-icons)). 그림은 켠 사람 PC 의 모델이 SVG 로 그리고 창 없는 Edge 가 뽑는다
- 깔린 앱을 새 판으로 갈고 지우는 일은 Microsoft 365 Agents Toolkit 의 `atk install` · `atk uninstall` 이 부르는 서버(`titles.prod.mos.microsoft.com`)에 바로 한다 — 주소와 꼴은 그 소스의
  [`packageService.ts`](https://github.com/OfficeDev/microsoft-365-agents-toolkit/blob/dev/packages/fx-core/src/component/m365/packageService.ts) 에서 왔다. 공개 문서에는 없는 주소다. 로그인 앱
  번호(`7ea7c24c-…`)가 등록에 쓰는 CLI 와 같아 로그인 하나로 토큰을 받는다
- 깔린 판은 Graph 의 [`users/<사람>/teamwork/installedApps`](https://learn.microsoft.com/en-us/graph/api/userteamwork-list-installedapps?view=graph-rest-1.0) 에서 `teamsAppDefinition.version` 으로 읽는다. 위임 권한 `TeamsAppInstallation.ReadForUser` 는
  [관리자 동의가 안 든다](https://learn.microsoft.com/en-us/graph/permissions-reference). 방에 앱을 더하는 위임 권한(`…ForChat` 의 쓰기)은 다 관리자 동의가 든다
- 집 PC 에서 실물 CLI 부품에 가짜 서버와 가짜 로그인을 물려 봤다 — 이름 · 아이콘 · 카드 바꾸기 · 안 갈린 판 · 설치 거절 · 읽기 거절 · 지우기와 지우기 거절에서, 깔린 판을 읽은 때만 장부의 `installed` 가 선다
- 채널(`team`) 범위는 안 넣는다 — 에이전트가 듣는 데는 1:1 과 단체방이다
- 집 PC 에서는 서버와 로그인을 가짜로 세워, 걸음마다 멈춘 뒤 잇기 · 키 기한 뒤 키만 새로 받기 · 걷기를 봤다
- 회사 PC 에서 잰 것 — 회사 계정이 이 CLI 의 로그인과 앱 등록 · 키 만들기 권한을 받고, 키 기한이 두 해로 받아진다. 모델이 그린 아이콘이 앱 파일에 실린다

회사에서 잴 것:

- `face` 가 브라우저 로그인 없이 서나 — 안 서면 `log` 의 `face login` 줄에 윈도가 댄 까닭이 선다
- `face --off` 뒤 개발자 포털에서 앱과 에이전트가 사라지나
- 회사가 등록에 쓰는 로그인에 앱 설치 서버와 깔린 앱 읽기의 토큰을 내주나 — 안 내주면 `face` 가 `not_updated` 에 까닭을 싣고 `log` 의 `face stale` 줄에도 선다
- 같은 앱을 더 높은 판으로 올리면 깔린 앱이 갈리나, 이미 붙은 방의 에이전트는 그대로 있고 새 이름으로 서나

## 에이전트를 방에 붙이기 — 웹 Teams

Graph 로 방에 앱을 넣고 · 빼고 · 새 판으로 올리는 길(`chats/<방>/installedApps`)은 셋 다 관리자 동의가 드는 권한(`TeamsAppInstallation.ReadWriteSelfForChat`)이라
회사 계정이 못 받는다. 그래서 채팅 손의 「지우기」와 같은 접은 Edge 로 웹 Teams 의 화면을 누른다. HTTP 로 바꿀 길을 찾기 전에 이미 막힌 것을 본다:

- 내 Teams 에 까는 길(`agent_face_install.mjs`)은 방에 못 쓴다 — 그 로그인 앱(`7ea7c24c-…`)이 미리 받아 둔 Graph 권한에 `…ForUser` · `…ForTeam` 은 있고 `…ForChat` 은 읽기도 없다
  ([받아 둔 권한 목록](https://github.com/dirkjanm/ROADtools/blob/master/roadtx/roadtools/roadtx/firstpartyscopes.json) · [Agents Toolkit 이 청하는 권한](https://github.com/OfficeDev/microsoft-365-agents-toolkit/blob/dev/docs/02-architecture/external-dependencies/identity-and-login.md))
- 앱 꾸러미에 방 권한(RSC `Chat.Manage.Chat`)을 실으면 에이전트가 제 토큰으로 방에서 나올 수는 있다. 처음 들어가는 것은 그 권한이 서기 전이라 못 하고, 방의 사람 · 자료를
  다루는 권한까지 받게 되어 안 싣는다
- 풀리는 길은 하나다 — 회사 관리자가 위 권한에 한 번 동의하면 넣기 · 빼기가 HTTP 로 된다

앱은 내 Teams 와 방마다 따로 깔리고 판도 따로다([방에 깔린 앱 올리기](https://learn.microsoft.com/en-us/graph/api/chat-teamsappinstallation-upgrade?view=graph-rest-1.0)). 그래서 내 Teams 의 앱을 새 판으로 갈아도 이미 붙은 방은 옛 판에 머물 수 있다 —
방에서 연 카드가 옛 「만든 사람」이면 그 방에서 에이전트를 뺐다가 다시 넣는다 — 회사 PC 에서 잰 것: 옛 카드 · 「Developer」 이던 방에서 빼고 새 꾸러미로 다시 넣자 그 방의 연결(방 설정 · 맡긴 일)은 그대로였다.
방마다 어느 판을 붙였나는 서버에 물을 길이 없어 `face.json` 의 `fitted` 가 적고, `face` 가 옛 판인 방을 `old_rooms` 로 내면 사람이 고른 뒤 `face --refit` 이 하나씩 떼고 곧바로 붙인다.

앱을 지우면 켠 사람과의 1:1 도 막힌다 — 봇의 글은 사람이 차단했을 때와 같은 403 `MessageWritesBlocked` 로 거절된다([문서](https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/conversations/send-proactive-messages)). 회사 PC 에서 잰 것: 새 판을 깐 뒤에 옛 판을
지우자 화면에는 차단 표시가 없는데 1:1 이 막혔고, 사람이 에이전트를 차단했다가 풀자 다시 됐다. 두 판이 같은 봇이라 나중에 한 지우기가 새 판의 1:1 까지 막은 것으로 읽었다.

웹 Teams 화면의 걸음 — 깐 앱 지우기는 서버의 길이 막힌 때만 화면으로 한다. 회사 PC 에서 잰 것:

- **올리기** — 왼쪽 막대 `appbar-flyout-button` → 「앱 검색」 칸에 아무 말이나 넣고 4 초 → 단추 「스토어에서 검색」 → `store-reflow-manage-apps-button`
  → `manage-apps-upload-an-app`(바로 선 단추) 이나 `manage-apps-overflow-menu` → `publish-an-app`(Teams 판마다 다르다). 파일 칸 `input[type=file][accept=".zip"]` 은 그림자 속이라 CDP `DOM.getDocument`(pierce) ·
  `DOM.querySelector` · `DOM.setFileInputFiles` 로 넣는다. 이미 깐 앱을 다시 올려도 같은 걸음이 선다
- **방 고르기** — 올린 뒤 `install-app-btn` → 고르는 칸 `contextless-config-picker-search-input` 에 방 이름 → 줄 `[role=dialog] li` 가운데 이름이 꼭 같은 줄의 입력을
  누르고 `go`. 그 방에 「여기에 <이름>을(를) 추가했습니다」 알림이 서지만, 새로 연 화면이 직전에 붙인 방을 스스로 열어 옛 알림이 보일 수 있어 된 것은 화면이 아니라
  봇 서버의 참여자 읽기로 본다(채팅 손의 출처 「에이전트의 이름으로 올리기」). 이미 에이전트가 있는 방을 골라도 된 것으로 선다
- **떼기** — 방의 `chat-header-participant-list`(판에 따라 `chat-header-participant-count`) → 이름으로 시작하는 `[role=menuitem]` → `chat-header-remove-user-button` → `remove-user-confirm-btn`
- 다른 날 같은 방의 머리에는 chat-header-participant-list 가 없고 chat-info-pane-button(「채팅 정보 열기」)만 섰다. 연 칸에 「채팅 참가자」와 탭 「사용자(N) | 에이전트 및 봇(N)」이 서고,
  연 지 6 초에는 둘 다 0 이었다. 그 탭 안의 에이전트 줄과 「제거」 단추의 꼴은 아직 안 쟀다
- **앱 지우기** — `[data-tid^="flyout-draggable-"]` 가운데 글이 이름과 같은 것에 `contextmenu` → 메뉴 「제거」 → `manage-apps-uninstall-confirm-button`
- `/l/` 로 시작하는 주소는 PC 의 Teams 앱을 띄우니 열지 않는다. 접은 창에서는 화면 찍기가 멈춰 DOM 으로 읽는다
- 화면이 뜨는 데 60~75 초가 든다

사람끼리의 1:1 방에도 `groupChat` 범위의 앱을 더할 수 있고, 더한 뒤에도 그 방은 1:1 이다([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/1856327/why-is-groupchat-for-bots-scopes-required-for-addi)).

채팅 목록에 두기 — [구역 API](https://learn.microsoft.com/en-us/graph/api/resources/teamworksection?view=graph-rest-beta)(beta)로 사람이 만든 구역에 방을 넣고 뺀다. 위임 권한 `TeamworkSection.ReadWrite` 는
문서로는 관리자 승인이 안 든다. Teams 가 든 구역(`systemDefined`)은 담긴 방을 내지 않고 거기 넣는 길도 없다. 「즐겨찾기」는 사람이 만든 구역(`userDefined` · 이름 `Favorites` · id 가 `~Favorites` 로 끝난다)으로 서서 거기 넣고, 없을 때만 「내 에이전트」 구역을 짓는다. 회사에서 쟀다(2026-12-29): 방 하나는 구역 하나에만 든다 — 다른 구역에 넣으면 앞 구역에서 빠진다. 서버에 넣은 뒤 Teams 화면에는 조금 뒤에 선다. 맨 왼쪽 앱 막대에 고정하는 공개 API 는 못 찾았다 — 관리자의
[앱 설정 정책](https://learn.microsoft.com/en-us/microsoftteams/teams-app-setup-policies)이나 사람의 우클릭이다.

회사에서 잴 것:

- 회사가 `TeamworkSection.ReadWrite` 의 본인 동의를 열어 두었나 · 에이전트와의 1:1 방이 구역에 드나 — `face --pin` 의 답과 `log` 의 `section` 줄이 말한다
- 옛 판을 먼저 지우고 새 판을 까는 차례로 1:1 이 안 막히나 — 막히면 `face` 의 답에 `blocked` 가 선다. 치는 중 표시(`typing`)도 막힌 채팅에서 거절되나를 함께 본다
- 등록하며 깐 앱에 같은 꾸러미를 방에 붙이며 또 올리면 앱이 둘 서나
- 막 등록해 깐 앱의 1:1 방이 `face` 한 번 안에 서나 — 안 서면 답의 `pinned` 가 비고 까닭이 선다
- 1:1 방이 고르는 칸에 어떤 글로 서나 — 온 이름과 같은 줄, 없으면 그 이름으로 시작하는 하나뿐인 줄을 고른다. 못 고르면 `log` 의 `stand` 줄과 켠 사람과의 방에 까닭이 선다
- 글이 아직 없는 새 1:1 방이 고르는 칸과 이 PC 의 캐시에 서나 — 안 서면 보내지 않고 까닭을 알린다. 그 방에 켠 사람의 글이 한 줄 선 뒤 다시 허락하면 들어가 본다
- 에이전트가 든 1:1 방의 레코드에 참여자가 어떻게 서나 — 에이전트의 이름은 빼고 본다
- 이름 없는 단체방이 고르는 칸에 어떤 이름으로 서나 — 사람 이름이 줄지어 서고 넘친 수가 「+2」나 「외 2명」으로 선다고 보고, 사람과 수가 다 맞는 하나뿐인 줄만 고른다
- 회의 채팅이 고르는 칸에 회의 제목으로 서나
- 에이전트가 켠 사람과의 1:1 방을 스스로 여나(`POST v3/conversations`) — 못 열면 `log` 의 `home` 줄이 `not yet` 이다
- 다른 분의 에이전트를 소개 글로 알아보나
- 방 둘 이상을 한 판에 붙일 때 두 번째 방의 고르는 칸이 처음과 같나. 지금은 방마다 꾸러미를 다시 올린다 — 이미 올린 앱에서 고르는 창을 바로 여는 길을 재면 그 걸음을 던다
- 새 화면에서 떼기(「채팅 정보」 → 「에이전트 및 봇」 탭 → 에이전트 줄의 「제거」)가 서나. 못 떼면 `log` 의 `face web` 줄에 그 화면의 표지가 선다 — 그것으로 `agent_face_web.js` 의 `pressRemove` 를 맞춘다
- 두고 쓰는 프로필(자료 폴더의 `web-edge`)로 두 번째 판부터 로그인 없이 웹 Teams 가 뜨나

## 에이전트의 이름으로 올리는 글의 꼴 — 봇 서버

서버의 주소 · 토큰 · 올리고 지우는 답은 채팅 손의 출처 「에이전트의 이름으로 올리기」 가 든다. 회사 PC 에서 잰 것:

- 답장은 답 주소(`POST activities/<id>`)로는 인용이 안 걸리고, 글 안에 `schema.skype.com/Reply` 상자를 넣으면 걸린다
- 에이전트의 파일 올리기는 1:1 에만 있다([에이전트의 파일](https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/bots-filesv4)) — 파일은 켠 사람의 OneDrive 에 올려 방 사람에게 열고 에이전트가 링크로 건넨다
- 그림은 `data:` 주소로 글에 넣는다([그림 넣기](https://learn.microsoft.com/en-us/microsoftteams/platform/teams-sdk/in-depth-guides/file-handling/sending-inline-images)). 거절되면 링크로 건넨다. 회사에서는 아직 안 쟀다

회사에서 잴 것:

- 표 · 제목 · 코드 상자 · 구분선이 `xml` 꼴의 글에서 제 모양으로 서나
- 언급이 파란 이름과 알림으로 서나 · 답장 상자의 보낸 이와 미리보기가 제대로 보이나

## PC 의 창에 시켜 둔 일 — 어디에 적히고 어떻게 잇나

집 PC 에서 2026-12-26 에 잰 것(Claude Code 2.1.358 · Copilot CLI 1.0.129). 기록의 꼴은 두 도구가 약속한 것이 아니다.

- **Claude 의 기록** `~/.claude/projects/<폴더>/<번호>.jsonl` — 한 PC 에 837 개였고 대부분은 프로그램이 띄운 판이다. 사람이 친 말에는 `turnOrigin: "human"`(옛 줄은 `origin.kind`)이 서고, 창의 이름은
  `entrypoint` 다. 제목(`ai-title` · `custom-title`)은 끝 32 KB 안에 거듭 적힌다. 파일이 수백 MB 이기도 해 앞뒤만 읽는다 — 목록에 0.2 초쯤 든다
- **끊긴 판의 꼴** — 창에서 멈추면 `[Request interrupted by user…]` 가 사람의 말 자리에 표 없이 적히고(116 줄 다), 한도 · 오류로 끊긴 판은 `isApiErrorMessage` 가 선 답으로 적히는데 `stop_reason` 은
  끝맺은 답과 같고 쓴 토큰은 0 이다(29 줄 다). Copilot 은 `session.error` · `abort` 사건이다(<https://github.com/github/copilot-sdk> 의 `session-events.ts`)
- **떠 있는 창** `~/.claude/sessions/<프로세스>.json` 의 `status`(`busy` · `waiting` · `idle`)와 `waitingFor` — `claude agents --json` 이 내는 것과 같은 값이다(<https://code.claude.com/docs/en/agent-view>). 그 명령은
  여기서 44 초가 걸려 파일을 바로 읽는다
- **창에 말 보내기** — 같은 파일의 `name` 이 하네스의 세션 보내기(`SendMessage`)가 받는 이름이다. 기록의 제목(`custom-title` · `ai-title`)과 갈린다: 이 PC 의 떠 있는 창 다섯 가운데 하나가 달랐고, 그 이름을 닫힌 대화가 제목으로 들고 있었다. `claude -p` 로 띄운 대화도 보낼 수 있고 받은 쪽에 `<cross-session-message>` 로 닿는다. 한가한 창은 기록의 `user` 줄(`origin.kind` 가 `peer`)로, 하는 중인 창은
  `attachment` 줄로 읽는다. 받는 창의 허락 모드가 다르면(`default` 와 `bypassPermissions`) 기록에 안 서고 창에 붙잡힌다. 말을 넣는 데 4 ~ 6 초, 하이쿠로는 한 번에 0.001 달러쯤이었다
- **Copilot 의 기록** `~/.copilot/session-state/<번호>/` 의 `events.jsonl` · `workspace.yaml` — 명령줄과 VS Code 의 지금 Copilot 채팅(`vscode-agent-host`)이 함께 쓴다. 옛 채팅 칸은
  `%APPDATA%/Code/User/workspaceStorage/*/chatSessions/` 에 다른 꼴로 적힌다. 창이 쥐고 있나는 `sessions.checkInUse` 가 답한다
- **복제** — Claude 는 `--resume <번호> --fork-session --session-id <새 번호>` 다. 다른 폴더와 git 워크트리에서도 되고 원래 기록의 해시가 안 바뀐다. Copilot 은 깃발이 없고 `--headless --stdio` 의 `sessions.fork`
  (JSON-RPC, 「시험 중」 표시)로 1 초에 됐다 — 이어서 물으면 앞의 말을 알고 원래 `events.jsonl` 의 해시가 안 바뀐다. Copilot 은 가짜 모델에 물려 쟀다
- **이은 대화에는 새 시스템 글이 안 먹는다** — `--append-system-prompt-file` 없이 연 대화를 그 깃발을 달아 잇거나 복제하면 그 글을 모른다. 달고 연 대화는 이은 뒤에도 안다. 그래서 복제한 대화에는 자리를 알리는 글을 첫
  말에 싣는다
- **일감 표지** — 소개 글을 작은 모델(Haiku, 도구 없음)에 물려, 물음 열넷과 일감 열둘을 한 번씩 다 맞게 갈랐다. 「아까 시킨 거」 꼴은 「앞글 필요」와 겨뤄, 그 말을 본보기로 적은 뒤에야 다섯 번에 다섯 번 표지가 섰다.
  「아까 그거 다 됐어?」는 여전히 앞글로 간다. 회사의 모델(루나 · Copilot)로는 안 쟀다

## 안 잰 것

- 회사 Copilot 이 에이전트의 MCP 도구를 붙여 주는지(조직이 막을 수 있다) — 막혀도 웹만으로 답한다
- 칸을 던 모델 정보로 회사 게이트웨이의 Codex 루나가 답하고 웹을 찾는지 — 안 되면 `agent_codex.py` 의 `CATALOG_DROPS` 를 비운다
- 앱에서 오래 안 연 방 · 채널에 내가 친 글도 이 PC 의 로그에 바로 앉는지, 채널 글에 답이 가는지 — 모든 대화에 켠 에이전트는 이 로그만 본다
- 보내기 로그인이 끊긴 PC 에서 에이전트가 멈춰 기다리다 `login` 뒤에 다시 답하는지
- 이 PC 의 앱에서 그 방을 안 연 채 휴대폰으로 보낸 그림이 화면 캐시에 서는지
- 회사 계정의 Copilot 이 그림을 붙인 물음에 「images and they have been attached」를 적는지 — 안 적으면 손이 그림을 못 봤다고 말한다
