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
- 방 레코드 — `rosterSummary` 나 `memberInfoForConversation` 을 든 값이다(상대가 먼저 연 1:1 방은 뒤의 것만 들고 서기도 한다 — 메시지 레코드는 둘 다 안 든다). 방 열쇠는 `19:` 로 시작하는 `id` 칸, 회의방 · 단체방 이름은 `topic`, 참여자 이름은 되풀이되는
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
- 로그인한 계정의 기록은 홈의 `.mg/mg.authrecord.json` 이다(계정 이름 · 테넌트 · 앱 번호 — 토큰은 윈도의 계정 관리자가 든다). `Connect-MgGraph` 는 까닭이 무엇이든 한 번 지면
  이 파일을 지우고([ConnectMgGraph.cs](https://github.com/microsoftgraph/msgraph-sdk-powershell/blob/v2.42.0/src/Authentication/Authentication/Cmdlets/ConnectMgGraph.cs) 의
  `catch` → `LogoutAsync`), 파일이 없으면 창 없이 붙어 보지 않고 바로 로그인 창으로 간다 — 상류 이슈 [#3940](https://github.com/microsoftgraph/msgraph-sdk-powershell/issues/3940).
  상류가 고친 판만 받게 되면 `teams_graph.py` 의 기록 돌려놓기를 걷는다
- 파일이 있는 채로 창에서 다른 계정으로 로그인하면 그 파일은 옛 계정 그대로다
- 망 · 로그인 서버가 잠깐 안 되면 윈도의 계정 관리자는 `IsRetryable` 이 참인 예외를 낸다([WamAdapters.cs](https://github.com/AzureAD/microsoft-authentication-library-for-dotnet/blob/main/src/client/Microsoft.Identity.Client.Broker/WamAdapters.cs)) —
  `WebException` 이 아니라, 그것만 보면 로그인이 끊긴 것으로 읽힌다
- 기록이 없어도 윈도에 든 계정(`PublicClientApplication.OperatingSystemAccount`)으로 창 없이 토큰을 받을 수 있다. 받아지면 그 계정으로 기록을 적어 모듈이 창 없이 붙게 한다(`teams_graph.ps1` 의
  `Use-WindowsLogin`). 기록의 칸은 [AuthenticationRecord.cs](https://github.com/Azure/azure-sdk-for-net/blob/main/sdk/core/Azure.Core/src/Identity/AuthenticationRecord.cs) 의 것이다. 회사 계정이 없는 집 PC 의 진짜 계정 관리자는 1 초 안에 「없다」고 답한다

집 PC 에서 가짜 모듈로 잰 것 — 실물 PowerShell 5.1 이 한글 · 줄바꿈 · `<` · `&` · `"` · 이모지가 든 본문을 그대로 넘기고, 응답 429 · 503 ·
400 · 401 · 끊김 · 시한 · 모듈 없음이 손의 상태 낱말로 갈린다.

허락 — 한 번 허락한 권한은 다음에 붙을 때 청하지 않아도 토큰에 함께 온다. 서버가 정한 동작이라고 모듈을 만든 쪽이 답했다([#587](https://github.com/microsoftgraph/msgraph-sdk-powershell/issues/587)).
`Get-MgContext` 의 `Scopes` 에 그것이 다 든다. 회사 PC 에서 `files` 는 기록이 없어 멈췄지만 청하니 바로 붙었다.

첨부 메뉴의 최근 파일 — `me/drive/recent` 는 답하지만 Teams 첨부(📎) 메뉴의 목록과 달랐고, `me/drive/root/search` 는 켠 사람의 OneDrive 것만 찾는다. 둘 다 「방에 공유된 파일」을 못 댄다.

## 클라우드 파일 — 회사 PC 에서 잰 것

- `POST search/query`(`driveItem`)는 내 OneDrive · 팀 사이트 · 다른 분 OneDrive 의 파일을 함께 찾는다. `Files.Read.All` 이나 `Sites.Read.All` 이 든다([권한 표](https://learn.microsoft.com/graph/api/resources/search-api-overview)). 둘 다 문서로는 본인 허락이다
- `GET drives/{드라이브}/items/{항목}/content` 로 팀 사이트 · 다른 분 OneDrive 의 파일을 받는다. 잠긴 파일은 잠긴 채 온다. PPT 와 엑셀은 스킬 drm-office-read 로 열렸고, `.pfile` 은 그 스킬이 확장자를 안 받는다
- `Files.ReadWrite` 로는 다른 분의 파일에 올리기가 403 이다. 내 파일은 올리면 판이 하나 늘고 앞 판이 남는다
- 잠긴 PPT 를 스킬 drm-office-read 의 `change_doc.ps1` 로 고치면 머리가 `DRMONE` 으로 바뀐다. 올린 뒤 서버가 PDF 로 바꾸기(`content?format=pdf`)를 406 으로 거절했다 — 원본은 200 이었다. 다시 받아 PC 에서 여는 것은 된다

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
- 받기 — `shares-get` 의 `u!<base64url>` 뒤에 `/driveItem/content`. 모듈(`InvokeMgGraphRequest.cs` 의 `ProcessResponseAsync`)은 `text/plain` 의 답을
  `-OutputType` 과 상관없이 글자로 낸다 — `-OutputFilePath` 와 `-StatusCodeVariable` 로 받으면 종류를 안 가린다
- 이 일들의 위임 권한(`Files.ReadWrite` · `Chat.ReadBasic` · `Chat.Create`)은 문서로는 관리자 승인이 안 드는 것이다 — 회사 테넌트가 본인 동의를
  열어 두었는지는 `login --for` 가 가른다
- Teams 의 위(`https://learn.microsoft.com/microsoftteams/limits-specifications-teams`) — 글 하나 100 KB 남짓(그림 빼고) · 글 하나에 파일 10 개

집 PC 에서 실물 PowerShell 5.1 에 가짜 모듈과 가짜 서버를 물려 잰 것 — `[ ]` · `#` · `%` 가 든 한글 파일 이름이 그대로 올라가고, 폴더가 없으면
짓고, 같은 이름은 새 폴더에 제 이름 그대로 서고, 3 MB 그림을 실은 줄이 통째로 간다. 사람마다의 권한을 거절하면 회사 안 링크로 물러난다. 클립보드는 글 · HTML ·
그림을 도로 놓는다.

## 글에 붙은 파일 — 남이 공개한 꼴에서 읽은 것

`https://github.com/lxndrblz/forensicsim` 의 풀이 코드와 표본(2021 년 앱)에서 읽었다. 회사 PC 의 캐시에서도 방 하나의 첨부마다 이름 · 날짜 · 링크가 나왔다. 문서함 링크는 이 칸에
없고 글 본문의 주소로만 선다.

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

## 회의 — 옵션 화면과 통화 글

회사 PC 에서 잰 것(옵션 화면은 내가 주최한 시험 회의 하나):

- 회의 옵션 화면은 `https://teams.microsoft.com/meetingOptions/?organizerId=<주최자 oid>&tenantId=<테넌트>&threadId=<19:meeting_…@thread.v2>&messageId=0&language=ko-KR`
  로 열린다. 웹 Teams 의 Edge 프로필로 열면 계정 고르기 화면(`login.microsoftonline.com`, `prompt=select_account`)이 한 번 서고, 계정 칸
  `.table[data-test-id="<upn>"]` 을 누르면 `teams.microsoft.com.mcas.ms/meetingOptions/…` 로 선다
- 내 oid · 테넌트는 웹 Teams 화면의 localStorage · sessionStorage 값 JSON 의 `"oid"` · `"tid"` 칸에 든다. 열쇠 이름의 GUID 짝(`<a>.<b>`)은
  차례가 섞여 있어 그것으로 가리면 둘이 뒤바뀐다
- organizerId 가 주최자의 것이 아니면 화면에 「모임 설정을 변경할 권한이 없습니다. 모든 변경 내용은 모임 이끌이에게 문의하세요.」만 선다(oid 와
  테넌트를 뒤바꿔 넣어 봄)
- 자동 녹음 · 전사 칸은 `#AutoRecordAndTranscribeMode`(`role="combobox"`, 이름 「자동으로 녹음/녹화 및 대화 내용 기록」, 탭 「녹음/녹화 및 대화 내용
  기록」)이고 회색이 아니다. 누르면 `[role="option"]` 넷이 서고 `data-tid` 로 가른다 — `AutoRecordingAndTranscription`(녹음/녹화 및 대화 내용
  기록) · `AutoTranscriptionOnly`(대화 내용 기록만) · `AutoRecordingOnly`(녹음만) · `Off`(꺼짐)
- 저장은 글자가 「저장」인 `button` 이고 값을 바꾸기 전에는 `disabled` 다. 누르면 몇 초 안에 다시 `disabled` 로 돌아가고 알림 글은 안 선다.
  화면을 다시 열면 고른 값이 남아 있다(꺼짐 → 대화 내용 기록만 → 꺼짐, 두 번 다)
- 손(`teams_web_options.js`)은 이 화면을 지은 가짜(칸이 탭 안에 든 꼴 · 늦게 값이 바뀌는 꼴 · 회색 · 칸 없음 · 저장이 안 먹는 꼴 · 계정 고르기)에서
  진짜 Edge 로 돌았다. 회사의 실물 화면에서는 아직 안 돌았다
- 화면이 옵션을 읽는 요청은 `GET https://teams.microsoft.com/api/mt/apac/beta/meetings/v1/options/<테넌트>/<주최자 oid>/<19_meeting_…@thread.v2>/0/`
  다(방 열쇠의 `:` 가 `_` 로 선다)
- 같은 화면의 `#CopilotMode`(Copilot 허용)는 관리자가 잠가 회색이다
- 통화 글(`Event/Call`)의 `content` 는 `<meetingDetails>` 안에 `organizerUpn` · `meetingType`(`Scheduled`) · `startTime` · `endTime`(UTC,
  `MM/DD/YYYY HH:MM:SS`) · `iCalUid` · `hasEphemeralTranscript` · `isRecapEnabled` 를, 그 곁에 `callEventType`(`callStarted` …) · `callId` ·
  `conversationStartTime` · `conversationUrl` · `partlist` 를 든다. 주최자는 UPN 으로만 서고 oid 칸은 없다
- 회의실 예약(MRS)으로 잡은 회의의 주최자는 서비스 계정이 아니라 사람 계정이다 — 캐시에 남은 MRS 회의 다섯(2026-11 ~ 12)의 `organizerUpn`
  이 모두 사람(셋)이었다. `meeting_room.py book` 으로 잡은 회의(2026-12-30)는 통화 글의 `organizerUpn` 이 예약한 사람이고, 그 사람이 옵션
  화면에서 켠 자동 녹화가 돌았다. 참가 링크는 `book` 의 답 줄에 이미 선다
- 옵션을 「녹음/녹화 및 대화 내용 기록」으로 켜 둔 회의는 첫 사람이 들어오자마자(예정 시각 전이어도) 녹화가 돈다 — `callStarted` 2 초 뒤
  `RichText/Media_CallRecording` `status="Initial"` 이 `<RecordingInitiatorId … isAutoRecording="True">` 를 달고 서고, 같은 때
  `RichText/Media_CallTranscript` 도 선다
- 녹화 글은 `Initial`(code 0) → 회의가 끝나면 `ChunkFinished`(code 202) → `Success`(code 200) 차례로 선다. `callEnded` 에서 `Success` 까지
  32 초(3 분 회의) · 64 초(2 분 회의)였다. `Success` 는 `<RecordingContent contentTypes="Recording+Transcript">` ·
  `<RecordingStorage type="MeetingOrganizerOneDrive">` 와 `<item type="…" uri="…">` 다섯을 든다 — `amsVideo` · `amsTranscript` ·
  `rosterevents`(`https://<지역>.asyncgw.teams.microsoft.com/v1/objects/<id>/views/…`) · `onedriveForBusinessVideo` ·
  `onedriveForBusinessTranscript`
- 전사를 켠 글(`RichText/Media_CallTranscript`)의 `content` 는 따옴표마다 백슬래시가 붙은 JSON(`{\"scopeId\":\"…\"`)이고 `callId` · `meetingOrganizerId`(`8:orgid:<주최자 oid>`) ·
  `storageId`(`<주최자 oid>@<테넌트>`) · `iCalUid` 를 든다 — 주최자의 oid 가 드는 글은 이것이다. 녹화 글의 통화 열쇠는 `<Id type="callId" value="…">`,
  상태는 `<RecordingStatus status="…" code="…">` 다. `SessionEndReason` 은 `Success` 에서도 `SessionStillOngoing` 으로 서서 끝 판정에 못 쓴다
- 같은 방에서 나갔다 다시 회의를 열면 `callStarted` · `callEnded` · 녹화 글 한 벌이 새 `callId` 로 또 선다(방 열쇠 · `iCalUid` 는 같다). 회의 하나를
  가리는 열쇠는 `callId` 다
- `callEnded` 의 `partlist` 는 들어온 사람마다 `<part identity="8:orgid:<oid>">` 와 `displayName` · `duration`(초)을 들고, 녹화 봇이
  `28:<id>`(`displayName` 빔)으로 한 줄 더 선다. 들어와 채팅만 한 사람도 여기 선다
- 전사는 웹 Teams 화면(`https://teams.microsoft.com/v2/`) 안에서 `amsTranscript` 주소를 `fetch(url, {credentials: 'include'})` 로 부르면
  `text/vtt` 로 온다. 큐마다 `<v <표시 이름>>…</v>` 로 말한 사람이 붙고(두 사람이 각자 마이크로 말한 회의에서 사람마다 갈렸다), 글은 라이브
  캡션이 고쳐 쓴 마지막 꼴이다. 토큰을 따로 받아 `Authorization: skypetoken=…` 을 붙이면 오히려 401 이다. 채팅으로 쓴 말은 전사에 안 든다
- `onedriveForBusinessTranscript` 주소는 `onedriveForBusinessVideo` 주소를 열어 선 SharePoint 화면(`*.sharepoint.com.mcas.ms`) 안에서
  상대 경로로 `fetch` 하면 `text/vtt` 로 온다(`?format=…` 을 붙이면 400). 다만 큐 머리가 `<callLegId>/<n>-0` 이고 `<v …>` 가 없어 말한
  사람을 모른다 — 전사는 `amsTranscript` 로 받는다

## 안 잰 것

- 워드 · 엑셀도 잠긴 채 고쳐 올리면 서버가 못 여는지, 웹 · 휴대폰 화면에서 실제로 어떻게 보이는지
- `Sites.Read.All` 을 받은 적 없는 동료의 계정에서 본인 허락만으로 받아지는지
- 묶음을 한 창에서 다 청했을 때 회사가 통째로 허락하는지, 하나를 막으면 창이 어떤 꼴로 서는지 — 손은 막히면 하나씩 다시 청한다
- 창 없이 붙은 답의 `Scopes` 에 다른 길로 받은 허락이 회사 PC 에서도 드는지 — 안 들면 이미 받은 허락에도 창이 한 번 스친다
- 문서함 화면의 「URL 복사」로 사람이 붙인 주소가 캐시에서 `ACTID=viewlink` · `OBJECTID` 를 그대로 드는지 — 못 알아보면 「링크」로 선다
- 남이 연 회의의 전사(`amsTranscript`)를 이 계정이 받을 수 있는지, 주최자가 「요약」 탭에서 내려받은 .vtt 가 `teams_vtt.parse` 가 읽는 꼴인지
- 일정 화면의 카드에 선 주최자 이름이 채팅의 내 표시 이름과 같은 말인지 · 진행 중이거나 반복인 회의의 카드 글이 잰 꼴과 같은지 — `teams_link.ahead` 가 이 글에서 때와 주최자를 읽고, 다르면 그 회의를 못 켠다
- 반복 회의의 카드에서 「편집」을 누르면 한 회차와 전체 가운데 무엇을 고칠지 묻는지 — 물으면 편집 양식이 안 서서 방 열쇠를 못 얻는다
- 참가 링크의 앞을 `msteams:` 로 바꾼 주소(`teams_open.py`)가 데스크톱 앱의 참가 화면을 여는지 — 긴 링크(`/l/meetup-join/…`)와 짧은 링크(`/meet/…?p=…`)로 저마다, 처음 부를 때 묻는 창이 서는지
- 캐시의 방 기록에서 `threadProperties.meeting` 의 `exchangeId` 가 손이 읽는 꼴(풀린 칸)인지 — 못 읽으면 `teams_link.room_of` 는 웹 Teams 로 간다
- 회의 옵션의 저장 요청 꼴 — 화면 안에서 `fetch` · `XMLHttpRequest` 를 감싸도 안 잡혔다
- 옵션을 「대화 내용 기록만」으로 켠 회의에도 `Media_CallRecording` `Success` 와 `amsTranscript` 가 서는지 — 잰 것은 「녹음/녹화 및 대화 내용
  기록」뿐이다
- 30 분 넘는 회의에서 `callEnded` 뒤 `Success` 까지의 틈 · 셋 넘게 말한 회의의 화자 가름
- 남이 주최한 회의의 옵션 화면이 무엇을 보이는지 — 손은 주최자 자리에 늘 내 계정을 넣고, 「권한이 없습니다」가 서면 주최자가 아니라고 읽는다
- 옵션 화면을 연 처음에 자동 기록 칸이 바로 보이는지, 탭을 눌러야 서는지와 그 탭의 요소 꼴 — 손은 칸이 안 보이면 그 글자의 탭을 눌러 본다
- 웹 Teams 의 storage 에 `"oid"` · `"tid"` 를 하나씩만 든 값이 내 계정의 것뿐인지 — 손은 처음 나온 짝을 내 계정으로 본다
- 두고 쓰는 Edge 프로필(`web-edge`)이 로그인을 물을 때 `login --for web` 이 띄운 창에서 로그인하면 그 뒤의 판이 창 없이 들어가는지 · 계정 고르기 화면이 옵션 화면에서 잰 꼴과 같은지
- 로그인 기록이 없을 때 윈도에 든 회사 로그인으로 적은 기록으로 모듈이 창 없이 붙는지 — 안 붙으면 지금까지처럼 창이 뜬다
- 남이 주최한 회의의 `amsTranscript` 가 받히는지, 막히면 어떤 값(401 · 403)이 오는지 — 손은 그 둘을 「주최자가 아니라 막혔다」로 읽는다
- 한 통화 안에서 기록을 껐다 다시 켜면 녹화 글과 전사가 몇 벌 서는지 — 손은 마지막 `Success` 글의 전사 하나를 받는다
- 전사의 0 초가 어느 때인지 — 기록이 돌기 시작한 글(`Initial`)이 선 때로 본다
- 로그인 기록을 돌려놓으면 PC 를 다시 켠 뒤 · 며칠 뒤에도 창 없이 붙는지 — 못 붙으면 에이전트 자료 폴더의 `log.txt` 에 `wake … login <까닭>` 이 선다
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
