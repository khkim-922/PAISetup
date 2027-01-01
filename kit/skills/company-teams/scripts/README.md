# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가를 가른다.** 시킨 말을 어떻게 받나는 글이, 한도 · 거르기 · 보내는 길 · 답에 서는 칸은 코드가 정한다.

| 글 | 여기서 정하는 것 |
|---|---|
| `SKILL.md` | 보내기 · 지우기 전에 묻거나 보일까 · 찾은 것을 어떻게 답하나 · 문서함 문서를 링크로 보낼까 파일로 보낼까 |
| `references/SOURCES.md` | (캐시 · Graph · 봇 서버 · 웹 Teams 에서 잰 사실과 아직 못 잰 것 — 「이게 되나」는 여기서 먼저 본다) |

채팅 · 회의의 명령은 `company_teams.py` 로, OneDrive · 팀 사이트 파일의 명령은 `company_drive.py` 로 들어온다. 방에서 스스로 답하는 「나의 Teams 에이전트」는 스킬 company-teams-agent 이고, Teams 회의를 보내고 고치고 취소하는 것은 스킬
company-calendar 다. 둘 다 이 폴더의 코드에서 `handout.py` 에 적힌 이름만 빌려 쓴다. 이 스킬은 그 스킬들의 코드를 싣지 않는다.

## 파일마다 맡은 일

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `company_drive.py` | OneDrive · 팀 사이트 파일 손의 명령 — 내가 열 수 있는 파일을 찾고 받고, 내 OneDrive 에 새 파일이나 다음 판을 올린다. | 올리기 확인 열쇠의 길이(`KEY_CHARS`) |
| `company_teams.py` | Teams 채팅 손의 명령 — 이 PC 의 Teams 앱이 받아 둔 채팅을 찾고 · 읽고, 붙은 파일을 받고, 방에 글을 보내고 · 답장을 달고 · 지울 글을 보인 뒤 지우고 · 입력칸에 넣어 두고, 회의 방의 통화와 전사를 내고, 회의의 자동 기록을 켠다. | rooms 가 싣는 방 수(`MOST_ROOMS`) · 통화 하나에 싣는 참석자 수(`MOST_PEOPLE`) · 방 하나에 싣는 참여자 수(`MOST_MEMBERS`) · read 가 기간 없이 싣는 마지막 줄 수(`READ_LAST`) · find 가 싣는 줄 수(`MOST_FIND`) · fit 뒤에 붙는 칸(dropped · more · no_text · unread_note)의 자리(`TAIL_ROOM`) · 글 하나의 위(`LINE_CHARS`) · 창을 다루다 멈춘 까닭의 위(`WHY_CHARS`) · 답장 줄에 싣는 원글의 위(`QUOTE_CHARS`) · 지우기 확인 열쇠의 길이(`KEY_CHARS`) · 창 · 입력칸 기다리기를 다 채워도 남는 위(`DRAFT_SECONDS`) |
| `teams_graph_run.py` | Microsoft Graph 에 한 번 붙어 받은 요청을 차례로 낸다 — ``teams_graph.Shell`` 이 띄우는 자식이고, 시한도 그쪽이 재고 이 프로세스를 끝낸다(윈도의 로그인은 답을 기다리는 동안 안 끊긴다). | 로그인 서버에 처음 묻는 말의 답(`DISCOVER_S`) · 토큰이 끝나기 이만큼 전이면 새로 받는다(`EARLY_S`) |
| `teams_bot.py` | 등록한 에이전트의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 에이전트가 든 방에 제 이름과 아이콘으로 글이 선다. | 봇 서버의 답을 기다리는 끝(`ANSWER_S`) · 토큰이 끝나기 이만큼 앞에서 새로 받는다(`EARLY_S`) |
| `teams_drive.py` | 내 OneDrive 와 내가 열 수 있는 팀 사이트 · 다른 분 OneDrive 의 파일을 찾고 받고, 내 OneDrive 에 새 파일이나 다음 판을 올린다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다. | 한 번에 받는 찾은 파일의 수(`PAGE`) |
| `teams_send.py` | Teams 방에 글 하나를 보낸다 — 사람의 글 · 인용 답장 · Teams 에이전트의 답이 다 이 손을 지난다. | 글에 넣는 그림의 위(`PICTURES_MOST`) · 느린 사내망에서 올라가는 빠르기(`UP_BYTES_S`) |
| `teams_bot_key.py` | 에이전트의 비밀 키를 이 PC 의 이 윈도 사용자만 풀 수 있게 잠가 둔다 — Teams 자료 폴더의 파일 하나를 만진다. | CRYPTPROTECT_UI_FORBIDDEN(`NO_WINDOW`) |
| `teams_files.py` | 내 OneDrive 에 파일을 올려 그 방 사람에게 열어 주고(누가 열 수 있고 못 여는지의 말 ``opens`` 도 여기서 짓는다), 방에 올라온 파일을 받는다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다. | 한 번에 올리는 길(PUT content)의 위(`MOST_BYTES`) · 큰 파일 하나가 오가는 동안(`FETCH_S`) |
| `teams_link.py` | 일정에 선 Teams 회의 한 건을 제목 · 시작 · 끝으로 가리켜, 그 회의의 방 열쇠와 참가 링크를 찾는다 — 이 PC 의 캐시에 방 기록이 섰으면 거기서, 아니면 웹 Teams 의 일정 화면에서 읽는다. | 웹 Teams 일정이 처음 여는 「작업 주」에 서는 날 수(월 ~ 금)(`WORK_DAYS`) |
| `teams_posts.py` | 방에 선 글 하나를 모델이 읽을 한 줄로 짓는다. |  |
| `teams_record.py` | 회의를 잡는 스킬이 그 자리에서 자동 기록을 켜는 걸음 — 잡기 전에 보일 줄과, 켠 뒤 답의 ``record`` 칸과 그 말이 여기 하나로 선다. | 이만큼 지났으면 다음 회차를 안 시작한다(`START_S`) |
| `teams_shared.py` | 방 하나에 공유된 것(채팅에 붙인 파일 · 글에 적힌 문서함 링크와 웹 주소)을 이 PC 가 받아 둔 글에서 뽑아 한 줄씩의 목록으로 낸다. |  |
| `teams_transcript.py` | 통화 하나의 전사를 받아 이 PC 의 Teams 자료 폴더에 두고 말 조각으로 낸다 — 못 받았으면 왜 못 받았나와 사람이 할 일을 가른다. | 그 자리가 이 계정에 안 내준다는 답(`REFUSED`) |
| `teams_calls.py` | 회의 방의 통화 글을 통화 하나씩으로 묶어 언제 시작하고 끝났나 · 누가 얼마나 있었나 · 전사가 섰나를 낸다. | 회의가 끝나고 이만큼 지나도 전사가 안 서면 기다릴 일이 아니다(`LATE_S`) |
| `teams_ecm.py` | 문서함 문서의 보기 링크와 파일을 스킬 company-ecm 의 명령에서 받는다 — 문서는 열쇠로만 가리킨다. | 큰 문서를 받아 여는 데 몇 분이 든다(`HAND_S`) |
| `teams_folder.py` | Teams 자료 폴더(``teams_graph.home``)의 JSON 파일을 읽고 갈아 끼운다 — 채팅 손과 Teams 에이전트의 프로그램들이 한 폴더를 함께 쓴다. | 다른 프로세스가 그 순간 갈아 끼우거나 읽는 파일은 잠깐 뒤 풀린다(`TRIES` · `AGAIN_S`) |
| `teams_rooms.py` | 캐시에서 푼 글을 방과 사람의 말로 가린다 — 채팅 명령(``company_teams``)과 Teams 에이전트가 함께 쓴다. |  |
| `teams_shelf.py` | Teams 캐시에서 푼 것을 이 프로세스의 메모리에 들고 있다가, 다시 읽을 때 새로 선 것만 푼다. | 읽는 사이 앱이 파일을 갈아 끼우면 다시 읽는 수(`TRIES`) |
| `teams_web.py` | 웹 Teams 에서 내 글 하나를 지우고, 회의 주소로 연 「새 모임」 창을 보내고, 보낸 회의를 고치거나 취소하고, 끝난 회의의 전사를 받고, 회의의 자동 기록을 켠다 — 화면에서 누르는 것은 ``teams_web.js``(지우기) · ``teams_web_meeting.js``(회의 보내기) · ``teams_web_fix.js``(고치기 · 취소) · ``teams_web_transcript.js``(전사 받기) · ``teams_web_options.js``(자동 기록 켜기) · ``teams_web_login.js``(로그인), 창을 띄워 방을 찾는 바탕은 ``teams_web_page.js`` 다(뜰 때 최근 방이 저절로 열려 그 방의 새 글이 읽음이 될 수 있다). 여기는 그것을 한 번 부르고 띄운 Edge 를 거둔다. | teams_web.js 의 TOTAL_SECONDS 에 Edge 를 닫는 틈을 더한 것보다 길다(`RUN_S`) · 창 없이 들어가지나 · 사람이 창에서 로그인하는 동안(`LOOK_S` · `LET_IN_S`) · Edge 를 띄우고 닫는 틈(`CLOSING_S`) |
| `handout.py` | 채팅 손의 코드에서 다른 스킬(나의 Teams 에이전트 · 일정 · 회의실 · 회의록)이 실어 쓰는 이름을 파일마다 적은 표로, 여기 적힌 이름이나 그 꼴을 바꾸면 그 스킬도 같은 판에 고쳐야 한다. |  |
| `teams_body.py` | 보낼 글 하나를 Teams 가 받는 본문으로 짓는다 — 사람의 글 · 답장 · Teams 에이전트의 답이 다 이 한 자리를 지난다. | 이만큼 들여 쓴 줄은 앞 항목에 딸린다(`INDENT`) |
| `teams_cache.py` | Teams 앱(새 Teams · MSTeams 패키지)이 이 PC 에 받아 둔 채팅의 꼴 — 캐시 파일의 바이트를 메시지 줄과 방으로 푼다. | LevelDB 내부 열쇠의 꼬리(`TRAILER`) · 레코드 종류(`PUT`) · V8 이 두 바이트 글자를 짝수 자리에 맞추려 값 앞에 끼우는 바이트(`PADDING`) |
| `teams_graph.py` | 공식 API(Microsoft Graph)에 붙어 요청을 내는 줄 하나 — 화면 · 키보드 · 마우스를 안 건드린다. | 조용히 붙는 걸음 하나(`CONNECT_S`) · 사람이 로그인 창에서 고르고 치는 동안(`LOGIN_S`) · 답이 없던 로그인 창을 저절로 다시 띄우기까지(`WINDOW_REST_S`) · 다른 손의 로그인 창이 끝났나 보는 사이(`WINDOW_LOOK_S`) · 창을 여럿 띄우게 돼도 이 안에 끝낸다(`ALL_S`) · 요청 하나의 답(`ANSWER_S`) · 셸이 제 시한에 걸려 그 말을 낼 틈(`SLACK_S`) |
| `teams_open.py` | 사람의 화면에 Teams 창을 띄운다 — 회의의 참가 화면을 데스크톱 Teams 앱에 여는 주소가 여기 한 자리에서 정해진다. |  |
| `teams_unseen.py` | 이 PC 의 프로세스 하나가 여는 창을 뜨는 대로 감춘다 — 화면에도 작업 표시줄에도 안 선다. | 새 창을 다시 보는 틈(`LOOK_S`) · SW_HIDE(`HIDE`) |
| `teams_vtt.py` | Teams 전사 파일(.vtt)의 글을 말 조각의 목록으로 읽는다 — 언제부터 언제까지 · 누가 · 무슨 말. 파일도 망도 안 연다. |  |
| `teams_clip.ps1` | 클립보드에 파일을 얹었다가 있던 것을 돌려놓는다 — teams_draft.ps1 이 점으로 싣는다(. teams_clip.ps1). STA 셸에서만 돈다. |  |
| `teams_draft.ps1` | Teams 방 하나의 입력칸에 글 · 파일을 넣는다. |  |
| `teams_web.js` | 웹 Teams 에서 내가 보낸 글 하나를 지운다 — 두고 쓰는 프로필의 Edge 를 접어 띄워, 사람의 Edge · 앞 창 · 키보드를 안 건드린다. | 한 판의 위(`TOTAL_SECONDS`) · 방을 누른 뒤 그 방의 글이 서기까지(`ROOM_SECONDS`) · 누른 뒤 화면에서 글이 사라지기까지(`GONE_SECONDS`) · 옛 글을 찾아 위로 넘기는 위(`SCROLLS`) |
| `teams_web_fix.js` | 웹 Teams 의 일정 화면에서 내가 보낸 회의 한 건을 찾아 편집 양식을 읽고, 사람이 본 판과 같을 때만 취소하거나 시각 · 제목을 고친다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 Edge · 앞 창 · 키보드를 안 건드린다. | 한 판의 위(`TOTAL_SECONDS`) · 주를 연 뒤 그 주의 카드가 서기까지(`CARDS_SECONDS`) · 주를 넘긴 뒤 그 주의 카드로 갈리기까지(`WEEK_MS`) · 가리킨 주로 다시 넘겨 보는 위(`TURNS`) · 카드를 누른 뒤 미리 보기가 서기까지(`PEEK_SECONDS`) · 「편집」을 누른 뒤 양식이 서기까지(`FORM_SECONDS`) · 양식이 선 뒤 칸이 다 채워지기까지(`SETTLE_MS`) · 양식의 설명 · 미리 보기에 참가 링크가 서기까지(`LINK_SECONDS`) · 칸에 넣은 값이 서기까지(`FIELD_SECONDS`) · 취소 확인 창이 뜨기까지(`BOX_SECONDS`) · 누른 뒤 창이 닫히기까지(`GONE_SECONDS`) · 바꾼 것이 일정 화면에 서기까지(`LAND_SECONDS`) |
| `teams_web_login.js` | 두고 쓰는 프로필이 웹 Teams 에 들어가나 본다 — 일의 shown 이 참이면 사람이 로그인할 창으로 띄워 들어갈 때까지 기다린다. | Edge 가 뜨고 첫 화면이 열리기까지(`OPEN_SECONDS`) |
| `teams_web_meeting.js` | 웹 Teams 의 「새 모임」 창을 회의 경로로 열어, 채워진 칸이 부른 쪽이 본 판과 같을 때만 보내기를 누른다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 Edge · 앞 창 · 키보드를 안 건드린다. | 한 판의 위(`TOTAL_SECONDS`) · 경로를 바꾼 뒤 창이 서기까지(잰 것 1 초 안팎)(`FORM_SECONDS`) · 창이 선 뒤 참석자 · 설명이 다 채워지기까지(`SETTLE_MS`) · 누른 뒤 창이 닫히기까지(잰 것 1 초 안팎)(`GONE_SECONDS`) |
| `teams_web_options.js` | 내가 주최한 Teams 회의 하나의 「회의 옵션」을 열어 자동 기록을 켜고, 옵션을 다시 열어 켜진 것을 본 뒤에만 켰다고 답한다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 Edge · 앞 창 · 키보드를 안 건드린다. | 한 판의 위(`TOTAL_SECONDS`) · 옵션 주소로 간 뒤 화면이 서기까지(`OPEN_SECONDS`) · 화면이 선 뒤 칸이 서기까지(`FIELD_SECONDS`) · 칸의 글자가 이만큼 안 바뀌면 다 읽어 온 것이다(`SETTLE_MS`) · 누른 뒤 고를 줄 · 고른 값이 서기까지(`STEP_SECONDS`) · 저장을 누른 뒤 단추가 다시 잠기기까지(`SAVE_SECONDS`) |
| `teams_web_page.js` | 두고 쓰는 프로필의 Edge 를 접어 띄워 웹 Teams 한 화면을 열고, 받은 일을 그 화면에 돌린 뒤 Edge 를 닫는다 — 웹 Teams 를 다루는 손 (teams_web.js · teams_web_meeting.js · teams_web_fix.js · teams_web_transcript.js · teams_web_options.js · teams_web_login.js · 스킬 company-teams-agent 의 agent_face_web.js)이 함께 쓰는 바탕이다. | 로그인과 방 목록이 서기까지(`READY_SECONDS`) |
| `teams_web_transcript.js` | 끝난 Teams 회의의 전사(.vtt) 글을 웹 Teams 화면 안에서 받는다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 화면을 안 건드리고, 아무 탭도 안 누른다. | 한 판의 위(`TOTAL_SECONDS`) · 부름 하나의 답(`ANSWER_MS`) |

**다른 스킬에서 빌려 쓰는 것** — 고칠 동작이 여기 있으면 그 스킬의 파일을 고친다. 빌려 쓰는 스킬이 다 함께 바뀐다

| 파일 | 맡은 일 |
|---|---|
| `company-ecm/company_ecm.py` | 문서함 명령을 치면 맨 먼저 도는 입구다 — 틀린 인자는 로그인 없이 바로 멈추고, 문서를 띄울 명령은 평소 EP 로그인이 없으면 멈추고, 읽는 명령은 세션이 끊겼으면 새로 받아 한 번 더 도는 것이 여기서 정해지고, 명령마다의 인자는 `ecm` 의 표가, 하는 일과 말은 그 표의 줄이 가리키는 `ecm_<일>.py` 가 든다. |
| `ep-login/edge_cdp.js` | 메일 · 게시판 · Teams 의 화면을 움직이는 코드가 Edge 와 말을 주고받는 길을 댄다 — Edge 의 답 하나를 몇 초 기다리나, 화면이 서기를 얼마 사이로 다시 보나, 못 붙었거나 탭이 멈췄을 때의 말, 일을 시작하기 전에 평소 로그인을 빌리나가 여기서 정해진다. |
| `ep-login/edge_process.js` | Edge 를 어디서 찾고 어떤 깃발로 띄우며 어느 포트를 먼저 보나를 정한다 — 포트가 열리기를 몇 초 기다리나, 세션이 사는 Edge 를 어떻게 가리나, 탭 목록 · 새 탭 · 탭 닫기가 여기 있고, 열린 화면 안에서 주고받는 말은 `edge_cdp.js` 가 든다. |
| `ep-login/ep_command.py` | 회사 스킬의 명령이 똑같이 쓰는 답과 멈춤의 꼴을 정한다 — 종료 값의 뜻과 「세션이 끊겼다 · 서버가 느리다」 뒤의 다음 걸음, 긴 답을 어디서 자르나, 받는 날 말(오늘 · 내일 · … |
| `ep-login/ep_session.py` | 회사 스킬이 사내 서버에 묻는 길을 댄다 — 있는 세션 파일로 먼저 묻고 거절되면 새로 받아 한 번 더 하기, 세션을 받는 시한, 한 서버에 한꺼번에 보내는 수와 쉬는 사이를 지키기(값은 `server_pace.toml`), 서버가 거절 · 끊김 · … |

<!-- /drawn:file-map -->
