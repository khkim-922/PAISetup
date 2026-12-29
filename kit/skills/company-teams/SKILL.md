---
name: company-teams
description: "사내 Teams 채팅을 찾고 읽거나, 글 · 파일 · 문서함 문서를 보내고 · 답장하고 · 올린 글을 지울 때 부른다 — 사람이 대화에서 콕 집어 시킬 때만이다. 「○○ 님이랑 그 얘기 어디까지 했지」 · 「그 방에 올라온 엑셀 봐 줘」 · 「○○ 님한테 이 파일 팀즈로 보내 줘」 · 「그 메일 요약해서 팀즈로 보내 줘」 · 「그 질문에 답장 달아 줘」 · 「Teams 로그인 이어 줘」."
metadata:
  work-kinds: 회사 · 채팅
  needs-skills: ep-login · company-directory
---

# Teams 채팅은 사람이 시킬 때만 다룬다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

채팅은 사용자의 개인 영역이다. **시킨 그 물음만큼만** 읽고, 읽은 글을 업무 파일 · 메모리에 옮겨 적지 않는다. 방에서 스스로 답하는 「나의 Teams 에이전트」(팀즈봇 · 척척박사)를 켜고 맞추는 일은 스킬 company-teams-agent 다.

```bash
python -X utf8 -I "<이 스킬>/scripts/company_teams.py" <rooms | read | find | fetch | send | reply | delete | draft | login> …   # 인자는 --help
```

## 찾는다

- 방을 알면 `rooms`(`--who` 는 한글 이름만 · `--topic` 은 회의 제목이나 방 이름), 모르면 `find <낱말 …>` 다. 이름이 안 맞으면 `rooms` 가 `recent` 에 최근 방을 내니 거기서 고른다. `find` 는 글자만 맞추니 사람마다 달리 적었을 말을 `"워크샵|워크숍|MT"` 처럼 잇는다. 안 걸리면 없다고 하기 전에 있을 만한 방을 기간으로 읽고 뜻으로 고른다. 고른 방은 `read <room>` 이고, 물음이 때를 짚으면 `read` 도 `find` 도 `--from` · `--to` 로 좁힌다. 답의 `more` 는 물음이 거기까지 닿을 때만 잇는다
- 줄의 `files` 는 그 글에 올라온 파일이다 — `fetch <room> <글 id>` 로 받는다
- 회의실 예약과 Teams 회의는 같은 제목의 회의방이 선다. 일정(company-calendar)이 낸 제목으로 `rooms --topic` 을 찾는다
- 답할 때는 방과 시각을 대고, 물음 밖의 사적인 글은 말하지 않는다. 걸린 것이 없으면 「이 PC 의 캐시에는 없다」다 — 앱이 안 받은 옛 대화는 빠진다. `no_text` 와 종료 4(캐시를 못 읽었다)도 「없다」가 아니다

## 보내고 · 답장하고 · 지운다

**시킨 말이 곧 승인이다** — 「보낼까요」를 묻지 않고 보낸 뒤, 보낸 방과 글을 그대로 알린다. 받을 방이나 답장을 걸 글이 하나로 안 가려지거나, 사람만 아는 사실 · 약속을 지어 넣어야 할 때만 그 하나를 묻는다.
「뭐라고 답하지」 · 「문구 좀 써 봐」는 글만 보인다.

- `send <room | 나> "<글>"` · `reply <room> <글 id> "<글>"` — 마크다운이 Teams 의 꾸밈으로 서니 요약 · 표는 파일로 만들지 않는다. 파일은 `--file`, 문서함 문서는 `--ecm`(권한이 있는 분만 여는 링크)이고 파일로 달라고 했을 때만 `--ecm-file` 이다. 보낸 것을 누가 여나(`opens` · `readers`)를 함께 알린다
- `delete <room> <글 id>` — 먼저 열쇠 없이 부르고 `next` 대로 간다(도구 시한 5 분). 처음이면 웹 Teams 가 최근 방 하나를 열어 그 방의 새 글이 읽음이 될 수 있다고 알린다
- `draft` 는 입력칸에 넣기만 한다 — 보내지 말라고 했을 때만이다
- `sent` · `deleted` 가 `null` 이면 됐는지 모르는 것이다. 다시 부르지 않고 그 방을 먼저 본다
- `error` 가 로그인을 말하면 알리고 거기 적힌 `login` 을 부른다(사람이 끝낼 때까지 도구 시한 5 분)
