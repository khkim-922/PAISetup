---
name: company-calendar
description: "사내 일정(내 일정함)을 보고 · 찾고, 일정 한 건을 넣고 · 고치고 · 지울 때 부른다 — 「내일 일정 보여 줘」 · 「그 회의 어디서 해 · 누가 와」 · 「금요일 3시에 일정 넣어 줘」. 공유받은 동료 일정함과 함께 다 비는 때 · 공휴일을 볼 때도 여기다. 회의실 없는 Teams 영상 회의(「○○ 님들과 영상 회의 잡아 줘」 · 「그 회의 4시로 옮겨 줘 · 취소해 줘」)도 여기다. 회의실 예약은 company-meeting-room 이고, 잡은 예약은 일정에 저절로 든다."
metadata:
  work-kinds: 회사 · 일정 · 회의
  needs-skills: ep-login · company-directory · company-teams
  reads-mine: 일정
---

# 회사 일정은 일정 손으로 보고 · 넣고 · 지운다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

회사 일정은 남이 보는 공유 시스템이고, 지운 일정은 되돌릴 손이 없다. 그래서 **넣기 · 고치기 · 지우기는 그 한 건을 사람에게 보이고
「네」를 받은 뒤에만 부른다.** 무엇을 넣을지 · 무엇이 급한지 같은 판단은 손에 없다. 칸의 뜻과 못 읽은 것은 답의 `word` 가 그때 댄다.

자주 쓰는 길은 그대로 친다 — 첫 부름이 일하는 부름이 되게.

```bash
C="<이 스킬>/scripts/company_calendar.py"
python -X utf8 -I "$C" show <첫날> <끝날>                                         # 며칠 치 내 일정(둘 다 든다) — 하루면 끝날을 뺀다
python -X utf8 -I "$C" show <날> --who <이름> --who <이름> --free 60 --hours 13:00-18:00   # 나와 그분들이 다 비는 때(줄을 보고 셈하지 않는다) — 공유받은 분만
python -X utf8 -I "$C" show <첫날> <끝날> --people-file <people.json> --free 60   # 주소록이 찾은 사람들로 — 공유받지 않은 분이 끼면 이 꼴(--who 는 종료 2)
python -X utf8 -I "$C" event <줄의 id>                                             # 그 회의의 장소 · 설명 · 참석자와 응답 · Teams 링크
python -X utf8 -I "$C" find --text "<낱말>"                                        # 낱말로 찾기 — 칸 · 기간으로는 --title · --attendee · --from …
python -X utf8 -I "$C" preview --title "<제목>" --start "<날> 15:00" --end "<날> 16:00"   # 넣을 판 · key — 「네」 뒤 add …같은 값… --confirm <key>
python -X utf8 -I "$C" preview --title "<제목>" --due "<날>"                      # 「○일까지」 기한 알림 — 자리를 손이 찾는다 · add 는 답의 start · end 로
python -X utf8 -I "$C" preview --handle <show 의 handle> --start "내일 10:00"       # 한 건 옮기기 — 「네」 뒤 edit …같은 값… --confirm <key>
python -X utf8 -I "$C" delete --handle <show 의 handle>                             # 지우기 — 그 줄을 보이고 「네」 뒤에만
python -X utf8 -I "$C" teams-meeting --title "<제목>" --start "<날> 15:00" --end "<날> 16:00" --people-file <people.json>   # 영상 회의 — 손이 보낼 판 · key, 「네」 뒤 …같은 값… --confirm <key>
python -X utf8 -I "$C" teams-meeting --window …같은 값…                         # 사람이 Teams 창을 바랄 때만 — 보내기는 사람이
python -X utf8 -I "$C" teams-meeting --change --title "<지금 제목>" --start "<지금 시작>" --end "<지금 끝>" --new-start "<날> 16:00"   # 보낸 영상 회의 옮기기 — 제목은 --new-title
python -X utf8 -I "$C" teams-meeting --cancel --title "<제목>" --start "<시작>" --end "<끝>"                  # 보낸 영상 회의 취소 — 둘 다 판 · key, 「네」 뒤 …같은 값… --confirm <key>
python -X utf8 -I "$C" --help                                                      # 그 밖의 지도 — 장소 · 비공개 · 하루 종일 · 읽기의 인자 · 날짜 표
```

## 고르는 자리

- **요일로 말한 날은 네가 정한다** — 어느 금요일인지는 맥락(메일의 날짜 · 앞뒤 말)이 정하고 손은 날짜만 받는다. 확인할 때 「11월 13일(금)」처럼
  드러내 사람이 바로잡게 한다
- **새로 넣는데 끝 시각을 사람이 안 말했으면** 메일의 말 · 같은 회의의 지난 일정에서 찾고, 없으면 한 시간으로 잡아 미리 보기를 보이며 끝은 그렇게
  잡았다고 말한다 — 따로 묻지 않는다. 그 판을 본 「네」가 확인이다
- **기한은 하루 종일로 넣지 않고 `--due` 로** 넣는다
- **넣을 것이 여럿이면** 건마다 보이고 사람이 고른 것만 넣는다 — 함께 고른 둘째 건부터 `--alongside`(앞 건 preview 답의 `alongside`).
  하루 종일은 그 답에 `alongside` 가 없으니 맨 뒤 건으로 둔다
- **사람은 다른 손이 찾은 파일로** 준다 — 주소록의 people.json 을 `--people-file` 에 그대로, 이름을 옮겨 적지 않는다
- **남의 일정은 사람이 물을 때만 본다** — 한 분이면 `--who <이름의 일부>`, 팀 사람들까지면 `--shared`
- **회의실 없는 영상 회의는 `teams-meeting` 으로 손이 보내고 결과를 보인다** — 사람이 Teams 에 창이 뜨는 것을 번거로워한다. 사람이
  「Teams 에서 내가 고쳐 보낼게」처럼 창을 바랄 때만 `--window` 로 창을 띄운다(이때는 띄우기 전에 「네」를 받지 않는다). 회의실까지 드는
  회의는 스킬 company-meeting-room 이다
- **잡은 영상 회의에는 자동 기록이 켜진다** — 「기록은 빼 줘」면 `--no-record`
- **「회의 들어가자」** 는 스킬 company-teams 의 `join` 이 참가 화면을 띄운다 — `show` 의 그 줄의 제목 · `start` · `end` 를 준다
- **보낸 영상 회의는 `teams-meeting --look` · `--change` · `--cancel` 로** 읽고(참석자 · 참가 링크) 고치고 취소한다 — `show` 의 그 줄에는 `handle` 이 없어 `edit` · `delete` 는 안
  듣는다. 가리키는 값은 그 줄의 제목 · `start` · `end` 그대로다. 숨긴 Edge 로 한 번에 1 ~ 2 분 드니 시한을 5 분으로 준다. 참석자를 더하거나 빼는 일은
  손에 없다 — 사람이 Teams 에서 하시게 한다
- **메일에 온 약속을 넣을 때** 무엇이 사람의 약속인가는 `references/mail-promises.md` 가 가른다
- **회의방에 올라온 말**은 스킬 company-teams 의 `rooms --topic <제목의 낱말>` — 회의방은 일정과 같은 제목으로 선다

## 넘지 않는 선 — 손이 지키고, 확인할 때 말로도 보인다

- **넣기는 `preview` 로 보이고, 「네」 뒤에 같은 값과 그 `key` 로 `add`** 한다. 보일 것 — 제목(잘린 꼴 그대로) · 날과 요일 ·
  시각 · 설명 · 겹치는 일정(`clash`) · 잘렸다는 말(`cut`). `already` 가 차 있으면 넣지 않는다고 말하고 멈춘다
- 확인할 때 함께 말한다 — 「내 일정함에만 들어가고 참석자는 없어 누구에게도 알림이 안 갑니다」와 공개 범위(`visibility`) — 공개면
  「다른 분이 제목을 볼 수 있습니다」, 비공개면 「다른 분께는 바쁜 때로만 보입니다」. 하루 종일이면 첫날 · 끝날(`day` · `last_day`)을
  요일과 함께 보인다
- **고치기는 `preview --handle` 의 `was` · `becomes` · 새 시각의 `clash` 를 보이고, 「네」 뒤에 같은 값과 그 `key` 로 `edit`** 한다
- **지우기는 `show` 가 보인 그 줄의 `handle` 로만** 한다. 날 · 시각 · 제목을 보이고 「지우면 되돌릴 수 없습니다」를 붙여 묻는다. 후보가
  둘 이상이면 고르게 묻는다
- **Teams 회의 보내기는 `teams-meeting` 의 `form` · `record_plan` 과 `show <날> --people-file … --free` 의 겹침을 보이고, 「네」 뒤에 같은 값과 그 `key` 로
  `--confirm`** 한다 — 보내면 참석자께 초대가 바로 가고, 거두려면 취소 알림이 또 간다
- **보낸 Teams 회의 고치기 · 취소도 판을 보이고 「네」 뒤에 같은 값과 그 `key` 로 `--confirm`** 한다. 고치기는 `was` · `becomes` 와 `show <새 날>
  --people-file … --free` 의 겹침, 「참석자께 변경 알림이 갑니다」, 취소는 그 회의와 「참석자께 취소 알림이 가고 되돌릴 수 없습니다」를 보인다
