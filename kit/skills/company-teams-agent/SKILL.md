---
name: company-teams-agent
description: "채팅방에서 답하고 일하는 「나의 Teams 에이전트」(팀즈봇)를 켜고 · 맞추고 · 고치고 · 새로 만들 때 부른다. 「Teams 에이전트 켜 줘」 · 「팀즈 에이전트가 답을 안 해」 · 「밖에서 팀즈로 일 시키게 해 줘」 · 「Teams 에이전트에서 하던 일 이어서 하자」 · 「신고 받는 에이전트 만들어 줘」 · 「회의 끝나면 회의록 묻는 거 꺼 줘」."
metadata:
  work-kinds: 회사 · 채팅
  needs-skills: company-teams · meeting-minutes · company-mail
---

# 나의 Teams 에이전트 — 1:1 채팅에서 시키면 일하고, 보낸 방에서 답한다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

```bash
python -X utf8 -I "<이 스킬>/scripts/teams_ai.py" <on | off | restart | dispatch | ai | tune | minutes | desk | icon | face | status> …   # 인자는 --help
```

「나의 Teams 에이전트」는 기능의 이름이고, 부르는 이름은 켜는 사람이 정한다(`status` 의 `name`). 켠 사람과 에이전트의 1:1 채팅이 지휘소이고, 다른 방에는 거기서 에이전트를 파견한다. 지휘소의 대화는 그 채팅만 듣고, 파견한 방은 그 파견이 맡는다. 안 보낸 방에서 듣는 것은 켠 사람의 「!이름 소환」 하나다. 사람의 채팅을 찾고 · 읽고 · 보내는 일은 스킬 company-teams 다. 답의 `ask` 는 사용자에게 묻고, `next` 는 이어서 하고, `error` 는 그대로 전한다.

| 사람의 말 | 여는 것 |
|---|---|
| 「셋팅하자」 · 「그게 뭐야」 · 「어떻게 써」 | `agent-setup.md` 를 줄이지 않고 보인다. 셋팅하자는 말이면 `on` |
| 되나 · 왜 이러나 · 더 자세히 | `agent-use.md` |
| 방에 보낸다 · 정해진 일만 하는 에이전트를 만든다 · 조건을 바꾼다 · 거둔다 · 누가 어디 있나 | `dispatch --help` |
| 「아무 방에서나 불러도 돼?」 · 소환했는데 안 온다 | `agent-use.md` 의 「소환」 |
| 1:1 채팅에 선 「… 회의 방에 들어가 있습니다」에 「응」 | 그 회의 방에 `dispatch send` — `--room` 은 그 글의 회의 제목이다 |
| 「아까 회의는 회의록 보내지 마」 · 「회의록 묻는 거 꺼 줘」 · 「회의록 어떻게 됐어」 | `minutes` — 안 주면 회의마다 어디까지 갔나, 그 답의 `room` 을 주면 그 회의만 그만둔다 · `off`(손으로 잡은 회의에 자동 기록을 켜는 일도 멈춘다) · `on` |
| 「지금 회의 회의록 만들어 줘」 · 「아까 그 회의 회의록 나만 받을래」 · 「이 전사 파일로 회의록 지어 줘」 — 남이 연 회의도 된다 | `minutes mine` — 안 주면 지금 하는 회의, 끝난 회의는 그 방의 `room`. 받은 `.vtt` 는 `--vtt`. 답의 `next` 를 그대로 전한다. |
| 1:1 채팅에 선 회의록을 보시고 「응 보내 줘」 · 「가격 얘기는 빼고 보내 줘」 | `minutes` 가 낸 그 회의의 `folder` 로 스킬 meeting-minutes 의 `render` 를 돌려 5 를 한다. 글은 이미 보셨으니 다시 안 여쭙는다. 고쳐 달라고 하셨으면 고친 회의록을 보여 드리고 여쭌 뒤에 보낸다 |
| 「아이콘 그려 줘」 · 「에이전트 이름과 아이콘 붙여 줘」 · 답에 `draw` 가 왔다 | `agent-face.md` |

- **켠다** — `on` 다음에 `agent-face.md` 로 아이콘을 만들고 이름을 등록해야 듣기 시작한다. 셋을 한 번에 잇는다. 방에서 답하게 하는 것은 `on` 이 아니라 `dispatch send` 다
- **켜졌으면** 알린다(`watching` 이 참일 때다) — 무엇으로 답하는지(`ai`), 답은 방 사람이 다 본다는 것
- **방에 보낸다** — 무엇을 시키나에서 역할과 권한을 정해 보내고, 그 역할에 드는 것만 연다. 모자라면 에이전트가 여쭙는다. 보낸 뒤 파견서(`sheet`)를 사람에게 보인다
- **끈다** — `off` 는 방마다 정한 것도 지우고, 파견서는 남긴다. 새 판으로 바꾸는 것은 `restart` — 방마다 보낸 에이전트도 다음 말부터 새 판을 따르니 거뒀다 다시 보내지 않는다
- **AI 를 바꾼다** — 모두의 기본은 `ai <copilot | api>`(일일 보고도 함께), 한 에이전트만이면 `dispatch change <이름> 앱=… 모델=… "노력 정도=<low | medium | high | xhigh | max>"`(바꿀 것만). 지금 무슨 모델 · 노력으로 도나는 짐작하지 않고 `dispatch show <이름>` 의 `ran` 을 본다
- **말투 · 성격** — `tune "<글>"` 은 통째로 갈아 끼우니 `status` 의 `mine` 에 더해 적는다. 방에서 드러날 수 있는 글이다
- **「Teams 에이전트에서 하던 일 이어서 하자」** — `desk [<room | 나>]`. 그 뒤로 방은 새 대화로 답한다

## 답이 안 온다

`status` 를 본다. `left` 가 있으면 등록이 덜 된 것이라 그 말대로 잇고, `watching` 이 거짓이면 `restart`, `login_needed` 가 참이면 스킬 company-teams 의 `login`, 그 방의 파견이 `dispatches` 에 없거나 쉬고 있거나 「여쭌 것」 이 있으면 그것이다. 에이전트와의 1:1 채팅에서만 안 오면 Teams 가 그 채팅을 막은 것일 수 있다 — 화면에 안 막힌 것으로 보여도 에이전트를 눌러 「차단」했다가 「차단 해제」하시면 풀린다. 그래도 모르면 `log` 에서 그 파견의 `dispatch <id> …` 줄을 본다 — `failed` 뒤에 앱이 댄 까닭이 선다. `post … login` 은 로그인이 끊겨 답을 들고 기다리는 것이다.
