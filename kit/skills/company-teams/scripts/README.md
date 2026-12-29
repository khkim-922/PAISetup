# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가를 가른다.** 시킨 말을 어떻게 받나는 글이, 한도 · 거르기 · 보내는 길 · 답에 서는 칸은 코드가 정한다.

| 글 | 여기서 정하는 것 |
|---|---|
| `SKILL.md` | 보내기 · 지우기 전에 묻거나 보일까 · 찾은 것을 어떻게 답하나 · 문서함 문서를 링크로 보낼까 파일로 보낼까 |
| `references/SOURCES.md` | (캐시 · Graph · 봇 서버 · 웹 Teams 에서 잰 사실과 아직 못 잰 것 — 「이게 되나」는 여기서 먼저 본다) |

명령은 `company_teams.py` 로 들어온다. 방에서 스스로 답하는 「나의 Teams 에이전트」는 스킬 company-teams-agent 이고, 이 폴더의 코드에서 `handout.py` 에 적힌 이름만
빌려 쓴다. 이 스킬은 에이전트의 코드를 싣지 않는다.

## 파일마다 맡은 일

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `company_teams.py` | Teams 채팅 손의 명령 — 이 PC 의 Teams 앱이 받아 둔 채팅을 찾고 · 읽고, 붙은 파일을 받고, 방에 글을 보내고 · 답장을 달고 · 지울 글을 보인 뒤 지우고 · 입력칸에 넣어 둔다. | rooms 가 싣는 방 수(`MOST_ROOMS`) · 방 하나에 싣는 참여자 수(`MOST_MEMBERS`) · read 가 기간 없이 싣는 마지막 줄 수(`READ_LAST`) · find 가 싣는 줄 수(`MOST_FIND`) · fit 뒤에 붙는 칸(dropped · more · no_text · unread_note)의 자리(`TAIL_ROOM`) · 글 하나의 위(`LINE_CHARS`) · 창을 다루다 멈춘 까닭의 위(`WHY_CHARS`) · 답장 줄에 싣는 원글의 위(`QUOTE_CHARS`) · 지우기 확인 열쇠의 길이(`KEY_CHARS`) · 창 · 입력칸 기다리기를 다 채워도 남는 위(`DRAFT_SECONDS`) · 큰 파일 하나를 받는 동안(`FETCH_S`) |
| `teams_bot.py` | 등록한 에이전트의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 에이전트가 든 방에 제 이름과 아이콘으로 글이 선다. | 봇 서버의 답을 기다리는 끝(`ANSWER_S`) · 토큰이 끝나기 이만큼 앞에서 새로 받는다(`EARLY_S`) |
| `teams_bot_key.py` | 에이전트의 비밀 키를 이 PC 의 이 윈도 사용자만 풀 수 있게 잠가 둔다 — Teams 자료 폴더의 파일 하나를 만진다. | CRYPTPROTECT_UI_FORBIDDEN(`NO_WINDOW`) |
| `teams_send.py` | Teams 방에 글 하나를 보낸다 — 사람의 글 · 인용 답장 · Teams 에이전트의 답이 다 이 손을 지난다. | 글에 넣는 그림의 위(`PICTURES_MOST`) · 느린 사내망에서 올라가는 빠르기(`UP_BYTES_S`) |
| `teams_ecm.py` | 문서함 문서의 보기 링크와 파일을 스킬 company-ecm 의 명령에서 받는다 — 문서는 열쇠로만 가리킨다. | 큰 문서를 받아 여는 데 몇 분이 든다(`HAND_S`) |
| `teams_files.py` | 내 OneDrive 에 파일을 올려 그 방 사람에게 열어 주고(누가 열 수 있고 못 여는지의 말 ``opens`` 도 여기서 짓는다), 방에 올라온 파일을 받는다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다. | 한 번에 올리는 길(PUT content)의 위(`MOST_BYTES`) |
| `teams_folder.py` | Teams 자료 폴더(``teams_graph.home``)의 JSON 파일을 읽고 갈아 끼운다 — 채팅 손과 Teams 에이전트의 프로그램들이 한 폴더를 함께 쓴다. | 다른 프로세스가 그 순간 갈아 끼우거나 읽는 파일은 잠깐 뒤 풀린다(`TRIES` · `AGAIN_S`) |
| `teams_rooms.py` | 캐시에서 푼 글을 방과 사람의 말로 가린다 — 채팅 명령(``company_teams``)과 Teams 에이전트가 함께 쓴다. |  |
| `teams_shelf.py` | Teams 캐시에서 푼 것을 이 프로세스의 메모리에 들고 있다가, 다시 읽을 때 새로 선 것만 푼다. | 읽는 사이 앱이 파일을 갈아 끼우면 다시 읽는 수(`TRIES`) |
| `teams_web.py` | 웹 Teams 에서 내 글 하나를 지운다 — 방을 열어 누르는 것은 ``teams_web.js``, 창을 띄워 방을 찾는 바탕은 ``teams_web_page.js`` 다(뜰 때 최근 방이 저절로 열려 그 방의 새 글이 읽음이 될 수 있다). 여기는 그것을 한 번 부르고 띄운 Edge 를 거둔다. | teams_web.js 의 TOTAL_SECONDS 에 Edge 를 닫는 틈을 더한 것보다 길다(`RUN_S`) |
| `handout.py` | 채팅 손의 코드에서 다른 스킬(나의 Teams 에이전트)이 실어 쓰는 이름을 파일마다 적은 표로, 여기 적힌 이름이나 그 꼴을 바꾸면 그 스킬도 같은 판에 고쳐야 한다. |  |
| `teams_body.py` | 보낼 글 하나를 Teams 가 받는 본문으로 짓는다 — 사람의 글 · 답장 · Teams 에이전트의 답이 다 이 한 자리를 지난다. | 이만큼 들여 쓴 줄은 앞 항목에 딸린다(`INDENT`) |
| `teams_cache.py` | Teams 앱(새 Teams · MSTeams 패키지)이 이 PC 에 받아 둔 채팅의 꼴 — 캐시 파일의 바이트를 메시지 줄과 방으로 푼다. | LevelDB 내부 열쇠의 꼬리(`TRAILER`) · 레코드 종류(`PUT`) · V8 이 두 바이트 글자를 짝수 자리에 맞추려 값 앞에 끼우는 바이트(`PADDING`) |
| `teams_graph.py` | 공식 API(Microsoft Graph)에 붙어 요청을 내는 줄 하나 — 화면 · 키보드 · 마우스를 안 건드린다. | 조용히 붙기(`CONNECT_S`) · 사람이 로그인 창에서 고르고 치는 동안(`LOGIN_S`) · 요청 하나의 답(`ANSWER_S`) · 셸이 제 시한에 걸려 그 말을 낼 틈(`SLACK_S`) |
| `teams_unseen.py` | 이 PC 의 프로세스 하나가 여는 창을 뜨는 대로 감춘다 — 화면에도 작업 표시줄에도 안 선다. | 새 창을 다시 보는 틈(`LOOK_S`) · SW_HIDE(`HIDE`) |
| `teams_clip.ps1` | 클립보드에 파일을 얹었다가 있던 것을 돌려놓는다 — teams_draft.ps1 이 점으로 싣는다(. teams_clip.ps1). STA 셸에서만 돈다. |  |
| `teams_draft.ps1` | Teams 방 하나의 입력칸에 글 · 파일을 넣는다. |  |
| `teams_graph.ps1` | Microsoft Graph 에 한 번 붙어 받은 요청을 차례로 낸다. |  |
| `teams_web.js` | 웹 Teams 에서 내가 보낸 글 하나를 지운다 — 두고 쓰는 프로필의 Edge 를 접어 띄워, 사람의 Edge · 앞 창 · 키보드를 안 건드린다. | 한 판의 위(`TOTAL_SECONDS`) · 방을 누른 뒤 그 방의 글이 서기까지(`ROOM_SECONDS`) · 누른 뒤 화면에서 글이 사라지기까지(`GONE_SECONDS`) · 옛 글을 찾아 위로 넘기는 위(`SCROLLS`) |
| `teams_web_page.js` | 두고 쓰는 프로필의 Edge 를 접어 띄워 웹 Teams 한 화면을 열고, 받은 일을 그 화면에 돌린 뒤 Edge 를 닫는다 — 웹 Teams 를 다루는 손 (teams_web.js · 스킬 company-teams-agent 의 agent_face_web.js)이 함께 쓰는 바탕이다. | 로그인과 방 목록이 서기까지(`READY_SECONDS`) |

**다른 스킬에서 빌려 쓰는 것** — 고칠 동작이 여기 있으면 그 스킬의 파일을 고친다. 빌려 쓰는 스킬이 다 함께 바뀐다

| 파일 | 맡은 일 |
|---|---|
| `company-ecm/company_ecm.py` | 문서함 명령을 치면 맨 먼저 도는 입구다 — 틀린 인자는 로그인 없이 바로 멈추고, 문서를 띄울 명령은 평소 EP 로그인이 없으면 멈추고, 읽는 명령은 세션이 끊겼으면 새로 받아 한 번 더 도는 것이 여기서 정해지고, 명령마다의 인자와 하는 일 · 말은 `ecm` 이 든다. |
| `ep-login/edge_cdp.js` | 메일 · 게시판 · Teams 의 화면을 움직이는 코드가 Edge 와 말을 주고받는 길을 댄다 — Edge 의 답 하나를 몇 초 기다리나, 화면이 서기를 얼마 사이로 다시 보나, 못 붙었거나 탭이 멈췄을 때의 말, 일을 시작하기 전에 평소 로그인을 빌리나가 여기서 정해진다. |
| `ep-login/edge_process.js` | Edge 를 어디서 찾고 어떤 깃발로 띄우며 어느 포트를 먼저 보나를 정한다 — 포트가 열리기를 몇 초 기다리나, 세션이 사는 Edge 를 어떻게 가리나, 탭 목록 · 새 탭 · 탭 닫기가 여기 있고, 열린 화면 안에서 주고받는 말은 `edge_cdp.js` 가 든다. |
| `ep-login/ep_command.py` | 회사 스킬의 명령이 똑같이 쓰는 답과 멈춤의 꼴을 정한다 — 종료 값의 뜻과 「세션이 끊겼다 · 서버가 느리다」 뒤의 다음 걸음, 긴 답을 어디서 자르나, 받는 날 말(오늘 · 내일 · … |
| `ep-login/ep_session.py` | 회사 스킬이 사내 서버에 묻는 길을 댄다 — 있는 세션 파일로 먼저 묻고 거절되면 새로 받아 한 번 더 하기, 세션을 받는 시한, 한 서버에 한꺼번에 보내는 수와 쉬는 사이를 지키기(값은 `server_pace.toml`), 서버가 거절 · 끊김 · … |

<!-- /drawn:file-map -->
