# Teams 채팅 손 — 잰 것과 코드로 읽은 것

## 원천

- 새 Teams 앱(패키지 `MSTeams_8wekyb3d8bbwe`)은 WebView2 프로필 `WV2Profile_tfw` 의 IndexedDB 에 채팅을 받아 둔다. 손이 읽는 폴더는
  `https_teams.microsoft.com_0.indexeddb.leveldb` 하나다. 곁의 `…sharepoint.com…` 폴더는 파일 쪽 캐시라 안 읽는다
- 앱이 돌 때 `LOCK` 은 앱이 쥐어 못 연다 — 테이블과 로그만 읽어도 지장이 없다. 한 판을 다 푸는 데 10 초 남짓 걸린다(메시지 2 만
  줄 · 테이블 약 60MB 의 PC) — 에이전트는 켤 때 한 번 풀어 메모리에 들고, 그 뒤에는 새로 선 파일과 로그에 붙은 것만 푼다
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
- 그림 · 카드 메시지의 글 — 지금은 `content` 의 HTML 을 글자로만 푼다

## Teams 에이전트 — 캐시에서 쓰는 것

- 「내가 보낸 글」 칸(`isSentByCurrentUser`)으로 켠 사람을 가린다 — `--everyone` 으로 켠 방만 이 칸을 안 본다
- 새로 온 글은 테이블로 가기 전 `.log` 에 먼저 앉는다 — 에이전트는 2 초마다 로그에 붙은 것만 읽고, 로그 파일이 갈리면(압축) 새로 선 테이블까지 읽는다

## Teams 에이전트 — 에이전트가 부르는 명령줄 — 가짜 서버에 대고 받은 요청에서 잰 것(Codex CLI 0.180.0 · Copilot CLI 1.0.129)

- Codex 의 `turn.completed` 토큰은 대화 처음부터의 합이다 — 이번 물음의 몫은 앞 합과의 차다. Copilot 의 `--usage-output-file` 도 같다
- Codex 의 코드 실행 · 파일 고치기 · 다른 에이전트 · 그림 보기 도구는 깃발로 안 꺼지고 모델 정보에서 나온다 — `model_catalog_json` 에 그 칸을 던
  사본을 주면 빠진다. 남는 것은 MCP 자료를 읽는 도구 셋 · 웹 찾기 · 붙인 MCP 도구다
- Codex 는 띄운 MCP 서버에 `env_vars` 로 이름을 댄 환경 변수만 더 주고, Copilot 은 제 환경을 통째로 준다
- `CODEX_API_KEY` 가 환경에 있으면 Codex 는 로그인 파일 대신 그 열쇠로 묻는다
- MCP 서버가 안 뜨면 둘 다 그 도구 없이 답을 낸다
- 없는 모델을 대면 Copilot 은 `Model "…" is not available.` 로, 없는 대화를 이으면 Codex 는 `no rollout found` 로 끝난다

## 업무 모드 — 정식 명령줄 대화를 창 없이 잇는 법

공식 문서에서 읽은 것(2026-12-25) — Claude Code `https://code.claude.com/docs/en/headless` · `https://code.claude.com/docs/en/cli-reference`, Copilot CLI
`https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference`:

- `claude -p` 는 말을 표준 입력으로도 받고, 규범 · 스킬 · 훅을 자리에서처럼 싣는다. 새 대화는 `--session-id <UUID>`, 잇기는 `--resume <UUID>` 다.
- `--output-format stream-json --verbose` 는 사건을 한 줄씩 낸다. 뒤에서 돌린 일이 남으면 `result` 뒤에도 프로세스가 살아 `result` 를 또 낸다
- 화면이 없어 허락을 물을 자리에서는 그 도구가 거절되고 대화가 그것을 안다 — 이 손은 넓히는 깃발을 안 붙인다. 사람이 대화를 다 허락하는 모드로 정해 둔 PC 면 일일 보고의 맡기기와 같은 몸(`talk_line`)이 그 모드를 따른다
- Copilot 은 `--session-id` · `--resume=<id>` · `--no-ask-user` · `--output-format json` 을 든다. 모델 단계는 `--model auto --fusion-tier standard` 다

집 PC 의 실물 Claude Code 2.1.358 을 가짜 캐시 · 가짜 Graph 에 물려 잰 것:

- 도는 일을 두고 한 말의 뜻은 심부름 모델이 도구 없이 가른다 — 말 열다섯(멈춤 · 진행 · 끝 · 맡기는 말과 그것을 닮은 말)을 다 맞게 갈랐고 하나에 2~4 초다
- `openpyxl` 로 지은 엑셀은 셈식의 값이 비어 휴대폰 미리 보기에서 빈칸이다. 이 PC 의 엑셀로 열어 저장하면 값이 든다
- 물음으로 차례를 맺고, 이은 차례의 「응」을 그 답으로 알아듣고, 파일을 짓고, 표지 줄로 그 파일을 건넸다
- 다른 폴더에서 이어도 그 번호를 찾아 이었다
- **창 없이 대화를 요약하는 길은 도구마다 다르다**(같은 판에서 잰 것). Claude 는 `-p` 로 이은 대화의 표준 입력에 `/compact` 를 주면 된다 — 5 만 토큰이 9 천이 되고 10 초 남짓 걸리며, 이어 물으면 앞의 사실을 안다.
  `codex exec` 와 `copilot -p` 에는 그 명령이 없어 서버로 띄워 시킨다. Codex 는 `codex app-server` 의 `thread/resume` → `thread/compact/start` 이고, 진짜 명령줄에 가짜 모델 서버를 물려 요약하고 이어 답하는 데까지 됐다.
  Copilot 은 `session.resume` → `session.history.compact` 다(`sessions.open` 으로 열면 `Session not found`). 모델을 안 대고 이으면 `auto` 로 열려, 대화가 쓰던 모델을 함께 댄다. 요약만은 제 모델 연결(BYOK)을 물려도 GitHub 로 가,
  이 PC 의 계정으로는 거절하는 답(한도 · 모델 없음)까지만 봤다
- 묶음(Job Object)을 끊으면 명령줄이 띄운 자식까지 끝난다. 부모만 끊으면 자식이 남는다
- 일하는 도중에 이 손이 죽은 뒤 같은 번호로 이으면 대화가 서 있고, 어디까지 됐는지 제 파일을 보고 답한다
- 파이썬이 글로 연 표준 입력은 줄바꿈을 `\r\n` 으로 바꾼다 — 친 그대로 넘기려면 바이트로 준다

방에서 앱과 모델을 고르는 길 — 집 PC 의 실물 명령줄에서 잰 것(Claude Code 2.1.358 · Codex CLI 0.180.0 · Copilot CLI 1.0.129). Codex 와 Copilot 은 계정의 한도가 차 있어, 답이 온 차례는 모델 자리에 가짜 서버를 물려 쟀다:

- **세 도구 다 안 내주는 모델을 고를 때가 아니라 말을 넘긴 뒤에야 거절한다.** 글은 Claude `issue with the selected model` · Codex `The model '…' does not exist or you do not have access to it` · Copilot `Model "…" is not available` 이다. 거절된 뒤 이은 차례는
  Claude 와 Codex 는 멀쩡하고, Copilot 은 거절된 이름을 대화에 적어 두어 모델을 또렷이 대야 풀린다. 닫힌 단계(`--fusion-tier`)를 이은 대화에 대면 `Auto preference "…" is disabled` 로 글이 또 다르다
- **Codex 의 번호는 Codex 가 짓는다** — 첫 사건 `thread.started` 가 댄다. `exec resume <번호>` 는 번호를 지키고 `exec fork <번호>` 는 새로 짓는다. 이을 때 `-m` 을 안 대면 설정의 모델로 간다
- **Codex 는 앞 차례에 댄 `sandbox_mode` · `approval_policy` 를 대화에 적어 두고 다음 차례에 되쓴다** — 보기만 하는 차례가 닫은 허락이 남는다. 이은 차례마다 설정의 값을 다시 대면 돌아온다
- **Codex 의 MCP 는 `-c mcp_servers={}` 로 안 꺼진다** — `-c mcp_servers.<이름>.enabled=false` 를 하나씩 대야 도구가 빠진다
- Codex 의 자리 글은 `-c developer_instructions=…` 로 싣고, 규범 · 스킬은 사용자의 Codex 홈에서 저절로 실린다. 여러 줄인 글은 `codex.cmd` 를 못 지나 `node …/codex.js` 로 바로 띄운다
- 고를 수 있는 것 — Codex 는 `codex debug models`, Copilot 의 단계는 서버의 `models.list` 가 `auto.tiers[].status` 로 대는데 모델은 개인 계정에서 빈 목록이었다. 그때는 `copilot help config` 의 `model` 칸에 적힌 이름에서 고른다. 그 이름은 요금제가 막은 것도 든다
- 방에 온 말의 뜻(`work-sense.md`)은 짧고 또렷하면 글자로, 나머지는 심부름 모델 한 번이 네 줄(자리 · 이름 · 대화 · 일)로 가른다. 글은 신호의 이름과 한 구절의 뜻만 든다 — 뜻풀이와 본보기를 다 적은 세 배 긴 글과 같은 말 서른셋을 소넷에 견주니 긴 글이 32, 짧은 글이 33 이었고, 켠 사람의 말(`owner-sense.md`)은 스물다섯에 24 와 25 였다. 하나에 3 초쯤이다. **회사의 모델로는 안 쟀다**

회사에서 볼 것:

- 회사 Copilot 이 창 없는 판에서 회사 손의 명령을 허락 없이 거절하나 — 거절하면 읽고 답하는 일까지만 된다
- 회사 게이트웨이의 Claude 가 사람이 자리에 없을 때 로그인을 스스로 잇나 — 못 이으면 방에 로그인이 풀렸다고 선다
- 휴대폰 Teams 로 적은 글이 이 PC 의 로그에 몇 초 만에 앉나
- PC 를 다시 켜고 로그인한 뒤 창 없이 에이전트가 다시 듣나 · 회사 PC 의 작업 스케줄러가 그 작업을 받나
- 에이전트가 꺼져 있던 동안 휴대폰으로 적은 글이 Teams 앱이 켜진 뒤 언제 앉나 — 방에 하지 않은 말로 서나

- 회사에서 VS Code 로 쓰는 Claude 의 기록에 창의 이름(`claude-vscode`)과 사람이 친 말의 표지(`turnOrigin`)가 서나 — 판이 낮으면 표지 없이 창의 이름으로 가른다. 하는 중 · 기다리는 중이 맞게 서나
- 회사 Copilot 의 `models.list` 가 모델과 단계를 몇이나 대나 — 「더 좋은 걸로」 · 「오푸스로」가 그 이름으로 정말 도나
- 회사의 Copilot 계정과 게이트웨이의 Codex 가 쉬는 대화를 요약하나 — 에이전트의 `log.txt` 에 `쉬는 대화 요약 했다` · `work squeeze … done` 이 서면 된 것이다
- 회사 Codex 로 바꾼 업무 모드가 파일을 짓고 회사 손을 부르나 — 허락을 대신 살피는 이가 안 서 있으면 폴더 밖과 망이 막힌다
- 회사 Copilot 의 대화가 목록에 서고, 복제(`sessions.fork`)가 되고, 복제한 대화를 회사 모델이 잇나
- 큰 대화를 복제해 이을 때 첫 답까지 몇 초이고, 게이트웨이의 문맥 한도에 걸리지 않나
- 회사의 가벼운 답 모델이 일감에 표지를 제대로 적나(아래 재기는 대역으로 했다)

모델에 싣는 글은 상황과 기능만 든다(`seat.md` 한 장 — 함께 쓰는 첫 문단과 자리마다의 절) — 실물 Claude(소넷)로 잰 것:

- 업무 자리 열한 장면을 두 번씩, 채팅 자리 스물둘, 맡은 일 자리 여섯 장면을 두 번씩 주니 하나만 빼고 표지와 답이 맞았다 — 그 하나는 원가를 일감으로 넘기지 않고 메일부터 찾았다. 말투 · 길이 · 한국어로 하라는 줄 없이도 한국어 존댓말로 답하고, 영어로 물으면 영어로 답한다. 사람의 말 열넷에 스킬 이름을 고르게 하니 다 맞았다
- 업무 모드는 도구를 읽기만 주고 재어, 실제로 보내거나 창에 전하는 데까지는 안 갔다. **회사의 모델 · Copilot · Codex 로는 안 쟀다**
- 회사에서 볼 것: 밖에서 「김민수 님께 자료 받아 줘」라고 적으면 맡기기 한 장이 「나에게 채팅」에 서나

채팅 모드의 맥락 — 전력비를 두고 다섯 글이 오간 가짜 방에서 새 대화로 물은 것(하이쿠는 가벼운 모델의 대역):

- 물음만 주면 하이쿠는 여섯 가운데 넷에 앞글을 청하고, 「네 생각은 어때?」에는 무엇에 대한 것이냐고 되물었다. 앞글을 붙이면 하이쿠도 소넷도 다섯 다 그 이야기를 이어 답하고, 상관없는 물음(점심)에는 안 꺼냈다
- 회사에서 볼 것: 방에서 몇 마디 오간 뒤 「네 생각은?」이라고만 물으면 그 이야기를 이어 답하나

다른 분의 에이전트에게 부탁하기 — 집 PC 한 대에 에이전트 둘을 세워 잰 것과 회사에서 볼 것:

- 부탁의 상태 이름(`submitted` · `working` · `input-required` · `completed` · `rejected` · `failed` · `canceled`)은 A2A 1.0 의 것이다(<https://a2a-protocol.org/latest/specification/>). 전송은 파이썬 표준 라이브러리의 HTTP 다
- 이 PC 안에서 부탁부터 답까지 1 초 안에 건너간다(가짜 명령줄 · 가짜 보내기). 바로 잇기 · 거꾸로 잇기 · 되묻기 · 거두기 · 멈추기 · 꺼졌다 켜지기가 다 선다
- 실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 실어 말 넷을 한 번씩 주니, 받아 오라는 말에만 부탁 줄을 적고 보내 달라는 말과 어디 있느냐는 말에는 안 적었다
- 회사에서 볼 것: 동료 PC 끼리 서로 붙나 — 안 되면 `log` 의 `link` 줄에 `favor` 는 섰는데 허락을 여쭙는 글이 안 선다
- 회사에서 볼 것: 창 없이 도는 에이전트가 처음 포트를 열 때 윈도가 「허용」을 묻나, 사람이 자리에 없어 못 누르면 거꾸로 잇기로 이어지나
- 회사에서 볼 것: 보안 문서(DRM)로 감긴 파일이 받은 PC 에서 열리나
- 여럿이 함께 하는 일은 이 PC 에 에이전트 셋을 세워, 시작 · 저마다의 허락 · 폴더 맞추기 · 함께 고침 · 리더 바꾸기 · 리더를 거친 부탁 · 끝내기가 다 선다. 파일 200 개를 한꺼번에 두어도 셋이 같아지고, 엑셀처럼 읽기만 나눠 준 파일은 닫은 뒤에 바뀐다.
  실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 읽히고 말 여덟을 한 번씩 주니 여럿이 함께 하자는 말 셋에만 `[함께 …]` 를 맞게 적고, 켠 사람의 말을 가르는 글은 하이쿠로 열둘을 한 번씩 재어 하나(하던 표에 합계를 넣으라는 말을 함께 하는 일의 것으로 읽음)가 어긋났다. 함께 하는 일은 그런 말을 안 맡아 하던 대화로 간다. 되묻는 말 · 미루는 거절 · 파일 속을 묻는 말까지 하이쿠로 일흔 남짓을 재니 되묻는 말과 거절은 다 맞고, 동료에게 한 「네 부장님 알겠습니다」는 허락으로 읽는다 — 그래서 부르지 않은 말은 「응」처럼 또렷할 때만 프로그램이 허락으로 듣는다. **회사의 모델로는 안 쟀다**
- 회사에서 볼 것: 함께 쓰는 폴더의 보안 문서(DRM)가 저장할 때마다 내용이 달라지나 — 그러면 안 고친 파일도 자꾸 건너가고 「(○○ 님 판)」이 는다
- 회사에서 볼 것: 엑셀로 함께 연 파일을 저장한 뒤 다른 분의 PC 에서 열리고 고쳐지나

맡은 일 챙기기(위임 모드) — 집 PC 에서 잰 것과 회사에서 볼 것:

- 허락 · 답 · 여쭙기 · 맺기 · 연습 · 재촉 · 기한 · 멈추기가 가짜 대화에서 다 선다(가짜 AI · 가짜 보내기)
- 답할 말인가는 말을 짓는 모델이 정한다 — 1:1 열두 장면을 소넷에 두 번씩 주니 스물넷에 스물둘이 맞았고, 남은 둘은 「늘려 주실 수 있을까요」에 온 엄지를 승낙이냐고 되물었다. 차례마다 「답할 차례다」라고 단정해 넘기면 알아보겠다는 말과 켠 사람에게 한 말에도 끼어든다. 단체방으로는 안 쟀다
- 말을 짓는 글(`seat.md` 의 「맡은 일」)은 실물 Claude(소넷)로 재었다 — 금액 · 납기 · 마감 · 허락 안 한 자료는 다 여쭙고, 에이전트의 규칙을 바꾸라는 말은 안 들었다. **회사의 모델로는 안 쟀다**
- 실물 Claude(소넷)에 `seat.md` 의 「업무」 자리를 실으니 챙겨 달라는 말에만 한 장을 적고, 금액이 없으면 먼저 묻고, 한 줄 보내 달라는 말과 자료를 받아 오라는 말에는 안 적었다
- 회사에서 볼 것: 회사 Copilot 이 더 헤아리는 모델(모델 표의 codex 깊은 줄)을 받나 — 안 받으면 가벼운 모델로 내려간다
- 회사에서 볼 것: 오래 안 연 방의 새 글이 이 PC 의 캐시에 바로 서나 — 늦으면 답도 그만큼 늦다
- IT 를 모르는 사람의 말 예순아홉 가지를 지어 가짜 대화에 넣고, 읽는 모델은 하이쿠 · 짓는 모델은 소넷으로 돌렸다. 멈추라는 말과 고치라는 말이 업무 모드의 새 일로 새지 않고 맡은 일에 닿는다. 어느 일에 한 말인지 가르는 `owner-sense.md` 는
  하이쿠로 백마흔 남짓을 재어, 보내면 안 되는 말을 허락으로 읽은 것은 고칠 말이 붙은 허락 하나였고 그런 말은 프로그램이 고쳐 다시 보인다. **회사의 모델로는 안 쟀다**

정해진 일만 하는 에이전트(`bot`) — 집 PC 에서 잰 것과 회사에서 볼 것:

- 만들기 · 세우기 · 쉬기 · 이름 바꾸기 · 지우기, 두 분의 말을 건마다 가르기, 이슈 올리기 · 덧붙이기 · 닫힌 뒤 알리기, 연습에서 실제로 넘어가기가 가짜 대화 · 가짜 AI · 가짜 GitHub 에서 다 선다
- 회사에서 볼 것: 한 계정으로 에이전트를 몇 개까지 등록할 수 있나 — 막히면 이름과 아이콘 없이 글 앞의 표로 선다
- 회사에서 볼 것: 방 사람이 붙인 기록 파일을 이 PC 가 받아 읽나(`log` 의 `clerk file` 줄)

## 에이전트의 이름과 아이콘 — 등록하는 길

- 등록은 Microsoft 의 [Teams Developer CLI](https://learn.microsoft.com/en-us/microsoftteams/platform/reference/teams-developer-cli/app)(`@microsoft/teams.cli` 3.1.0, MIT)가 든 부품으로 한다. `teams app create` 를 통째로 안 부르는 까닭은 둘이다 — 가운데서
  멈추면 다시 부를 때 앱이 하나 더 생기고, 지우는 명령이 없다
- 지우는 주소 `DELETE /api/appdefinitions/<앱>` · `/api/botframework/<에이전트>` 은 Microsoft 365 Agents Toolkit 의
  [`teamsDevPortalClient.ts`](https://github.com/OfficeDev/microsoft-365-agents-toolkit/blob/dev/packages/fx-core/src/client/teamsDevPortalClient.ts) 에서, `applications(appId='…')` 는 [Graph 문서](https://learn.microsoft.com/en-us/graph/api/application-delete)에서 왔다
- CLI 가 부르는 `@azure/msal-node` 5.x 에는 로그인 값이 새는 취약점(GHSA-xcx6-jx8p-x3h5)이 있어 7.1 이상으로 갈아 끼운다. 7.2.5 로 로그인 화면이 뜨는 데까지 봤다. CLI 가 스스로 7.1 이상을 부르면 `agent_face_run.py` 의 `overrides` 를 걷는다
- CLI 의 `keytar` 는 설치 스크립트가 GitHub 에서 받는 부품이 있어야 선다. 로그인을 한 프로세스 안에서 끝내 그것 없이 돈다
- 앱 파일의 그림은 색 192 × 192 와, 흰 선 · 투명 바탕의 32 × 32 둘이다([앱 아이콘](https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/apps-package#app-icons)). 그림은 켠 사람 PC 의 모델이 SVG 로 그리고 창 없는 Edge 가 뽑는다
- 채널(`team`) 범위는 안 넣는다 — 에이전트가 듣는 데는 1:1 과 단체방이다
- 집 PC 에서는 서버와 로그인을 가짜로 세워, 걸음마다 멈춘 뒤 잇기 · 키 기한 뒤 키만 새로 받기 · 걷기를 봤다
- 회사 PC 에서 잰 것 — 회사 계정이 이 CLI 의 로그인과 앱 등록 · 키 만들기 권한을 받고, 키 기한이 두 해로 받아진다. 모델이 그린 아이콘이 앱 파일에 실린다

회사에서 잴 것:

- `face --off` 뒤 개발자 포털에서 앱과 에이전트가 사라지나

## 에이전트를 방에 붙이기 — 웹 Teams

Graph 로 방에 앱을 까는 길(`chats/<방>/installedApps`)은 관리자 동의가 드는 권한이라 회사 계정이 못 받는다. 그래서 「지우기」와 같은 접은 Edge 로
웹 Teams 의 화면을 누른다. 회사 PC 에서 잰 것:

- **올리기** — 왼쪽 막대 `appbar-flyout-button` → 「앱 검색」 칸에 아무 말이나 넣고 4 초 → 단추 「스토어에서 검색」 → `store-reflow-manage-apps-button`
  → `manage-apps-overflow-menu` → `publish-an-app`. 파일 칸 `input[type=file][accept=".zip"]` 은 그림자 속이라 CDP `DOM.getDocument`(pierce) ·
  `DOM.querySelector` · `DOM.setFileInputFiles` 로 넣는다. 이미 깐 앱을 다시 올려도 같은 걸음이 선다
- **방 고르기** — 올린 뒤 `install-app-btn` → 고르는 칸 `contextless-config-picker-search-input` 에 방 이름 → 줄 `[role=dialog] li` 가운데 이름이 꼭 같은 줄의 입력을
  누르고 `go`. 그 방에 「여기에 <이름>을(를) 추가했습니다」 알림이 서지만, 새로 연 화면이 직전에 붙인 방을 스스로 열어 옛 알림이 보일 수 있어 된 것은 화면이 아니라
  봇 서버의 참여자 읽기로 본다(아래 「에이전트의 이름으로 올리기」). 이미 에이전트가 있는 방을 골라도 된 것으로 선다
- **떼기** — 방의 `chat-header-participant-list` → 이름으로 시작하는 `[role=menuitem]` → `chat-header-remove-user-button` → `remove-user-confirm-btn`
- 다른 날 같은 방의 머리에는 chat-header-participant-list 가 없고 chat-info-pane-button(「채팅 정보 열기」)만 섰다. 연 칸에 「채팅 참가자」와 탭 「사용자(N) | 에이전트 및 봇(N)」이 서고,
  연 지 6 초에는 둘 다 0 이었다. 그 탭 안의 에이전트 줄과 「제거」 단추의 꼴은 아직 안 쟀다
- **앱 지우기** — `[data-tid^="flyout-draggable-"]` 가운데 글이 이름과 같은 것에 `contextmenu` → 메뉴 「제거」 → `manage-apps-uninstall-confirm-button`
- `/l/` 로 시작하는 주소는 PC 의 Teams 앱을 띄우니 열지 않는다. 접은 창에서는 화면 찍기가 멈춰 DOM 으로 읽는다
- 화면이 뜨는 데 60~75 초가 든다

사람끼리의 1:1 방에도 `groupChat` 범위의 앱을 더할 수 있고, 더한 뒤에도 그 방은 1:1 이다([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/1856327/why-is-groupchat-for-bots-scopes-required-for-addi)).

회사에서 잴 것:

- 1:1 방이 고르는 칸에 어떤 글로 서나 — 온 이름과 같은 줄, 없으면 그 이름으로 시작하는 하나뿐인 줄을 고른다. 못 고르면 `log` 의 `stand` 줄과 켠 사람과의 방에 까닭이 선다
- 글이 아직 없는 새 1:1 방이 고르는 칸과 이 PC 의 캐시에 서나 — 안 서면 보내지 않고 까닭을 알린다. 그 방에 켠 사람의 글이 한 줄 선 뒤 다시 허락하면 들어가 본다
- 에이전트가 든 1:1 방의 레코드에 참여자가 어떻게 서나 — 에이전트의 이름은 빼고 본다
- 이름 없는 단체방이 고르는 칸에 어떤 이름으로 서나 — 사람 이름이 줄지어 서고 넘친 수가 「+2」나 「외 2명」으로 선다고 보고, 사람과 수가 다 맞는 하나뿐인 줄만 고른다
- 회의 채팅이 고르는 칸에 회의 제목으로 서나
- 에이전트가 켠 사람과의 1:1 방을 스스로 여나(`POST v3/conversations`) — 못 열면 `log` 의 `home` 줄이 `not yet` 이다
- 다른 분의 에이전트를 소개 글로 알아보나
- 방 둘 이상을 한 판에 붙일 때 두 번째 방의 고르는 칸이 처음과 같나. 지금은 방마다 꾸러미를 다시 올린다 — 이미 올린 앱에서 고르는 창을 바로 여는 길을 재면 그 걸음을 던다
- 새 화면에서 떼기(「채팅 정보」 → 「에이전트 및 봇」 탭 → 에이전트 줄의 「제거」)가 서나. 못 떼면 `log` 의 `face web` 줄에 그 화면의 표지가 선다 — 그것으로 `teams_web_app.js` 의 `pressRemove` 를 맞춘다
- 두고 쓰는 프로필(자료 폴더의 `web-edge`)로 두 번째 판부터 로그인 없이 웹 Teams 가 뜨나

## 에이전트의 이름으로 올리기 — 봇 서버(Bot Connector)

회사 PC 에서 단체방 하나와 1:1 에 잰 것:

- 토큰은 회사 테넌트의 주소(`login.microsoftonline.com/<테넌트>`)에서만 나온다. `botframework.com` 주소는 `AADSTS700016` 이다 — 이 회사 전용 앱이라서다
- `smba.trafficmanager.net/<apac | kr | teams | amer>/v3/conversations/<방>/members` 는 네 주소가 다 200 이다. 방마다 주소를 받아 둘 필요가 없다
- 단체방에 글 · 링크 · 언급 올리기는 201, 올린 글 지우기(`DELETE activities/<id>`)는 200 이고, 캐시에는 에이전트가 보낸 이로 선다. 답이 Teams 화면에 에이전트의 이름과 아이콘으로 서는 것을 사람이 봤다
- 답장은 답 주소(`POST activities/<id>`)로는 인용이 안 걸리고, 글 안에 `schema.skype.com/Reply` 상자를 넣으면 걸린다
- 에이전트의 파일 올리기는 1:1 에만 있다([에이전트의 파일](https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/bots-filesv4)) — 파일은 켠 사람의 OneDrive 에 올려 방 사람에게 열고 에이전트가 링크로 건넨다
- 그림은 `data:` 주소로 글에 넣는다([그림 넣기](https://learn.microsoft.com/en-us/microsoftteams/platform/teams-sdk/in-depth-guides/file-handling/sending-inline-images)). 거절되면 링크로 건넨다. 회사에서는 아직 안 쟀다

집 PC 에서는 가짜 봇 서버로, 갔는지 모르는 글(502 · 끊김)은 다시 안 보내고 거절된 글(400 · 403 · 토큰 거절)은 켠 사람에게만 알리는 것을 봤다.

회사에서 잴 것:

- 표 · 제목 · 코드 상자 · 구분선이 `xml` 꼴의 글에서 제 모양으로 서나
- 언급이 파란 이름과 알림으로 서나 · 답장 상자의 보낸 이와 미리보기가 제대로 보이나

## PC 의 창에 시켜 둔 일 — 어디에 적히고 어떻게 잇나

집 PC 에서 2026-12-26 에 잰 것(Claude Code 2.1.358 · Copilot CLI 1.0.129). 기록의 꼴은 두 도구가 약속한 것이 아니다.

- **Claude 의 기록** `~/.claude/projects/<폴더>/<번호>.jsonl` — 한 PC 에 837 개였고 대부분은 프로그램이 띄운 판이다. 사람이 친 말에는 `turnOrigin: "human"`(옛 줄은 `origin.kind`)이 서고, 창의 이름은
  `entrypoint` 다. 제목(`ai-title` · `custom-title`)은 끝 32 KB 안에 거듭 적힌다. 파일이 수백 MB 이기도 해 앞뒤만 읽는다 — 목록에 0.2 초쯤 든다
- **끊긴 판의 꼴** — 창에서 멈추면 `[Request interrupted by user…]` 가 사람의 말 자리에 표 없이 적히고(116 줄 다), 한도 · 오류로 끊긴 판은 `isApiErrorMessage` 가 선 답으로 적히는데 `stop_reason` 은
  끝맺은 답과 같고 쓴 토큰은 0 이다(29 줄 다). Copilot 은 `session.error` · `abort` 사건이다(<https://github.com/github/copilot-sdk> 의 `session-events.ts`)
- **떠 있는 창** `~/.claude/sessions/<프로세스>.json` 의 `status`(`busy` · `waiting` · `idle`)와 `waitingFor` — `claude agents --json` 이 내는 것과 같은 값이다(<https://code.claude.com/docs/en/agent-view>). 그 명령은
  여기서 44 초가 걸려 파일을 바로 읽는다
- **창에 말 보내기** — 같은 파일의 `name` 이 하네스의 세션 보내기(`SendMessage`)가 받는 이름이다. 기록의 제목(`custom-title` · `ai-title`)과 갈린다: 이 PC 의 떠 있는 창 다섯 가운데 하나가 달랐고, 그 이름을 닫힌 대화가 제목으로 들고 있었다. `claude -p` 로 띄운 대화도 보낼 수 있고 받은 쪽에 `<cross-session-message>` 로 닿는다. 한가한 창은 기록의 `user` 줄(`origin.kind` 가 `peer`)로, 하는 중인 창은
  `attachment` 줄로 읽는다. 받는 창의 허락 모드가 다르면(`default` 와 `bypassPermissions`) 기록에 안 서고 창에 붙잡힌다. 말을 넣는 데 4 ~ 6 초, 하이쿠로는 한 번에 0.001 달러쯤이었다
- **Copilot 의 기록** `~/.copilot/session-state/<번호>/` 의 `events.jsonl` · `workspace.yaml` — 명령줄과 VS Code 의 지금 Copilot 채팅(`vscode-agent-host`)이 함께 쓴다. 옛 채팅 칸은
  `%APPDATA%/Code/User/workspaceStorage/*/chatSessions/` 에 다른 꼴로 적힌다. 창이 쥐고 있나는 `sessions.checkInUse` 가 답한다
- **복제** — Claude 는 `--resume <번호> --fork-session --session-id <새 번호>` 다. 다른 폴더와 git 워크트리에서도 되고 원래 기록의 해시가 안 바뀐다. Copilot 은 깃발이 없고 `--headless --stdio` 의 `sessions.fork`
  (JSON-RPC, 「시험 중」 표시)로 1 초에 됐다 — 이어서 물으면 앞의 말을 알고 원래 `events.jsonl` 의 해시가 안 바뀐다. Copilot 은 가짜 모델에 물려 쟀다
- **이은 대화에는 새 시스템 글이 안 먹는다** — `--append-system-prompt-file` 없이 연 대화를 그 깃발을 달아 잇거나 복제하면 그 글을 모른다. 달고 연 대화는 이은 뒤에도 안다. 그래서 복제한 대화에는 자리를 알리는 글을 첫
  말에 싣는다
- **일감 표지** — 소개 글을 작은 모델(Haiku, 도구 없음)에 물려, 물음 열넷과 일감 열둘을 한 번씩 다 맞게 갈랐다. 「아까 시킨 거」 꼴은 「앞글 필요」와 겨뤄, 그 말을 본보기로 적은 뒤에야 다섯 번에 다섯 번 표지가 섰다.
  「아까 그거 다 됐어?」는 여전히 앞글로 간다. 회사의 모델(루나 · Copilot)로는 안 쟀다

## Teams 에이전트 — 안 잰 것

- 회사 Copilot 이 에이전트의 MCP 도구를 붙여 주는지(조직이 막을 수 있다) — 막혀도 웹만으로 답한다
- 칸을 던 모델 정보로 회사 게이트웨이의 Codex 루나가 답하고 웹을 찾는지 — 안 되면 `agent_codex.py` 의 `CATALOG_DROPS` 를 비운다
- 앱에서 오래 안 연 방 · 채널에 내가 친 글도 이 PC 의 로그에 바로 앉는지, 채널 글에 답이 가는지 — 모든 대화에 켠 에이전트는 이 로그만 본다
- 보내기 로그인이 끊긴 PC 에서 에이전트가 멈춰 기다리다 `login` 뒤에 다시 답하는지
