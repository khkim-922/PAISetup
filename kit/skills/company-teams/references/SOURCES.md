# Teams 채팅 손 — 잰 것과 코드로 읽은 것

## 원천

- 새 Teams 앱(패키지 `MSTeams_8wekyb3d8bbwe`)은 WebView2 프로필 `WV2Profile_tfw` 의 IndexedDB 에 채팅을 받아 둔다. 손이 읽는 폴더는
  `https_teams.microsoft.com_0.indexeddb.leveldb` 하나다. 곁의 `…sharepoint.com…` 폴더는 파일 쪽 캐시라 안 읽는다
- 앱이 돌 때 `LOCK` 은 앱이 쥐어 못 연다 — 테이블과 로그만 읽어도 지장이 없다. 한 판을 다 푸는 데 10 초 남짓 걸린다(메시지 2 만
  줄 · 테이블 약 60MB 의 PC). 새로 온 글은 테이블로 가기 전 `.log` 에 먼저 앉는다
- 앱이 이 PC 에 받아 둔 대화까지만 든다 — 앱을 처음 깐 무렵부터 쌓이고, 다른 PC 에서만 본 대화 · 앱이 안 내려받은 옛 대화는 없다

## 꼴 — 실물 캐시에서 잰 것

- 테이블(`.ldb`)은 LevelDB 꼴 그대로다: 꼬리 48 바이트(메타 색인 · 색인 블록 자리 · 매직), 블록 끝의 종류 바이트(0 그대로 · 1 Snappy)와
  CRC 4 바이트, 블록 안의 앞 공유 열쇠와 재시작 표. 로그(`.log`)는 32KB 블록 · 7 바이트 머리(CRC · 길이 · 조각 종류)의 레코드를 이은
  쓰기 묶음이다
- 값은 V8 직렬화 객체다. 칸 이름은 한 바이트 글자(`0x22 <길이> <이름>`)로 서고, 값은 한 바이트 글자(`0x22`) · 두 바이트 글자(`0x63`, 한글이
  든 글은 이쪽) · double(`0x4e`)로 온다. 두 바이트 글자 앞에는 짝수 자리를 맞추는 깔기 바이트 `0x00` 이 끼기도 한다
- 메시지 한 줄의 칸 — `clientMessageId` · `conversationId` · `messageType`(`RichText/Html` · `Text` · `ThreadActivity/…` · `Event/Call`) ·
  `threadType`(`chat` · `meeting` · `space`) · `originalArrivalTime`(epoch 밀리초 double) · `imDisplayName`(보낸 사람) · `content`(HTML) ·
  `version`(밀리초 시각을 **글자**로) · `isSentByCurrentUser`(이 PC 의 사용자가 보낸 글이면 참 `T`)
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

- Microsoft Graph 로 읽기 — 회사 테넌트에서 사용자 본인이 동의할 수 있는 읽기 권한은 `Chat.ReadBasic`(방 목록 · 참여자)까지다. `Chat.Read`
  와 `lastMessagePreview` 펼치기는 관리자 승인 창이 뜬다. 내용이 안 오는 길이라 읽기는 캐시만 쓴다
- 딥 링크의 `message=` — 이미 있는 1:1 방의 입력칸에는 글이 안 채워진다. 글은 입력칸에 글자로 넣는다

## 보내기 · 답장 — Microsoft Graph

회사 PC 에서 잰 것(「나에게 채팅」에 보내고 답장했다):

- 위임 권한 `ChatMessage.Send` 는 사용자 본인 동의로 선다. PowerShell 모듈 `Microsoft.Graph.Authentication` 의
  `Connect-MgGraph -Scopes ChatMessage.Send -ContextScope CurrentUser` 로 한 번 로그인하면 새 프로세스가 창 없이 붙는다(4.5 · 1.1 · 0.6 초).
  로그인 창은 보이는 창이 있는 프로세스에서만 뜬다
- `POST /chats/{방 열쇠}/messages` 와 `/chats/{방 열쇠}/messages/replyWithQuote` 가 201 과 새 글의 `id` 를 낸다. 방 열쇠는 캐시의 방 열쇠
  그대로다(`48:notes` 도). 답장의 `messageIds` 에 드는 글 id 는 캐시의 `originalArrivalTime` 이다 — `clientMessageId` 가 아니다
- 보낸 글은 1 분 안에 캐시에 내 글로 앉는다. 창 · 포커스는 안 움직인다

모듈 소스에서 읽은 것(microsoftgraph/msgraph-sdk-powershell):

- 모듈은 429 · 503 · 504 를 스스로 세 번까지 다시 보낸다 — `Set-MgRequestContext -MaxRetry 0` 으로 끈다
- 저장된 로그인으로 못 붙으면 같은 명령이 로그인 창으로 넘어간다 — 창 없이 부르는 쪽이 시한을 재야 한다

집 PC 에서 가짜 모듈로 잰 것 — 실물 PowerShell 5.1 이 한글 · 줄바꿈 · `<` · `&` · `"` · 이모지가 든 본문을 그대로 넘기고, 응답 429 · 503 ·
400 · 401 · 끊김 · 시한 · 모듈 없음이 손의 상태 낱말로 갈린다.

## 답장의 꼴 — 실물 캐시에서 잰 것

- 답장의 `content` 는 `<blockquote itemtype="http://schema.skype.com/Reply" itemid="<원글의 originalArrivalTime>">` 하나를 든다. 앱으로 단
  답장은 그 안에 보낸 이 · `itemprop="preview"` 의 원글 미리보기가 있고, API 로 단 답장은 상자가 비고 뒤의 글이 `<p>` 에 안 싸인다
- `itemid` 는 잰 답장 351 개에서 다 원글의 `originalArrivalTime` 과 같았다. 상자가 글 머리에 없는 답장이 14 개였다

## 꾸밈 · 그림 · 파일 · 언급 · 첫 글 — 공식 문서에서 읽은 것

회사에서는 아직 안 재 봤다. 문서는 2026-12-24 에 읽었고 주소는 `https://learn.microsoft.com/graph/api/<이름>?view=graph-rest-1.0` 이다.

- 글(`chatmessage-post`) — 본문은 `contentType: html`. 코드 덩이는 `<codeblock class="plaintext"><code>`. 표(`<table>`)를 든 채팅 글의 보기는
  문서에 없다
- 그림(같은 문서) — `hostedContents` 에 `@microsoft.graph.temporaryId` · `contentBytes` · `contentType` 을 싣고 본문은
  `<img src="../hostedContents/<그 id>/$value">` 로 가리킨다. 위는 4 MB 다 — 손은 요청에 실리는 base64 의 크기를 다 더해 견준다
- 파일(같은 문서) — `attachments` 의 `id` 는 올린 파일 eTag 안의 GUID, `contentType` 은 `reference`, `contentUrl` 은 `webDavUrl`(골라 달라고 해야
  온다)이고 본문의 `<attachment id="…">` 가 자리를 잡는다. 공유 링크를 `contentUrl` 로 주는 꼴도 문서에 있다
- 답장(`chatmessage-replywithquote`)의 `replyMessage` 에 첨부를 실은 보기는 없다
- 언급(같은 문서) — `mentions` 의 `mentioned.user` 에 `id` · `displayName` · `userIdentityType: aadUser`, 본문에 `<at id="…">`. 보기는 `mentionText` 와 `displayName` 이 같다 —
  손은 `mentionText` 와 본문을 사람이 부른 이름으로, `displayName` 을 온 이름으로 준다
- 1:1 방(`chat-post`) — 이미 있으면 있는 방을 낸다. `user@odata.bind` 는 사용자 주 이름(회사 메일)도 받는다
- 올리기(`driveitem-put-content`)는 250 MB 까지고 같은 이름은 기본이 덮어쓰기다(`resources/driveitem`) — 주소에
  `@microsoft.graph.conflictBehavior=fail` 을 주고, 겹친다는 답(409)이면 때를 단 새 폴더에 그 이름 그대로 올린다
- 열어 주기 — 사람마다(`driveitem-invite`), 안 되면 회사 안 링크(`driveitem-createlink` 의 `scope: organization`). 방 사람은 `chat-list-members`
- 받기 — `shares-get` 의 `u!<base64url>` 뒤에 `/driveItem/content`
- 이 일들의 위임 권한(`Files.ReadWrite` · `Chat.ReadBasic` · `Chat.Create`)은 문서로는 관리자 승인이 안 드는 것이다 — 회사 테넌트가 본인 동의를
  열어 두었는지는 `login --for` 가 가른다
- Teams 의 위(`https://learn.microsoft.com/microsoftteams/limits-specifications-teams`) — 글 하나 100 KB 남짓(그림 빼고) · 글 하나에 파일 10 개

집 PC 에서 실물 PowerShell 5.1 에 가짜 모듈과 가짜 서버를 물려 잰 것 — `[ ]` · `#` · `%` 가 든 한글 파일 이름이 그대로 올라가고, 폴더가 없으면
짓고, 같은 이름은 새 폴더에 제 이름 그대로 서고, 3 MB 그림을 실은 줄이 통째로 간다. 사람마다의 권한을 거절하면 회사 안 링크로 물러난다. 클립보드는 글 · HTML ·
그림을 도로 놓는다.

## 글에 붙은 파일 — 남이 공개한 꼴에서 읽은 것

`https://github.com/lxndrblz/forensicsim` 의 풀이 코드와 표본(2021 년 앱)에서 읽었다. 이 회사의 캐시에서는 안 재 봤다.

- 메시지의 `properties.files` 는 JSON 목록을 담은 글자다 — `fileName` · `title` · `objectUrl` · `fileInfo.fileUrl`(· `shareUrl`). 손은 있는 칸만 읽고,
  못 읽으면 `no_text` 로 센다
- 보낸 사람의 `creator` 는 `8:orgid:<계정 id>` 다 — 언급에 드는 id 는 여기서 온다. 1:1 방은 방 열쇠에도 두 사람의 id 가 든다

## 지우기 — 웹 Teams

회사 PC 에서 잰 것:

- 새 프로필의 접은 Edge 로 `https://teams.microsoft.com/v2/` 를 열면 입력 없이 로그인된다. 닿는 호스트는 프록시 주소(`….mcas.ms`)라
  호스트를 못 박지 않는다. 켜지면 최근 방 하나가 스스로 열린다
- 방 목록의 줄은 `[role="treeitem"]` 이고 「나에게 채팅」은 이름에 `(나)` 가 든다. 누르면 열린다
- 글은 `[data-mid="<글 id>"]` 다. 거기에 `contextmenu` 사건을 주면 메뉴가 뜨고 삭제는 `[data-tid="message-actions-delete"]` 다

집 PC 에서 가짜 화면으로 잰 것:

- 접은 창은 `visibilityState` 가 `hidden` 이고 그리기가 멎어 넘기기 사건이 안 온다. `Emulation.setFocusEmulationEnabled` 를 켜면 접은 채로
  돈다. 앞 창은 안 바뀐다
- 창은 `Target.createTarget` 에 `windowState: minimized` 를 주어 처음부터 접어 만들 때만 보통 크기로 안 스친다. 만든 뒤 접거나, 화면 밖 자리(`left` · `top`)를 주면 보통 창이 한 번 선다. `hidden` 화면은 창이
  아예 없지만 크기를 줘도 그리기가 안 돈다(Edge 159). 접은 창도 작업 표시줄에는 도는 동안 서고, 그 화면이
  스스로 여는 창(`window.open`)은 보통 크기로 사람 앞에 선다. 그래서 그 Edge 의 창을 뜨는 대로 감춘다(`teams_unseen.py`) — 감춘 채로도 포커스 흉내만 켜 두면 그리기 · 넘기기 · 누르기 · 파일 칸 넣기가 다 돈다(`ShowWindow` 의 `SW_HIDE`)
- `teams_web.js` 가 확인 상자가 뜨는 꼴 · 안 뜨는 꼴 · 화면만 지우고 서버가 거절하는 꼴 · 방이 여럿 걸리는 꼴 · 글이 다른 꼴을 가린다

## 창 — 새 Teams 에서 잰 것

- `msteams:/l/chat/<방 열쇠>/conversations` 로 그 방이 열리고 입력칸에 포커스가 선다. 창 제목은 `채팅 | <방 이름> | Microsoft Teams` 꼴이다
- 「나에게 채팅」의 방 열쇠는 `48:notes` 이고 방 레코드가 없다. 창 제목은 `채팅 | <내 이름>(나) | Microsoft Teams` 꼴이다
- 캐시에는 방이 아닌 `48:` 자리도 있다 — `48:drafts` · `48:mentions` · `48:notifications` · `48:threads` · `48:calllogs`. `48:drafts` 에는 입력칸에
  치다 만 글이 토막마다 내가 보낸 글(`isSentByCurrentUser`)로 선다. 거기로는 글을 못 올린다(나머지 넷의 글이 어떤 꼴인지는 안 쟀다)
- 창 제목의 이름과 캐시의 이름은 빈칸 수가 다를 수 있다
- 입력칸은 UI Automation 의 Edit 이고 `AutomationId` 가 `new-message-` 로 시작한다. 비어 있으면 TextPattern 이 안내 글(칸의 이름)을 낸다
- UIA 의 `SetFocus` 는 입력칸이 키보드 포커스를 가졌다고 답해도 편집기에 캐럿을 두지 않을 때가 있다 — 그때는 글자 메시지 · 타건이 다
  사라진다(단체방에서 잼). 칸 가운데를 한 번 누르면 든다
- 입력칸에서 Enter 는 전송, Shift+Enter 는 줄바꿈이다
- 글은 타건(`SendInput` 의 유니코드 키)이 아니라 입력칸 창에 글자 메시지(`WM_CHAR`)로 부친다 — 타건은 끝 바이트가 `0x54` 인 글자(더 ·
  커)가 키보드 훅을 지나며 `T` 로 깨졌다

## 안 잰 것

- 보내기 로그인이 PC 를 다시 켠 뒤 · 며칠 뒤에도 창 없이 서는지 — 끊기면 손이 `login` 을 말한다
- 「나에게 채팅」이 아닌 방에 보내기 · 남의 글에 답장 달기
- 웹 Teams 에서 삭제를 누른 뒤의 흐름(확인 상자가 뜨나 · 지운 자리가 어떤 꼴로 남나) — 손은 「삭제」 단추 하나뿐인 상자만 누르고, 새로 연
  화면에서 글이 없어진 것을 봐야 지웠다고 말한다
- 웹 Teams 에서 「나에게 채팅」이 아닌 방 열기 · 옛 글까지 넘겨 올라가기 — 방이나 글을 못 가리면 아무것도 안 누른다
- `--disable-sync` 를 준 새 프로필에서도 웹 Teams 가 입력 없이 로그인되는지 — 이 스위치가 없으면 새 프로필이 동기화를 묻는 창을 앞에
  띄운다(ep-login 의 SOURCES)
- 회사 테넌트가 파일 · 새 방의 허락을 본인 동의로 여는지, 표 · 인용 · 구분선 · 그림 · 파일 상자 · 짧은 이름의 언급이 Teams 화면에 제 꼴로 서는지, 답장에 실은 파일이 붙는지
- `draft --file` 로 붙여 넣은 파일이 새 Teams 의 입력칸에 서는지와, 손이 그것을 알아보는지(못 보면 `unseen` 으로 말한다)
- Teams 앱이 크게 판을 바꿀 때 칸 이름 · 꼴이 바뀌는지 — 바뀌면 손이 종료 4 로 멈춘다(0 건으로 넘기지 않는다)
- 지운 · 고친 메시지의 표지 칸 — 실물에서 지운 메시지 표본을 아직 못 봤다. 고친 글은 `version` 이 큰 판이 이긴다
- 카드 메시지의 글 — 지금은 `content` 의 HTML 을 글자로만 푼다

## 에이전트의 이름으로 올리기 — 봇 서버(Bot Connector)

회사 PC 에서 단체방 하나와 1:1 에 잰 것:

- 토큰은 회사 테넌트의 주소(`login.microsoftonline.com/<테넌트>`)에서만 나온다. `botframework.com` 주소는 `AADSTS700016` 이다 — 이 회사 전용 앱이라서다
- `smba.trafficmanager.net/<apac | kr | teams | amer>/v3/conversations/<방>/members` 는 네 주소가 다 200 이다. 방마다 주소를 받아 둘 필요가 없다
- 단체방에 글 · 링크 · 언급 올리기는 201, 올린 글 지우기(`DELETE activities/<id>`)는 200 이고, 캐시에는 에이전트가 보낸 이로 선다. 답이 Teams 화면에 에이전트의 이름과 아이콘으로 서는 것을 사람이 봤다

집 PC 에서는 가짜 봇 서버로, 갔는지 모르는 글(502 · 끊김)은 다시 안 보내고 거절된 글(400 · 403 · 토큰 거절)은 켠 사람에게만 알리는 것을 봤다.
