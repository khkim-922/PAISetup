# Teams 채팅 손 — 잰 것과 코드로 읽은 것

## 원천

- 새 Teams 앱(패키지 `MSTeams_8wekyb3d8bbwe`)은 WebView2 프로필 `WV2Profile_tfw` 의 IndexedDB 에 채팅을 받아 둔다. 손이 읽는 폴더는
  `https_teams.microsoft.com_0.indexeddb.leveldb` 하나다. 곁의 `…sharepoint.com…` 폴더는 파일 쪽 캐시라 안 읽는다
- 앱이 돌 때 `LOCK` 은 앱이 쥐어 복사가 안 된다 — 그것만 빼고 떠도 읽는 데 지장이 없다. 뜨는 데 1 초가 안 걸리고, 한 판을 다 푸는 데
  10 초 남짓 걸린다(메시지 2 만 줄 · 테이블 약 60MB 의 PC)
- 앱이 이 PC 에 받아 둔 대화까지만 든다 — 앱을 처음 깐 무렵부터 쌓이고, 다른 PC 에서만 본 대화 · 앱이 안 내려받은 옛 대화는 없다

## 꼴 — 실물 캐시에서 잰 것

- 테이블(`.ldb`)은 LevelDB 꼴 그대로다: 꼬리 48 바이트(메타 색인 · 색인 블록 자리 · 매직), 블록 끝의 종류 바이트(0 그대로 · 1 Snappy)와
  CRC 4 바이트, 블록 안의 앞 공유 열쇠와 재시작 표. 로그(`.log`)는 32KB 블록 · 7 바이트 머리(CRC · 길이 · 조각 종류)의 레코드를 이은
  쓰기 묶음이다
- 값은 V8 직렬화 객체다. 칸 이름은 한 바이트 글자(`0x22 <길이> <이름>`)로 서고, 값은 한 바이트 글자(`0x22`) · 두 바이트 글자(`0x63`, 한글이
  든 글은 이쪽) · double(`0x4e`)로 온다. 두 바이트 글자 앞에는 짝수 자리를 맞추는 깔기 바이트 `0x00` 이 끼기도 한다
- 메시지 한 줄의 칸 — `clientMessageId` · `conversationId` · `messageType`(`RichText/Html` · `Text` · `ThreadActivity/…` · `Event/Call`) ·
  `threadType`(`chat` · `meeting` · `space`) · `originalArrivalTime`(epoch 밀리초 double) · `imDisplayName`(보낸 사람) · `content`(HTML) ·
  `version`(밀리초 시각을 **글자**로)
- 같은 메시지가 여러 테이블에 판마다 남는다 — 한 판에 메시지 레코드가 2 만 남짓, 그 가운데 글이 든 줄이 거의 전부였다
- 방 레코드 — `rosterSummary` 를 든 값이다. 방 열쇠는 `19:` 로 시작하는 `id` 칸, 회의방 · 단체방 이름은 `topic`, 참여자 이름은 되풀이되는
  `displayName` 이다. 1:1 방의 레코드는 상대 한 사람만 든다. 방 레코드가 없는 방(앱이 목록을 아직 안 받은 방)은 보낸 사람으로 참여자를 세운다
- 방 열쇠 꼴 — 1:1 `19:<사람>_<사람>@unq.gbl.spaces` · 단체 `19:<…>@thread.v2` · 회의 `19:meeting_<…>@thread.v2`. Graph 의
  `/me/chats` 가 내는 `id` 와 같은 꼴이다

## 다른 손과 맞닿는 사실

- 회의실 예약 앱으로 잡은 회의와 Teams 회의는 같은 제목의 회의방이 선다 — 회의실 예약이면 제목 앞에 「[회의실 예약] 」이 붙는다(Graph
  `/me/chats` 의 `topic` 과 캐시의 `topic` 이 같았다)
- Teams 표시 이름은 「이름(영문)_직급_부서」 꼴이라 주소록의 이름과 같은 말로 걸린다

## 안 쓰는 길

- Microsoft Graph — 회사 테넌트에서 사용자 본인이 동의할 수 있는 것은 `Chat.ReadBasic`(방 목록 · 참여자)까지다. `Chat.Read` 와
  `lastMessagePreview` 펼치기는 관리자 승인 창이 뜬다. 내용이 안 오는 길이라 이 손은 캐시만 읽는다
- 보내기 — 손에 짓지 않는다. 캐시는 읽기 전용 사본이고, 보내는 길은 이 손의 몫이 아니다

## 안 잰 것

- Teams 앱이 크게 판을 바꿀 때 칸 이름 · 꼴이 바뀌는지 — 바뀌면 손이 종료 4 로 멈춘다(0 건으로 넘기지 않는다)
- 지운 · 고친 메시지의 표지 칸 — 실물에서 지운 메시지 표본을 아직 못 봤다. 고친 글은 `version` 이 큰 판이 이긴다
- 첨부 · 그림 · 카드 메시지의 글 — 지금은 `content` 의 HTML 을 글자로만 푼다
