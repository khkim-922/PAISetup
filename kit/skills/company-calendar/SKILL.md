---
name: company-calendar
description: "사내 일정(내 일정함)을 보고 · 찾고, 일정 한 건을 넣고 · 고치고 · 지울 때 부른다 — 「내일 일정 보여 줘」 · 「그 회의 어디서 해 · 누가 와」 · 「금요일 3시에 일정 넣어 줘」. 공유받은 동료 일정함과 함께 다 비는 때 · 공휴일을 볼 때도 여기다. 회의실 없는 Teams 영상 회의(「○○ 님들과 영상 회의 잡아 줘」)도 여기다. 회의실 예약은 company-meeting-room 이고, 잡은 예약은 일정에 저절로 든다."
---

# 회사 일정은 일정 손으로 보고 · 넣고 · 지운다

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

회사 일정은 남이 보는 공유 시스템이고, 지운 일정은 되돌릴 손이 없다. 그래서 **넣기 · 지우기는 그 한 건을 사람에게 보이고 「네」를
받은 뒤에만 부른다.** 고치기 · 지우기는 대화의 확인으로만 한다. 무엇을 넣을지 · 무엇이 급한지 같은 판단은 여기 없다.

자주 쓰는 길은 그대로 친다 — 첫 부름이 일하는 부름이 되게. 날은 「오늘 · 내일 · 모레」나 날짜로 준다.

```bash
C="<이 스킬>/scripts/company_calendar.py"
python -X utf8 -I "$C" show <첫날> <끝날>                                         # 며칠 치 내 일정(둘 다 든다) — 하루면 끝날을 뺀다
python -X utf8 -I "$C" show <날> --who <이름> --who <이름> --free 60 --hours 13:00-18:00   # 나와 그분들이 다 비는 때 — 일정함을 공유받은 분만
python -X utf8 -I "$C" show <첫날> <끝날> --people-file <people.json> --free 60   # 주소록이 찾은 사람들로 — 공유받지 않은 분이 끼면 이 꼴(--who 는 종료 2)
python -X utf8 -I "$C" preview --title "<제목>" --start "<날> 15:00" --end "<날> 16:00"   # 넣을 판 · key — 「네」 뒤 add …같은 값… --confirm <key>
python -X utf8 -I "$C" preview --title "<제목>" --due "<날>"                      # 기한 알림 — 자리를 손이 찾는다 · add 는 답의 start · end 로
python -X utf8 -I "$C" preview --handle <show 의 handle> --start "내일 10:00"       # 한 건 옮기기 — 「네」 뒤 edit …같은 값… --confirm <key>
python -X utf8 -I "$C" teams-meeting --title "<제목>" --start "<날> 15:00" --end "<날> 16:00" --people-file <people.json>   # 영상 회의 창 — 보내기는 사람이
python -X utf8 -I "$C" --help                                                      # 그 밖의 지도 — 출발 × 바꿀 것 × 끝 · 읽기와 인자 · 오늘 날짜
```

## 어느 출발을 언제 — 한 번 부름이 일정 한 건을 한 번 다룬다

- 「…에 일정 넣어 줘」 → 새 일정(`preview` → `add`). 장소 · 비공개 · 하루 종일 · 중요도 같은 부름에 준다. 사람 말 하나에 넣을 것이
  여럿이면 건마다 보이고 사람이 고른 것만 넣는다 — 함께 고른 둘째 건부터 `--alongside`(앞 건 preview 답의 `alongside`)
- 「○일까지 · 금요일 5시까지」 같은 기한 → `preview --due <날>[ HH:MM]`. 하루 종일로 넣지 않는다
- 「그 일정 제목 · 장소 바꿔 줘 · 4시로 옮겨 줘」 → `show` 가 보인 그 줄의 `handle` 로 `preview --handle …` → `edit`
- 「그 일정 지워 줘」 → `show` 가 보인 그 줄의 `handle`(`delete`)
- 「일정 보여 줘」 → `show`, 「둘 다 비는 때」 → `show <날> --who <이름의 일부> --free <분>`(아래 「답을 읽는 법」). 사람을 다른 손이
  이미 찾았으면 그 사람 파일(주소록의 people.json)을 `--people-file` 로 그대로 준다 — 이름을 옮겨 적지 않는다
- 「그 회의 채팅에 뭐 올라왔어」 → 스킬 company-teams 의 `rooms --topic <제목의 낱말>` — 회의방은 일정과 같은 제목으로 선다
- 「그 회의 어디서 해 · 누가 와 · 설명 뭐야 · Teams 링크」 → 그 줄의 `id` 로 `event <id>`. 「○○ 잡힌 일정 · 설명에 ○○ 든 회의」 → `find`
- 「월요일 휴일이야」 → `show <그날>` 의 `holidays`
- 「○○ 님들과 영상 회의 잡아 줘」 → `teams-meeting` — 채운 Teams 회의 예약 창을 사람 화면에 띄운다. 보내기는 사람이 Teams 에서 누르니
  띄우기 전에 「네」를 받지 않는다. 사람은 주소록의 사람 파일로, 때는 `show --free` 의 `start` · `end` 로 준다. 회의실까지 드는 회의는 이
  창을 쓰지 않는다(스킬 company-meeting-room)
- 「메일에 온 약속 일정에 넣어 줘」 → 메일 속 날짜 가운데 무엇이 사람의 약속인가는 `references/mail-promises.md` 가 가른다 — 넣는 꼴과
  끝 시각은 이 글의 줄을 따른다

## 넘지 않는 선 — 손이 지키고, 확인할 때 말로도 보인다

- **넣기는 `preview` 로 보이고, 「네」 뒤에 같은 값과 그 `key` 로 `add`** 한다. 보일 것 — 제목(잘린 꼴 그대로) · 날과 요일 ·
  시각 · 설명 · 겹치는 일정(`clash`). `already` 가 차 있으면 넣지 않는다고 말하고 멈춘다
- 확인할 때 함께 말한다 — 「내 일정함에만 들어가고 참석자는 없어 누구에게도 알림이 안 갑니다」와 공개 범위(`visibility`) — 공개면
  「다른 분이 제목을 볼 수 있습니다」, 비공개면 「다른 분께는 바쁜 때로만 보입니다」. 하루 종일이면 첫날 · 끝날(`day` · `last_day`)을
  요일과 함께 보인다
- **고치기는 `preview --handle` 의 `was` · `becomes` · 새 시각의 `clash` 를 보이고, 「네」 뒤에 같은 값과 그 `key` 로 `edit`** 한다
- 끝 시각을 사람이 안 말했으면 지어 넣지 말고 「1시간으로 넣을까요」처럼 묻는다
- **지우기는 `show` 가 보인 그 줄의 `handle` 로만** 한다. 날 · 시각 · 제목을 보이고 「지우면 되돌릴 수 없습니다」를 붙여 묻는다. 후보가
  둘 이상이면 고르게 묻는다

## 답을 읽는 법 — 모델이 짐작하기 쉬운 자리

- **요일로 말한 날은 모델이 정한다** — 어느 금요일인지는 맥락이 정한다(메일의 날짜 · 앞뒤 말). 손은 날짜만 받고, 요일 말이 오면 날짜 표를
  돌려줄 뿐이다. 확인에는 답의 `day` · `weekday` 를 「11월 13일(금)」처럼 드러내 사람이 바로잡게 한다
- 공유 줄(`calendar` 가 붙은 줄)은 누구 일정함인지 함께 말하고 `private` 이 참이면 「비공개」를 붙인다. `pending` 이 참이면 「참석 답
  전」을 붙인다 — 참석 답은 여기서 하지 않는다. `shared_failed` 에 오른 일정함은 못 읽었다고 알린다
- `event` 의 참석자 응답은 `accepted` 참석 · `declined` 불참 · `tentative` 미정 · `needsAction` 답 전이다. `holidays_failed` 가 서면
  공휴일을 못 읽었다고 알린다
- **남의 일정은 사람이 물을 때만 본다** — 「○ 팀장님 내일 일정」은 `show 내일 --who <이름의 일부>`(내 일정과 함께 온다), 「팀 사람들
  일정까지」는 `--shared`. 공유받은 일정함의 이름은 사람마다 달라 `calendars` 에서 본다
- **비는 때는 줄을 보고 셈하지 않고 `--free` 의 답을 쓴다** — 사람에게 함께 말할 것은 답의 `free` 칸의 말이 든다
