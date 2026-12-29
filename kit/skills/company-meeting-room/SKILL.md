---
name: company-meeting-room
description: "사내 회의실 예약 앱(MRS)에서 비는 회의실 · 예약 현황 · 내 예약을 보고, 예약을 넣고 · 고치고 · 취소할 때 부른다 — 「내일 3시에 회의실 잡아 줘」 · 「이 메일 받은 사람들로 회의 잡아 줘」 · 「그 예약 4시로 옮겨 줘」 · 「김과장도 넣어 줘」. 예약을 넣거나 바꾸면 참석자에게 회의 안내 메일이 간다. 회의실 없이 내 일정에만 남기는 일은 company-calendar 다."
---

# 회의실은 회의실 손으로 잡는다

<!-- drawn:fix-line · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 고치는 일 — 이 스킬의 동작을 고치거나 코드를 찾는 일이면 `scripts/README.md` 한 장만 읽는다. 글을 고칠 일인지 코드를 고칠 일인지, 어느 파일의 어느 값인지가 거기서 정해진다
<!-- /drawn:fix-line -->

<!-- drawn:head · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
> 회사 일 — 손대기 전에 회사 일 지도 `<이 스킬>/../company-work/MAP.md` 를 읽고 그 차례대로 간다(company-work 는 같은 스킬 자리에 선 이 스킬의 형제 폴더다)
!`python -X utf8 -I "${CLAUDE_SKILL_DIR}/../company-work/scripts/now.py" who 2>/dev/null`
<!-- /drawn:head -->

회의실 예약은 남이 보는 공유 시스템이고, 넣는 순간 참석자에게 회사 메일로 회의 안내(M365 일정 · 회의실 정책이 켠 Teams 링크)가 간다
— 고치면 바뀐 안내가, 취소하면 취소 안내가 간다. 그래서 **넣기 · 고치기 · 취소는 그 한 건을 사람에게 보이고 「네」를 받은 뒤에만
부르고, 한 건에 바꿀 것은 한 번에 모아 부른다** — 나눠 부르면 부를 때마다 안내가 간다. 사람이 그 한 건(날 · 시각 · 회의실 · 참석자)을 이미 보고 맡겼으면 그것이 「네」다: 다시 묻지 않고 넣은 뒤 결과를 보인다. 예약이 내는 안내와 사용자가 시킨
안내 메일은 다른 것이다 — 시킨 메일은 쓸지 되묻지 않고 짓는다(스킬 company-mail · 회의의 날 · 시각 · 곳 · 안건으로 글을 지어 임시저장까지).

자주 쓰는 길은 그대로 친다 — 첫 부름이 일하는 부름이 되게. 요일로 말한 날(「금요일」 · 「다음 주 화요일」)이 어느 날인지는 말한 맥락으로 정해 날짜로 준다 — 손은 고르지 않는다.

<!-- drawn:meeting-path-block · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
```bash
# 회의 하나 — 참석자 && 다 비는 때 → 빈 방 → 미리 보기. 어느 방 · 어느 때는 모델이 고르고, 넣기(book)는 사람의 「네」 뒤에만
D="<이 스킬>/../company-directory/scripts/directory.py"
C="<이 스킬>/../company-calendar/scripts/company_calendar.py"
M="<이 스킬>/../company-meeting-room/scripts/meeting_room.py"
python -X utf8 -I "$D" find --name "<이름>" --name "<이름>" --out <폴더> && python -X utf8 -I "$C" show <날> --people-file <폴더>/people.json --free 60 --hours 13:00-18:00
                                                                               # 참석자 → <폴더>/people.json · 나와 참석자가 다 비는 때
python -X utf8 -I "$M" free --start "<날> 15:00" --end "<날> 16:00" --people 6   # 그때 빈 회의실 — 「늘 쓰던 곳」 이면 --favorites(없으면 전부에서)
python -X utf8 -I "$M" preview --room <free 의 id> --title "<제목>" --start "<날> 15:00" --end "<날> 16:00" --people-file <폴더>/people.json
                                                                               # 「네」 뒤 book …같은 값… --confirm <key>
```
<!-- /drawn:meeting-path-block -->

```bash
python -X utf8 -I "$M" free --start "<날> 13:00" --end "<날> 18:00" --minutes 60 --people 3   # 때가 뭉뚱그려졌으면 — 그 구간 안에서 60 분 넘게 비는 방과 비는 때
python -X utf8 -I "$M" preview --id <mine 의 id> --start "내일 10:00"                 # 옮기기 — 「네」 뒤 change …같은 값… --confirm <key>
python -X utf8 -I "$M" --help                                                          # 그 밖의 지도 — 출발 × 바꿀 것 × 끝 · 읽기와 인자 · 오늘 날짜
```

답은 표준 출력의 JSON 하나다. 실패하면 `message` 의 「다음: …」 대로 간다.

## 어느 출발을 언제 — 한 번 부름이 예약 한 건을 한 번 다룬다

- 「회의실 잡아 줘」 → 새 예약(`preview` → `book`)
- 「그 예약 옮겨 줘 · ○○ 님 넣어 줘」 → 내가 주관한 예약 한 건 `--id`(`preview` → `change`), 「취소해」 → `mine` 이 보인 그 줄(`cancel`)
- 「같은 사람들로 또 잡아 줘」 → 예약 본뜨기 `--copy`(`preview` → `book`)
- 「다음 주 내내 · 금요일까지 날마다 잡아 줘」 → 새 예약 · 본뜨기에 `--until <끝 날>` — 업무일마다 한 회차다. 「매주 화요일」처럼
  주기가 있는 반복은 앱에 없다 — 한 회차씩 잡을지 화면에서 하실지 여쭌다
- 「그 반복 예약 전체 제목 · 참석자 바꿔 줘 · 다 취소해」 → 회차 하나의 id 로 `--series`(`preview` → `change` · `cancel`)
- 「비는 회의실 · 현황 · 내 예약」 → 읽기 `free` · `day` · `mine`, 회의실 이름을 모르면 `rooms`. 「늘 쓰던 회의실」이면
  `rooms` · `free` 에 `--favorites`
- 「즐겨찾기에 넣어 줘 · 이 사람들 그룹으로 저장해 줘 · 그 그룹 지워 줘」 → 내 설정 `prefs`(보기) · `pref`(하나씩 바꾸기). 남에게 알림은
  안 가지만 바꾸기 전에 사람에게 확인받는다

## 참석자는 주소록으로 정한다

- 이름으로 들은 사람 — `find --name`(위 블록)
- 「이 메일 받은 사람들」 — 지난 메일의 받는 사람은 `find --last <그 메일의 unid> --out <폴더>` 로 명단을 보이고, 그 끝 줄이 대는 주소 파일을 다 `--to-file`
  로 그대로 준다
- 「○○ 부서 사람들 · 리더들」 — `find --dept … --out <폴더>` 로 명단을 보이고, 그 끝 줄이 대는 사람 파일을 `--people-file` 로 그대로 준다
- 잡아 둔 회의에 더하고 빼기는 그 사람만 준다(`--add-to` · `--drop-to`) — 있던 참석자는 그대로다
- 「우리 팀으로 잡아 줘」처럼 내 참석자 그룹을 말하면 `--group <그룹 이름>` — 그 그룹 사람을 있던 참석자에 더한다. 그룹을 저장할 사람도
  위처럼 `find` 로 정해 `pref --save-group <이름> --people-file …` 로 준다

## 넘지 않는 선 — 손이 지키고, 확인할 때 말로도 보인다

- **넣기 · 고치기는 `preview` 로 보이고, 「네」 뒤에 같은 값과 그 `key` 로 `book` · `change`** 한다. 보일 것 — 날과 요일(반복이면
  `occurrences` 의 회차 날 전부 · 반복 전체면 `series` 의 회차 수와 날) · 시각 ·
  회의실(회사 · 지역 건물 층) · 제목 · 참석자 전원 · `notes`. 고치기는 `was`(지금 꼴)와 바뀐 꼴을 나란히, 새로 안내가 갈 분(`joining`)과 취소
  안내가 갈 분(`leaving`)을 함께 보인다
- **취소는 `mine` · `day` 가 보인 그 줄을** 날 · 시각 · 회의실 · 제목 · 참석자와 함께 보이고 「취소하면 참석자께 취소 안내가 갑니다」를 붙여
  묻는다. 「네」 뒤에 그 줄의 `key` 로 `cancel` 한다. 반복 전체 취소는 `preview --series` 의 회차를 다 보이고 묻는다
- **어느 회의실인지는 모델이 고른다** — 사람이 방을 안 짚었으면 그 시각에 빈 곳(`free`) 가운데 이 회의에 맞는 한 곳을 골라, 고른 까닭 한 줄과 함께 보인다. 고를 재료는 셋이다 — 지난 내 예약(`mine <지난 날> <오늘>` — 늘 잡던 건물 · 층), 나와 참석자의 근무지(스킬 company-directory 의 사람 줄 · 나는 `--me`), 인원(`--people`). 참석자의 근무지가 갈리면 모이는 회의인지 영상 회의인지부터 가른다 — 회의실 없이 하는 영상 회의면 방을 잡지 않고 스킬 company-calendar 의 `teams-meeting` 으로 채운 Teams 회의 예약 창을 띄운다. 재료로도 못 고를 때만 빈 곳을 보여 고르시게 한다
- **새로 잡는데 끝 시각을 사람이 안 말했으면** 메일의 말 · 같은 회의의 지난 예약에서 찾고, 없으면 한 시간으로 잡아 미리 보기를 보이며 끝은 그렇게
  잡았다고 말한다 — 따로 묻지 않는다. 그 판을 본 「네」가 확인이다
- 넣은 예약의 `id` · `key` 는 사람에게 안 보이고 대화 속에 들고 간다

## 답을 읽는 법

- **「그 회의 채팅 봐 줘」** — 예약으로 선 회의방은 「[회의실 예약] 제목」 이름이다. 스킬 company-teams 의 `rooms --topic` 으로 찾는다
- **「Teams 링크 알려 줘」** — `mine` 의 그 줄의 `teams`(`link` · `meeting_id` · `passcode`)를 그대로 전한다. 줄에 `teams` 가 없으면
  링크가 안 붙은 회의다. `day` 의 남의 줄은 `teams` 가 참일 뿐 링크를 안 낸다 — 부름받은 회의면 `mine` 에 있다
