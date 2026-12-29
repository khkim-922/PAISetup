---
name: company-teams-agent
description: "채팅방에서 답하고 일하는 「나의 Teams 에이전트」(팀즈봇 · 척척박사)를 켜고 · 맞추고 · 고치고 · 새로 만들 때 부른다. 「Teams 에이전트 켜 줘」 · 「팀즈 에이전트가 답을 안 해」 · 「밖에서 팀즈로 일 시키게 해 줘」 · 「Teams 에이전트에서 하던 일 이어서 하자」 · 「신고 받는 에이전트 만들어 줘」."
---

# 나의 Teams 에이전트 — Teams 방에서 부르면 답하고 일한다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

```bash
python -X utf8 -I "<이 스킬>/scripts/teams_ai.py" <on | off | restart | ai | tune | desk | icon | agent | face | status> …   # 인자는 --help
```

「나의 Teams 에이전트」는 기능의 이름이고(「척척박사」라고도 부르신다), 방에서 부르는 이름은 켜는 사람이 정한다(`status` 의 `name`). 사람의 채팅을 찾고 · 읽고 · 보내는 일은 스킬 company-teams 다. 답의 `ask` 는 사용자에게 묻고, `next` 는 이어서 하고, `error` 는 그대로 전한다.

| 사람의 말 | 여는 것 |
|---|---|
| 「셋팅하자」 · 「그게 뭐야」 · 「어떻게 써」 | `agent-setup.md` 를 줄이지 않고 보인다. 셋팅하자는 말이면 `on` |
| 되나 · 왜 이러나 · 더 자세히 | `agent-use.md` |
| 「정해진 일만 하는 에이전트 만들어 줘」 · 「내 에이전트 뭐 있어」 | `agent-make.md` |
| 「아이콘 그려 줘」 · 「에이전트 이름과 아이콘 붙여 줘」 · 답에 `draw` 가 왔다 | `agent-face.md` |

- **켠다** — `on` 은 모든 대화, `on <room | 나>` 는 그 방만이고 방에 정한 것이 이긴다. 방의 열쇠는 스킬 company-teams 의 `rooms` 로 고른다. 한 방으로 좁히려면 먼저 `off`. `--calm` · `--everyone` 은 부를 때마다 새로 정해지니 `status` 의 `rooms` 에 있던 것을 함께 붙인다
- **켜졌으면** 알린다 — 무엇으로 답하는지(`ai`), `!<이름> <질문이나 시킬 일>`, 답은 방 사람이 다 본다는 것. `--everyone` 이면 남이 불러도 켠 사람의 AI 사용량으로 나간다는 것. `face` 가 비었으면 이름과 아이콘을 등록하게 `agent-face.md` 로 잇는다 — 안 하면 켠 사람의 이름으로 말한다
- **끈다** — `off` 는 방마다 정한 것도 지운다. 새 판으로 바꾸는 것은 `restart`
- **AI 를 바꾼다** — `ai <copilot | api>`. 일일 보고도 함께 바뀐다
- **말투 · 성격** — `tune "<글>"` 은 통째로 갈아 끼우니 `status` 의 `mine` 에 더해 적는다. 방에서 드러날 수 있는 글이다
- **「Teams 에이전트에서 하던 일 이어서 하자」** — `desk [<room | 나>]`. 일하는 중이면 거절한다

## 답이 안 온다

`status` 를 본다. `watching` 이 거짓이면 `restart`, `login_needed` 가 참이면 스킬 company-teams 의 `login`, `light` · `work` 에 까닭이 섰으면 그것이다. 에이전트와의 1:1 채팅에서만 안 오면 Teams 가 그 채팅을 막은 것일 수 있다 — 화면에 안 막힌 것으로 보여도 에이전트를 눌러 「차단」했다가 「차단 해제」하시면 풀린다. 그래도 모르면 `log` 에서 그 일의 줄을 본다 —
`work` 는 업무 모드(`post … login` 은 로그인이 끊겨 답을 들고 기다리는 것), `link` · `job` 은 다른 분의 에이전트와 하는 일, `charge` 는 맡은 일과 만든 에이전트(`quiet` 는 답할 말이 아니라고 본 것). `turn … failed` 는 AI 가 답을 못 낸 것이다.
