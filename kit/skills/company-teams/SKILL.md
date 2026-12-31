---
name: company-teams
description: "사내 Teams 채팅을 찾고 읽거나, OneDrive · 팀 사이트(SharePoint)의 파일을 찾고 받고 내 OneDrive 에 올리거나, 글 · 파일 · 문서함 문서를 보내고 · 답장하고 · 올린 글을 지우거나, Teams 회의의 참가 화면을 띄우거나 자동 기록을 미리 켜거나, 끝난 회의에서 말로 오간 것(전사)을 받을 때 부른다 — 사람이 대화에서 콕 집어 시킬 때만이다. 「○○ 님이랑 그 얘기 어디까지 했지」 · 「그 방에 올라온 엑셀 봐 줘」 · 「○○ 님한테 이 파일 팀즈로 보내 줘」 · 「그 메일 요약해서 팀즈로 보내 줘」 · 「그 질문에 답장 달아 줘」 · 「회의 들어가자」 · 「내일 회의 자동 기록 켜 줘」 · 「아까 회의 전사 받아 줘」 · 「그 방에 공유된 파일 뭐 있어」 · 「OneDrive 에서 그 엑셀 찾아 줘」 · 「고친 파일 내 OneDrive 에 다시 올려 줘」 · 「Teams 로그인 이어 줘」 · 「Teams 허락 한 번에 받아 줘」."
metadata:
  work-kinds: 회사 · 채팅 · 회의
  needs-skills: ep-login · company-directory
  reads-mine: Teams 채팅 · OneDrive 와 팀 사이트의 파일
---

# Teams 채팅은 사람이 시킬 때만 다룬다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

채팅은 사용자의 개인 영역이다. **시킨 그 물음만큼만** 읽고, 읽은 글을 업무 파일 · 메모리에 옮겨 적지 않는다. 방에서 스스로 답하는 「나의 Teams 에이전트」(팀즈봇)를 켜고 맞추는 일은 스킬 company-teams-agent 다.

```bash
python -X utf8 -I "<이 스킬>/scripts/company_teams.py" <rooms | read | find | files | fetch | send | reply | delete | draft | join | record-auto | calls | transcript | login> …   # 인자는 --help
python -X utf8 -I "<이 스킬>/scripts/company_drive.py" <find | get | put> …   # OneDrive · 팀 사이트의 파일
```

## 찾는다

- 방을 알면 `rooms`(`--who` 는 한글 이름만 · `--topic` 은 회의 제목이나 방 이름), 모르면 `find <낱말 …>` 다. 이름이 안 맞으면 `rooms` 가 `recent` 에 최근 방을 내니 거기서 고른다. `find` 는 글자만 맞추니 사람마다 달리 적었을 말을 `"워크샵|워크숍|MT"` 처럼 잇는다. 안 걸리면 없다고 하기 전에 있을 만한 방을 기간으로 읽고 뜻으로 고른다. 고른 방은 `read <room>` 이고, 물음이 때를 짚으면 `read` 도 `find` 도 `--from` · `--to` 로 좁힌다. 답의 `more` 는 물음이 거기까지 닿을 때만 잇는다
- 줄의 `files` 는 그 글에 올라온 파일이다 — `fetch <room> <글 id>` 로 받는다. 방에 무슨 파일이 있나 물으시면 `files <room>` 이 붙은 파일 · 문서함 링크 · 적힌 주소를 한 번에 낸다
- 회의실 예약과 Teams 회의는 같은 제목의 회의방이 선다. 일정(company-calendar)이 낸 제목으로 `rooms --topic` 을 찾는다
- 답할 때는 방과 시각을 대고, 물음 밖의 사적인 글은 말하지 않는다. 걸린 것이 없으면 「이 PC 의 캐시에는 없다」다 — 앱이 안 받은 옛 대화는 빠진다. `no_text` 와 종료 4(캐시를 못 읽었다)도 「없다」가 아니다

## 클라우드 파일을 찾고 받고, 내 것을 고쳐 올린다

- 방에 붙은 파일이면 위의 `files` 가 먼저다. 어느 방인지 모르거나 OneDrive · 팀 사이트에 있는 것이면 `company_drive.py` 의 `find <낱말>` 로 찾고 `get <file>` 로 받는다(도구 시한 10 분). 문서함(ECM)의 문서는 여기 없다 — 스킬 company-ecm 이다
- 고친 것을 올릴 때는 `put` 을 열쇠 없이 먼저 부르고 `next` 대로 간다. 무엇이 바뀌나(고친 자리)와 `warning` 을 함께 보인다. 다음 판은 내 OneDrive 의 파일에만 올린다. 다른 분의 파일과 팀 사이트의 파일은 읽기만 하고, 고친 결과는 내 OneDrive 의 새 파일로 낸다
- 회사 잠금이 걸린 파일은 스킬 drm-office-read 로 읽고 고친다. 고친 파일에는 잠금이 남아, 올리면 웹과 휴대폰에서 안 열릴 수 있다 — 풀어서 올리지 않고 그렇게 될 수 있다고 알린다

## 회의에 들어가고, 자동 기록을 켜고, 끝난 회의의 전사를 받는다

- `join <참가 링크>` 가 사람의 Teams 앱에 참가 화면을 띄운다. 링크를 모르면 일정(company-calendar)이 낸 그 줄의 제목 · 시작 · 끝을 준다(도구 시한 5 분)
- `record-auto <회의 방의 room | 참가 링크>`(도구 시한 5 분) — 회의가 시작되면 대화 내용 기록(전사)이 저절로 돌게 회의 옵션을 켠다. 내가 주최한 회의만 되고, 영상 녹화는 켜지 않는다. 켜는 것만 한다 — 끄는 일은 사람이 Teams 의
  그 회의 「회의 옵션」에서 한다
- 회의 방은 `rooms --topic <회의 제목>` 으로 찾는다. `transcript <room>`(도구 시한 5 분)이 그 방의 가장 나중 통화에서 누가 언제 무슨 말을 했나를 낸다. 같은 방에서 여러 번 모였으면 `calls <room>` 으로 때를 보고
  `--call` 로 고른다
- 회의를 정리해 달라 · 회의록을 달라는 말이면 그 방 열쇠를 스킬 meeting-minutes 에 넘긴다 — 여기서 요약하지 않는다

## 보내고 · 답장하고 · 지운다

**시킨 말이 곧 승인이다** — 「보낼까요」를 묻지 않고 보낸 뒤, 보낸 방과 글을 그대로 알린다. 받을 방이나 답장을 걸 글이 하나로 안 가려지거나, 사람만 아는 사실 · 약속을 지어 넣어야 할 때만 그 하나를 묻는다.
「뭐라고 답하지」 · 「문구 좀 써 봐」는 글만 보인다.

- `send <room | 나> "<글>"` · `reply <room> <글 id> "<글>"` — 마크다운이 Teams 의 꾸밈으로 서니 요약 · 표는 파일로 만들지 않는다. 파일은 `--file`, 문서함 문서는 `--ecm`(권한이 있는 분만 여는 링크)이고 파일로 달라고 했을 때만 `--ecm-file` 이다. 보낸 것을 누가 여나(`opens` · `readers`)를 함께 알린다
- `delete <room> <글 id>` — 먼저 열쇠 없이 부르고 `next` 대로 간다(도구 시한 5 분). 처음이면 웹 Teams 가 최근 방 하나를 열어 그 방의 새 글이 읽음이 될 수 있다고 알린다
- `draft` 는 입력칸에 넣기만 한다 — 보내지 말라고 했을 때만이다
- `sent` · `deleted` 가 `null` 이면 됐는지 모르는 것이다. 다시 부르지 않고 그 방을 먼저 본다
- 로그인은 명령이 스스로 잇는다 — 끊겼으면 이 PC 에 로그인 창을 띄우고, 사람이 마치면 하던 일을 마저 한다. 그래서 부름이 몇 분 걸릴 수 있다(도구 시한 10 분). 그래도 `error` 가 로그인을 말하면 창에서 안 마치신 것이다 — 알리고 거기 적힌 `login` 을 부른다. 웹 Teams 의 로그인이면 `login --for web` 이다. 허락을 말하면 `login --for all` 이다(10 분) — 창 하나로 다른 일에 드는 허락까지 받고, 못 받은 것은 `left` 대로 전한다
