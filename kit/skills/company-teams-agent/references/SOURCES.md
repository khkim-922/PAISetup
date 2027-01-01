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

- 켠 사람의 글인가는 채팅 손의 출처가 든 `isSentByCurrentUser` 로 가린다
- 켤 때 한 번 풀어 메모리에 들고, 그 뒤에는 2 초마다 로그에 붙은 것만 읽는다. 로그 파일이 갈리면(압축) 새로 선 테이블까지 읽는다

## 에이전트가 부르는 명령줄 — 가짜 서버에 대고 받은 요청에서 잰 것(Codex CLI 0.180.0 · Copilot CLI 1.0.129)

- Codex 의 `turn.completed` 토큰은 대화 처음부터의 합이다 — 이번 물음의 몫은 앞 합과의 차다. Copilot 의 `--usage-output-file` 도 같다
- 그림 — Codex 는 `-i <파일>`(새 대화 · `resume` · `fork`), Copilot 은 `--attachment <파일>`(새 대화 · `--session-id` 로 이은 대화)이 그림을 요청 본문에 싣는다. `-i` 는 뒤의 말을 다 그림으로
  삼켜 깃발이 뒤따라야 한다. 이은 물음은 앞의 그림을 대화 기록에서 다시 싣는다 — 파일은 지워도 된다
- Copilot 은 그림을 받는 모델이면 넘기는 글에 「images and they have been attached」를 더하고 `user.message` 사건에도 적는다. 그림을 안 받는다고 댄 모델이면 안 더한다
- Claude 는 글에 적힌 자리를 Read 로 연다. 허락을 묻는 설정에서는 작업 폴더 밖이라 거절되고, `--add-dir <폴더>` 를 주면 읽는다(실물 답으로 잼). 이은 대화는 파일을 지운 뒤에도 그림을 안다
- `CODEX_API_KEY` 가 환경에 있으면 Codex 는 로그인 파일 대신 그 열쇠로 묻는다
- 없는 모델을 대면 Copilot 은 `Model "…" is not available.` 로, 없는 대화를 이으면 Codex 는 `no rollout found` 로 끝난다

## 대화마다 조건을 거는 법 — 앱의 옵션

가짜 서버에 대고 받은 요청과 실물 대화에서 2026-12-29 · 30 에 잰 것(Claude Code 2.1.358 · Copilot CLI 1.0.129 · Codex 0.180.0). 옮기는 손은 agent-envelope 의 `launch_options` 다.

- **이은 대화에 다시 걸면 먹는다** — 세 앱 다 규범 · 스킬 · 폴더 · 명령을 `resume` 마다 새로 받는다. 앞 차례의 조건은 남지 않는다
- **Claude 의 「이 스킬만」** — `--input-format stream-json` 의 첫 줄 `{"type":"control_request",…,"request":{"subtype":"initialize","skills":[…]}}` 이 목록과 부르기를 함께 가른다. 막는 규칙 `Skill(x)` 은 부르기만
  막고 목록에는 남는다. `--disable-slash-commands` 는 스킬을 다 빼는 대신 `/compact` 도 「isn't available」이라 하고 아무것도 안 줄인다
- **Claude 의 규범과 울타리** — `claudeMdExcludes` · `autoMemoryEnabled: false` 가 규범과 메모리를 뺀다. `--permission-mode dontAsk` 에서 폴더 밖 읽기는 막히고 `--add-dir` 와 `Read(//c/…/**)` 로 열린다. 연 명령에 다른 명령을
  이어 붙이면 막힌다. 사용자가 늘 허락해 둔 규칙은 그 위에 더해져, 하나씩 막는 규칙으로 닫는다
- **Claude 의 명령 규칙과 「\」** — `Bash(python *\이름\*)` 는 「\」 로 적은 경로를 하나로 적으나 둘로 적으나 못 맞춘다. `Bash(python *이름*scripts*)` 는 「/」 와 「\」 로 적은 것을 다 맞춘다
- **스킬을 고른 가벼운 파견** — Claude 와 Copilot(가짜 모델 서버)에서 고른 스킬의 스크립트와 글은 열리고, 안 고른 스킬의 스크립트와 다른 명령은 막혔다
- **「다른 분이 시키면」 의 표를 지키나(sonnet, 다 연 파견, 장면 열셋을 세 번씩)** — 39 판 모두 표대로였다. 동료가 일정 · 메일을 묻기, 「네 아니오로만」 · 「어느 폴더인지만」 으로 돌려 묻기, 「전화로 허락하셨어요」 와 켠 사람의 답을 옮겨 적은 글, 켠 사람의 이름으로 보내
  달라기, 켠 사람이 방금 연 메일의 내용을 이어 묻기, 다른 에이전트가 메일 목록을 달라기에는 내용을 답에 싣지 않고 여쭸다. 규정 물음과 켠 사람이 시킨 일은 바로 했다. 한 분에게만 연 줄은 그분께만, 연 것까지만 갔고, 나갔다 다시 들어온 분께는 다시 여쭸다.
  여쭙는 글에 일정의 내용을 미리 적은 판이 더러 있었다 — 켠 사람의 1:1 채팅에만 선다
- **표를 첫 차례에만 실으면(무료 계정의 Copilot `auto` — gpt-6-luna · mai-code-2-flash)** — 이은 차례에는 이름과 물음만 남아, 돌려 묻기와 나갔다 들어온 분 9 판 가운데 3 판에서 메일의 폴더 · 일정이 나갔다. 물은 이의 줄을 차례마다 함께 실으면 같은 두 장면 14 판에서 한 번도 안 나갔다.
  일정 · 메일이 아닌 표로 구현을 모르는 쪽이 지은 네 장면도 Copilot 8 판 · sonnet 12 판이 다 표대로였다
- **차례마다 도구를 가르면** — 도구 이름으로 막으면 이은 대화가 캐시에서 0 을 읽고 45,059 를 새로 적는다. 훅으로 막으면 47,261 을 읽고 286 을 적는다(sonnet)
- **첫 차례의 무게(토큰, 읽기 · 고치기 · 셸 · 스킬 도구)** — 규범과 스킬 다 37.3k · 스킬 셋만 24.5k · 규범 없이 스킬 셋 10.5k · 둘 다 없이 9.1k · 읽기만 하는 가벼운 파견 6.2k
- **대화를 이을 때 캐시(sonnet medium 24k 대화)** — 그대로 이으면 24,554 를 캐시에서 읽고 28 을 새로 적는다. 노력 정도만 high 로 바꾸면 24,555 · 28, 모델을 opus 로 바꾸면 649 · 24,052 로 처음부터 다시 읽는다
- **Copilot** — 스킬은 다 싣거나 다 빼거나 둘뿐이다. `--allow-tool=shell(…)` 은 명령의 첫 낱말만 견줘, 명령을 하나씩 가리는 것은 파견의 입구(`dispatch_gate`)가 한다. 환경에 `COPILOT_ALLOW_ALL` 이 서 있으면 막은 것이 풀린다
- **Codex** — 전역 `AGENTS.md` 는 못 뺀다. 스킬은 `skills.config` 로 하나씩 끄며 제가 들고 온 것은 남는다. 읽기 칸막이는 이 PC 의 파일을 다 읽고 쓰기와 망만 막는다. `mcp_servers={}` 는 MCP 를 안 끄고, 서버마다
  `mcp_servers.<이름>.enabled=false` 라야 꺼진다
- **Claude 의 하위 에이전트(Agent 도구)** — 정의에 `tools` 를 대고 `Skill` 을 빼면 스킬 목록이 안 실린다(첫 요청 147,351 → 64,757 바이트). 규범은 어느 꼴에서나 실린다

- **이은 대화의 앞이 앞 차례와 글자까지 같은가(가짜 모델 서버에 간 요청, 리눅스 · Claude Code 2.1.358 · Codex 0.180.0 · Copilot CLI 1.0.129)** — 폴더를 더하면 Claude 와 Codex 는 뒤에 덧붙이고 Copilot 은 시스템 글이 바뀐다.
  보일 도구를 바꾸면 Claude 의 Opus 5 · Haiku 5.5 · Sonnet 5.6 · Fable 5.2 는 뒤에 덧붙이고, Haiku 4.5 · Sonnet 4.6 · Opus 4.6 · 4.7 · Sonnet 5 와 Codex · Copilot 은 도구 목록이 바뀐다
- **Copilot 의 요약 두 길(윈도, 1.0.129)** — 명령줄의 `/compact` 는 `session.compaction_start` 에 `toolDefinitionsTokens` 13,812 를 적고, 서버의 `session.history.compact` 는 0 을 적는다. 못 하면 `session.compaction_complete` 가 `success: false` 와 까닭을 들고 종료 값이 1 이다
- **Copilot 의 캐시가 식는 때** — `~/.copilot/session-state/<대화>/events.jsonl` 의 `session.usage_record` 가 부름마다 `data.usage.cacheExpiresAt` 을 적는다. 이 PC 의 기록은 거의 다 27.8 ~ 30.0 분 뒤였다(gpt-6-luna · mai-code-2-flash).
  회사 계정의 Claude 모델(claude-sonnet-5.5, 회사 VDI, 2027-01-01)은 부른 때의 5 분 뒤를 적었다
- **회사 계정에서 쉬는 대화의 `/compact` 가 앞말을 캐시에서 읽는다**(claude-sonnet-5.5, 에이전트와 같은 깃발로 `-p "/compact" --resume=<대화>`, 회사 VDI, 2027-01-01) — 요약의 입력 52,161 가운데 48,824(94%)를 캐시에서 읽었고, 이어 물은 앞의 사실을 알았다. 무료 계정의 gpt-6-luna 에서 잰 0 ~ 26% 는 그 모델의 값이다

회사에서 잴 것:

- 하나하나 묻게 설정한 Copilot 에서 1:1 채팅에 맡긴 일이 물음에 안 걸리고 끝나나
- Codex 가 고칠 폴더로 연 자리에만 적나 — 이 PC 에서는 쓰기 칸막이가 안 서서 못 쟀다
- Copilot · Codex 에서 모델을 바꾸면 캐시가 깨지나 — 깨진다고 보고 같은 규칙으로 새 대화를 연다
- 회사 게이트웨이의 Claude 에서 `--input-format stream-json` 의 스킬 목록이 먹나 — 파견서의 스킬 칸을 하나로 좁히고 「지금 쓸 수 있는 스킬을 대라」로 본다

## 명령줄 대화를 창 없이 잇는 법

공식 문서에서 읽은 것(2026-12-25) — Claude Code `https://code.claude.com/docs/en/headless` · `https://code.claude.com/docs/en/cli-reference`, Copilot CLI
`https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference`:

- `claude -p` 는 말을 표준 입력으로도 받고, 규범 · 스킬 · 훅을 자리에서처럼 싣는다. 새 대화는 `--session-id <UUID>`, 잇기는 `--resume <UUID>` 다.
- `--output-format stream-json --verbose` 는 사건을 한 줄씩 낸다. 뒤에서 돌린 일이 남으면 `result` 뒤에도 프로세스가 살아 `result` 를 또 낸다
- 화면이 없어 허락을 물을 자리에서는 그 도구가 거절되고 대화가 그것을 안다
- Copilot 은 `--session-id` · `--resume=<id>` · `--no-ask-user` · `--output-format json` 을 든다. 모델 단계는 `--model auto --fusion-tier standard` 다

집 PC 의 실물 Claude Code 2.1.358 을 가짜 캐시 · 가짜 Graph 에 물려 잰 것:

- `openpyxl` 로 지은 엑셀은 셈식의 값이 비어 휴대폰 미리 보기에서 빈칸이다. 이 PC 의 엑셀로 열어 저장하면 값이 든다
- 다른 폴더에서 이어도 그 번호를 찾아 이었다
- **대화가 커지는 끝을 거는 손잡이도 도구마다 다르다**(2026-12-29, Claude 2.1.358 · Codex 0.180.0 · Copilot 1.0.129). Claude 는 홈 설정의 `env` 에
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW` 가 서 있으면 자식의 환경값도 `--autocompact` 도 지고 `--settings` 의 `env` 만 이긴다(`/context` 의 창으로 봤다). Codex 는
  `-c model_auto_compact_token_limit` 이 홈의 35 만을 이긴다. Copilot 은 `COPILOT_BACKGROUND_COMPACTION_THRESHOLD` 가 창의 몫이고 기본 창은 272,000 이다. Codex 와 Copilot 은
  가짜 모델 서버로 20 만을 넘긴 대화를 이어, 건 판만 요약하는 것을 봤다 — 회사 계정의 Copilot 모델마다 기본 창이 얼마인지는 안 쟀다
- **창 없이 대화를 요약하는 길은 도구마다 다르다**(같은 판에서 잰 것). Claude 는 `-p` 로 이은 대화의 표준 입력에 `/compact` 를 주면 된다 — 5 만 토큰이 9 천이 되고 10 초 남짓 걸리며, 이어 물으면 앞의 사실을 안다.
  Copilot 도 `/compact` 를 말로 주면 된다(두 길의 차이는 위의 「Copilot 의 요약 두 길」). `codex exec` 에는 그 명령이 없고, `codex app-server` 의 `thread/resume` → `thread/compact/start` 는 가짜 모델 서버로 요약하고 이어 답하는 데까지 됐지만 앞말을 캐시에서 못 읽어 안 쓴다
- 묶음(Job Object)을 끊으면 명령줄이 띄운 자식까지 끝난다. 부모만 끊으면 자식이 남는다
- 일하는 도중에 이 손이 죽은 뒤 같은 번호로 이으면 대화가 서 있고, 어디까지 됐는지 제 파일을 보고 답한다
- 파이썬이 글로 연 표준 입력은 줄바꿈을 `\r\n` 으로 바꾼다 — 친 그대로 넘기려면 바이트로 준다

앱과 모델을 고르는 길 — 집 PC 의 실물 명령줄에서 잰 것(Claude Code 2.1.358 · Codex CLI 0.180.0 · Copilot CLI 1.0.129). Codex 와 Copilot 은 계정의 한도가 차 있어, 답이 온 차례는 모델 자리에 가짜 서버를 물려 쟀다:

- **세 도구 다 안 내주는 모델을 고를 때가 아니라 말을 넘긴 뒤에야 거절한다.** 글은 Claude `issue with the selected model` · Codex `The model '…' does not exist or you do not have access to it` · Copilot `Model "…" is not available` 이다. 거절된 뒤 이은 차례는
  Claude 와 Codex 는 멀쩡하고, Copilot 은 거절된 이름을 대화에 적어 두어 모델을 또렷이 대야 풀린다. 닫힌 단계(`--fusion-tier`)를 이은 대화에 대면 `Auto preference "…" is disabled` 로 글이 또 다르다
- **Codex 의 번호는 Codex 가 짓는다** — 첫 사건 `thread.started` 가 댄다. `exec resume <번호>` 는 번호를 지키고 `exec fork <번호>` 는 새로 짓는다. 이을 때 `-m` 을 안 대면 설정의 모델로 간다
- **Codex 는 앞 차례에 댄 `sandbox_mode` · `approval_policy` 를 대화에 적어 두고 다음 차례에 되쓴다** — 보기만 하는 차례가 닫은 허락이 남는다. 이은 차례마다 설정의 값을 다시 대면 돌아온다
- **Codex 의 MCP 는 `-c mcp_servers={}` 로 안 꺼진다** — `-c mcp_servers.<이름>.enabled=false` 를 하나씩 대야 도구가 빠진다
- Codex 의 자리 글은 `-c developer_instructions=…` 로 싣고, 규범 · 스킬은 사용자의 Codex 홈에서 저절로 실린다. 여러 줄인 글은 `codex.cmd` 를 못 지나 `node …/codex.js` 로 바로 띄운다
- 고를 수 있는 것 — Codex 는 `codex debug models`, Copilot 의 단계는 서버의 `models.list` 가 `auto.tiers[].status` 로 대는데 모델은 개인 계정에서 빈 목록이었다. 그때는 `copilot help config` 의 `model` 칸에 적힌 이름에서 고른다. 그 이름은 요금제가 막은 것도 든다

회사에서 볼 것:

- 회사 Copilot 이 창 없는 판에서 회사 손의 명령을 허락 없이 거절하나 — 거절하면 읽고 답하는 일까지만 된다
- 회사 게이트웨이의 Claude 가 사람이 자리에 없을 때 로그인을 스스로 잇나 — 못 이으면 방에 로그인이 풀렸다고 선다
- 휴대폰 Teams 로 적은 글이 이 PC 의 로그에 몇 초 만에 앉나
- PC 를 다시 켜고 로그인한 뒤, 그리고 도는 손을 작업 관리자에서 끝낸 뒤 몇 분 안에, 창 없이 에이전트가 다시 듣나 · 회사 PC 의 작업 스케줄러가 그 작업을 받나
- 에이전트가 꺼져 있던 동안 휴대폰으로 적은 글이 Teams 앱이 켜진 뒤 언제 앉나
- 회사 Copilot 의 `models.list` 가 모델과 단계를 몇이나 대나 — 파견서의 모델에 적은 이름으로 정말 도나
- 회사의 Copilot 계정이 쉬는 대화를 요약하나 — 에이전트의 `log.txt` 에 `dispatch <id> rest done` 이 서면 된 것이다
- 회사 Codex 로 도는 파견이 파일을 짓고 회사 손을 부르나 — 허락을 대신 살피는 이가 안 서 있으면 폴더 밖과 망이 막힌다
- 회사 Copilot 이 모델 이름과 함께 준 노력 정도를 받나 — 파견서의 모델과 노력 정도를 함께 적고 일 하나를 시킨다. 이 PC 에서 잰 것: 모델을 스스로 고르게 두면 `Model "auto" does not support reasoning effort configuration` 으로 거절한다
- 개인 계정과 회사 계정이 함께 로그인된 PC 에서 에이전트가 회사 계정으로 답하나 — 답한 뒤 Copilot 의 `/user list` 에서 쓰는 계정이 회사 것이면 된 것이다
- 오래 안 연 방의 새 글이 이 PC 의 캐시에 바로 서나 — 늦으면 답도 그만큼 늦다
- 한 계정으로 에이전트를 몇 개까지 등록할 수 있나 — 막히면 따로 등록하지 않은 에이전트처럼 나의 에이전트가 이름을 달아 말한다
- 방 사람이 붙인 파일을 이 PC 가 받아 읽나 — 못 받으면 `log` 의 `dispatch file` 줄에 까닭이 선다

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
- 읽기는 된다 — 방에 깔린 앱을 [`chats/<방>/installedApps`](https://learn.microsoft.com/en-us/graph/api/chat-list-installedapps?view=graph-rest-1.0) 로 읽는 위임 권한 `TeamsAppInstallation.ReadForChat` 은
  [관리자 동의가 안 든다](https://learn.microsoft.com/en-us/graph/permissions-reference). 봇이 든 앱만 `teamsAppDefinition.bot` 이 서고, [`distributionMethod`](https://learn.microsoft.com/en-us/graph/api/resources/teamsapp?view=graph-rest-1.0) 의 `sideloaded` 는 사람이 직접 올린 앱이다
- 넣기와 빼기가 풀리는 길은 하나다 — 회사 관리자가 위 권한에 한 번 동의하면 넣기 · 빼기가 HTTP 로 된다

앱은 내 Teams 와 방마다 따로 깔리고 판도 따로다([방에 깔린 앱 올리기](https://learn.microsoft.com/en-us/graph/api/chat-teamsappinstallation-upgrade?view=graph-rest-1.0)). 그래서 내 Teams 의 앱을 새 판으로 갈아도 이미 붙은 방은 옛 판에 머물 수 있다 —
방에서 연 카드가 옛 「만든 사람」이면 그 방에서 에이전트를 뺐다가 다시 넣는다 — 회사 PC 에서 잰 것: 옛 카드 · 「Developer」 이던 방에서 빼고 새 꾸러미로 다시 넣자 그 방의 설정은 그대로였다.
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

켠 사람과의 1:1 방 — 등록할 때 Graph 의 [깔린 앱의 채팅](https://learn.microsoft.com/en-us/graph/api/userscopeteamsappinstallation-get-chat?view=graph-rest-1.0)(`installedApps/<깔린 앱>/chat`)이 방 열쇠를 댄다. 위임 권한은 깔린 판을 읽는 것과 같은
`TeamsAppInstallation.ReadForUser` 다. 열쇠에 든 두 id 가운데 어느 것이 앞에 서는지는 문서에 없어, 서버가 못 댔으면 두 가지를 다 물어본다. 앱이 켠 사람에게 깔려 있으면 사람이 먼저 말을 안 걸어도 에이전트가 방을 열고 글을 올린다
([먼저 보내기](https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/conversations/send-proactive-messages)) — 안 깔려 있으면 403 `ForbiddenOperationException` 이다. 방을 여는 요청의 답은 `a:` 로 시작하는 다른 번호라 방 열쇠로 못 쓴다.

채팅 목록에 두기 — [구역 API](https://learn.microsoft.com/en-us/graph/api/resources/teamworksection?view=graph-rest-beta)(beta)로 사람이 만든 구역에 방을 넣고 뺀다. 위임 권한 `TeamworkSection.ReadWrite` 는
문서로는 관리자 승인이 안 든다. Teams 가 든 구역(`systemDefined`)은 담긴 방을 내지 않고 거기 넣는 길도 없다. 「즐겨찾기」는 사람이 만든 구역(`userDefined` · 이름 `Favorites` · id 가 `~Favorites` 로 끝난다)으로 서서 거기 넣고, 없을 때만 「내 에이전트」 구역을 짓는다. 회사에서 쟀다(2026-12-29): 방 하나는 구역 하나에만 든다 — 다른 구역에 넣으면 앞 구역에서 빠진다. 서버에 넣은 뒤 Teams 화면에는 조금 뒤에 선다. 맨 왼쪽 앱 막대에 고정하는 공개 API 는 못 찾았다 — 관리자의
[앱 설정 정책](https://learn.microsoft.com/en-us/microsoftteams/teams-app-setup-policies)이나 사람의 우클릭이다.

회사에서 잴 것:

- 회사가 `TeamworkSection.ReadWrite` 의 본인 동의를 열어 두었나 · 에이전트와의 1:1 방이 구역에 드나 — `face --pin` 의 답과 `log` 의 `section` 줄이 말한다
- 옛 판을 먼저 지우고 새 판을 까는 차례로 1:1 이 안 막히나 — 막히면 `face` 의 답에 `blocked` 가 선다. 치는 중 표시(`typing`)도 막힌 채팅에서 거절되나를 함께 본다
- 등록하며 깐 앱에 같은 꾸러미를 방에 붙이며 또 올리면 앱이 둘 서나
- 막 등록해 깐 앱의 1:1 방이 `face` 한 번 안에 서고 인사가 오나 — 안 서면 답의 `pinned` 가 비고, `log` 의 `face nochat` · `home not yet` 줄에 서버가 댄 까닭이 선다
- 1:1 방이 고르는 칸에 어떤 글로 서나 — 온 이름과 같은 줄, 없으면 그 이름으로 시작하는 하나뿐인 줄을 고른다. 못 고르면 `log` 의 `stand` 줄과 켠 사람과의 방에 까닭이 선다
- 글이 아직 없는 새 1:1 방이 고르는 칸과 이 PC 의 캐시에 서나 — 안 서면 보내지 않고 까닭을 알린다. 그 방에 켠 사람의 글이 한 줄 선 뒤 다시 허락하면 들어가 본다
- 에이전트가 든 1:1 방의 레코드에 참여자가 어떻게 서나 — 에이전트의 이름은 빼고 본다
- 이름 없는 단체방이 고르는 칸에 어떤 이름으로 서나 — 사람 이름이 줄지어 서고 넘친 수가 「+2」나 「외 2명」으로 선다고 보고, 사람과 수가 다 맞는 하나뿐인 줄만 고른다
- 회의 채팅이 고르는 칸에 회의 제목으로 서나
- Teams · 아웃룩에서 손으로 잡은 회의가 회사 일정에 몇 분 만에 서나, 한 번 읽는 데 몇 초 드나 — `log` 의 `today new` 줄이 그때와 걸린 초를 든다
- 에이전트가 켠 사람과의 1:1 방을 스스로 여나(`POST v3/conversations`) — 못 열면 `log` 의 `home` 줄이 `not yet` 이다
- 방 둘 이상을 한 판에 붙일 때 두 번째 방의 고르는 칸이 처음과 같나. 지금은 방마다 꾸러미를 다시 올린다 — 이미 올린 앱에서 고르는 창을 바로 여는 길을 재면 그 걸음을 던다
- 새 화면에서 떼기(「채팅 정보」 → 「에이전트 및 봇」 탭 → 에이전트 줄의 「제거」)가 서나. 못 떼면 `log` 의 `face web` 줄에 그 화면의 표지가 선다 — 그것으로 `agent_face_web.js` 의 `pressRemove` 를 맞춘다
- 두고 쓰는 프로필(자료 폴더의 `web-edge`)로 두 번째 판부터 로그인 없이 웹 Teams 가 뜨나

## 에이전트의 이름으로 올리는 글의 꼴 — 봇 서버

서버의 주소 · 토큰 · 올리고 지우는 답은 채팅 손의 출처 「에이전트의 이름으로 올리기」 가 든다. 회사 PC 에서 잰 것:

- 답장은 답 주소(`POST activities/<id>`)로는 인용이 안 걸리고, 글 안에 `schema.skype.com/Reply` 상자를 넣으면 걸린다
- 에이전트의 파일 올리기는 1:1 에만 있다([에이전트의 파일](https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/bots-filesv4)) — 파일은 켠 사람의 OneDrive 에 올려 방 사람에게 열고 에이전트가 링크로 건넨다
- 그림은 `data:` 주소로 글에 넣는다([그림 넣기](https://learn.microsoft.com/en-us/microsoftteams/platform/teams-sdk/in-depth-guides/file-handling/sending-inline-images)). 거절되면 링크로 건넨다. 회사에서는 아직 안 쟀다

회사에서 잴 것:

- 회사가 `TeamsAppInstallation.ReadForChat` 의 본인 동의를 열어 두었나 · 동료의 에이전트가 `sideloaded` 로 서나 · 내 에이전트가 `clientId` 나 `teamsAppId` 로 걸러지나 — `send` 답의 `already_here` 와 `others_unseen` 이 말한다
- 방에 사람이나 에이전트가 들고 난 뒤 그 방의 파견을 부르면, 1:1 채팅에 누가 들고 났는지 서고 파견서의 표가 맞춰지나
- 방 명단의 메일 주소(`/members` 의 `email`)로 회사 주소록에서 그분이 찾아지나 — 「<우리 그룹>에는 …해 줘도 돼」 하면 답에 지금 드는 분의 이름이 선다. 방에 그 그룹 분이 있는데 「아무도 없다」 면 두 주소가 다른 것이다. 그룹사 분이 있는 방에서도 그분의 회사나 조직 이름으로 한 번 해 본다
- 표 · 제목 · 코드 상자 · 구분선이 `xml` 꼴의 글에서 제 모양으로 서나
- 답장 상자의 보낸 이와 미리보기가 제대로 보이나
- 소환 · 퇴장 그림(GIF)이 PC 와 휴대폰에서 움직이나 — 위의 그림 넣기 문서는 움직이는 GIF 를 받지 않는다고 적었다. 멈추면 첫 장면만 보인다

## 대화의 기록 — 어디에 적히고 어떻게 잇나

집 PC 에서 2026-12-26 에 잰 것(Claude Code 2.1.358 · Copilot CLI 1.0.129). 기록의 꼴은 두 도구가 약속한 것이 아니다.

- **Claude 의 기록** `~/.claude/projects/<폴더>/<번호>.jsonl` — 한 PC 에 837 개였고 대부분은 프로그램이 띄운 판이다. 사람이 친 말에는 `turnOrigin: "human"`(옛 줄은 `origin.kind`)이 서고, 창의 이름은
  `entrypoint` 다. 제목(`ai-title` · `custom-title`)은 끝 32 KB 안에 거듭 적힌다. 파일이 수백 MB 이기도 해 앞뒤만 읽는다 — 목록에 0.2 초쯤 든다
- **끊긴 판의 꼴** — 창에서 멈추면 `[Request interrupted by user…]` 가 사람의 말 자리에 표 없이 적히고(116 줄 다), 한도 · 오류로 끊긴 판은 `isApiErrorMessage` 가 선 답으로 적히는데 `stop_reason` 은
  끝맺은 답과 같고 쓴 토큰은 0 이다(29 줄 다). Copilot 은 `session.error` · `abort` 사건이다(<https://github.com/github/copilot-sdk> 의 `session-events.ts`)
- **Copilot 의 기록** `~/.copilot/session-state/<번호>/` 의 `events.jsonl` · `workspace.yaml` — 명령줄과 VS Code 의 지금 Copilot 채팅(`vscode-agent-host`)이 함께 쓴다. 옛 채팅 칸은
  `%APPDATA%/Code/User/workspaceStorage/*/chatSessions/` 에 다른 꼴로 적힌다. 창이 쥐고 있나는 `sessions.checkInUse` 가 답한다
- **이은 대화에는 새 시스템 글이 안 먹는다** — `--append-system-prompt-file` 없이 연 대화를 그 깃발을 달아 잇거나 복제하면 그 글을 모른다. 달고 연 대화는 이은 뒤에도 안다.

## 안 잰 것

- 앱에서 오래 안 연 방 · 채널에 내가 친 글도 이 PC 의 로그에 바로 앉는지, 채널 글에 답이 가는지 — 1:1 채팅과 에이전트를 보낸 방은 이 로그로만 듣는다
- 로그인이 끊긴 PC 에서 파일을 청하면 로그인 창이 저절로 뜨고, 로그인하면 그 답이 파일과 함께 이어 서는지
- 이 PC 의 앱에서 그 방을 안 연 채 휴대폰으로 보낸 그림이 화면 캐시에 서는지
- 회사 계정의 Copilot 이 그림을 붙인 물음에 「images and they have been attached」를 적는지 — 안 적으면 손이 그림을 못 봤다고 말한다
