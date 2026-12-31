# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가를 가른다.** 말할까 · 가만히 있을까 · 먼저 물을까 · 무엇을 보일까는 AI 가 읽는 글이 정하고, 한도 · 시각 · 알림 · 누구의 말을 받나 · 어디에 올리나는 코드가 정한다. 둘 다 아래 표에 있다.

명령은 `teams_ai.py` 로 들어온다. 에이전트가 켜져 있으면 `agent_watch` 가 새 글을 듣고 `dispatch_desk` 가 어느 파견의 차례를 여나 정한다. 누구의 말이고 누구에게 가나는
`dispatch_route` 가 가른다. 차례가 낸 답과 여쭘을 누구에게 보내나는
`dispatch_deliver` 가 정하고, 방에 올리는 글은 `dispatch_post` → `agent_voice` → `agent_send` 로 나간다.

| 새 글 | 가는 데 |
|---|---|
| 파견이 간 방의 글 | 그 방의 파견 — 파견서의 「듣는 말」 이 정한 것만 |
| 에이전트와의 1:1 채팅에 켠 사람이 적은 글 | 지휘소의 대화. 맡긴 대화를 「!이름」 으로 부른 말만 그 대화로 간다 |
| 안 보낸 방에 켠 사람이 적은 「!이름 소환」 | 지휘소의 대화 — 조건을 정해 「승인 기다림」으로 보낸다. 그 밖의 글은 누가 불러도 안 듣는다 |
| 승인을 기다리는 파견의 방에서 켠 사람이 그 파견에게 한 말 | 지휘소의 대화 |
| 회의가 끝났다는 글 · 회의록을 여쭌 뒤 회의 방에 선 글 | `dispatch_minutes` |
| 「멈춰」 | 도는 차례를 바로 끊는다 |

AI 에 넘기는 글은 이것들이다.

| 글 | 누가 읽나 | 여기서 정하는 것 |
|---|---|---|
| `SKILL.md` · `agent-setup.md` · `agent-face.md` · `agent-use.md` | PC 의 AI 와 지휘소의 대화 | 켜고 고치는 법 · 처음 쓰는 사람에게 보이는 안내 · 아이콘과 등록 · 자세한 사실(차례대로) |
| `roles.toml` | `dispatch send --as` | 역할마다 채워 두는 파견서의 칸 |
| `dispatch_words.py` 의 `ROLE` · `HELPER` · `COMMANDER` | 파견의 대화 · 1:1 채팅에서 맡긴 대화 · 지휘소의 대화 | 자리를 알리는 글과 답에 적는 표지 · 일을 언제 따로 맡기고 어디에 잇고 무엇을 거두나 |
| `dispatch_words.py` 의 `MILESTONES` | 맡긴 대화 · 지휘소의 대화 | 긴 일의 도중에 무엇을 언제 한 줄로 알리나 |
| `dispatch_words.py` 의 `SUMMONED` · `OFFER_ANSWERED` | 지휘소의 대화 | 소환과 승인의 답을 받아 하는 일. 방에 서는 조건 글은 `OFFER` 다 |
| `dispatch_minutes_ai.py` 의 `READS` · `WRITES` | 「네」 인가를 읽는 대화 · 회의록을 짓는 대화 | 짓는 법은 스킬 meeting-minutes 의 `SKILL.md` 가 든다 |
| `dispatch_command.py` 의 `--help` 와 답의 `next` | 지휘소의 대화 | 보내고 · 바꾸고 · 거두는 법 |

캐시 읽기 · 보내기 · 봇 서버 · 접은 Edge 는 채팅 손(스킬 company-teams)의 것을 빌려 쓴다 — 지도 끝의 「다른 스킬에서 빌려 쓰는 것」 이 그 파일을 댄다.

## 기능마다의 조각

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
### 에이전트를 켜고 · 끄고 · 맞춘다

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `teams_ai.py` | 「나의 Teams 에이전트」를 켜고 · 끄고 · 맞추고 · 살피고, 방에 파견을 보내고 바꾸고 거두는 명령이다. | 됐다 · 손이 안 섰다 · 인자가 틀렸거나 못 켰거나 여쭐 것이 있다 · 캐시를 못 읽었다(`EXIT_OK` · `EXIT_STOPPED` · `EXIT_ARGS` · `EXIT_CACHE`) · 지켜보는 손이 멈추기를 기다리는 끝(`STOP_S`) · 로그인한 뒤 회사 망과 앱이 서기를 기다리며 다시 해 보는 수와 틈(`BACK_TRIES` · `BACK_EACH_S`) · Teams 로그인이 안 되면 이만큼은 창 없이 해 보고 그다음에 로그인 창을 띄운다(`QUIET_TRIES`) |
| `agent_desk.py` | 방에서 하던 대화를 켠 사람이 자리에서 이어 가게 이 PC 에 연다 — Claude 면 VS Code 의 작업 폴더 창에, 그 길이 없거나 Copilot · Codex 면 새 콘솔 창에. 여는 몸은 일일 보고의 부탁 단추(``asks``)와 같다. |  |
| `agent_side.py` | Teams 에이전트가 어느 AI 로 하나 — 고름은 일일 보고와 하나를 함께 쓴다(``app_choice``). 여기는 이 에이전트에 되나를 재고, 고르신 쪽으로 바꾸고, 지금 누구의 사용량으로 도는지 말로 짓는다. |  |
| `agent_settings.py` | Teams 에이전트의 설정과 기록 — 어느 방에서 어떤 이름으로 듣나, 어느 글에 답했나, 방 하나를 켜거나 끌 때 나머지 방과 방마다의 설정이 어떻게 되나, 지난 일. 에이전트의 자료 폴더의 파일을 만지고(방의 이름만 받아 둔 채팅에서 찾는다), 방에는 말하지 않는다. | 이 안에 답한 남의 에이전트만 센다(`NAMESAKE_DAYS`) |
| `agent_wake.py` | PC 를 다시 켜고 로그인하면 Teams 에이전트가 스스로 다시 듣게 하는 작업 하나 — 켤 때 걸고, 켠 데가 없어지면 지운다. | 못 켠 까닭을 띄운 창이 닫히기를 기다리는 끝(`LIMIT_MIN`) · MB_ICONWARNING · MB_SYSTEMMODAL(맨 앞) · MB_SETFOREGROUND(`WARN`) |

### 내가 연 회의의 방에 미리 들어가 있고, 끝나면 회의록을 지을지 물어 켠 사람에게 보인다

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `dispatch_early.py` | 내가 연 회의의 방에 시작 5 분 전부터 에이전트를 미리 들여 — 늦게 알았으면 회의 중에라도 — 회의 중에 그 방에 보내시거나 끝나고 회의록을 여쭐 때 들어오는 몇 분을 기다리지 않게 한다. |  |
| `dispatch_minutes.py` | 내가 연 회의가 끝나면 그 방에 회의록을 지을지 한 번 묻고, 참석자가 「네」 하면 지어 켠 사람의 1:1 채팅에 보인다. | 끝난 지 이보다 오랜 회의는 묻지 않는다(`WITHIN_S`) · 답을 기다리는 끝(`ANSWER_S`) · 사람이 이만큼은 들어온 통화라야 회의다(`LEAST`) |
| `dispatch_record.py` | 켠 사람이 Teams · 아웃룩에서 손으로 잡은 앞둔 회의에 자동 기록을 켠다 — 뜰 때와 그 뒤 하루마다, 오늘의 회사 일정에 새 회의가 섰을 때(``dispatch_today``), 회의를 잡는 스킬이 새 회의를 잡은 뒤에 앞 7일을 보고, 일정 · 방 열쇠를 못 읽었거나 켜다 만 회의가 있으면 한 시간 뒤 다시 본다. | 일정 · 방 열쇠를 못 읽었거나 켜다 말았으면 하루를 안 기다린다(`EACH_S` · `AGAIN_S`) · 잡는 스킬이 회차마다 기록을 켜는 동안에는 웹 Teams 를 안 뺏는다(`BOOKED_S`) |
| `dispatch_minutes_mine.py` | 켠 사람이 「이 회의 회의록은 내가 받겠다」고 하신 회의를 적어 두고, 끝나면 회의록을 지어 그분과의 1:1 에만 준다 — 남이 연 회의도 된다. |  |
| `dispatch_minutes_ai.py` | 회의록에서 뜻을 읽는 일 둘을 모델에게 맡긴다 — 방에 선 글이 그 물음의 답인가, 회의의 말에서 무엇을 회의록에 적나. 모델에는 명령도 메일도 채팅도 없다. | 점검에 떨어진 회의록을 모델이 고치는 판의 수(`FIXES`) |
| `dispatch_minutes_book.py` | 회의록이 어디까지 갔나를 얇은 층들에 적는다 — 물음 · 지은 것 · 그만두라는 말. 회의와 통화는 안 적는다: 방에 선 통화 글(``teams_calls``)이 원본이다. |  |
| `dispatch_minutes_calls.py` | 회의 방에 선 통화 글에서 회의 하나를 읽는다 — 회의는 방과 날이다: 나갔다 다시 연 통화는 번호가 새로 서고 방은 같다. |  |
| `dispatch_today.py` | 오늘의 회사 일정에 못 보던 회의가 섰나 — 손으로 잡아 그날 하는 회의를, 웹 Teams 를 열지 않고 알아챈다. | 못 읽었으면 이만큼 쉰다(`AGAIN_S`) |

### 방마다 AI 대화를 파견한다 — 파견서 한 장이 그 대화의 조건이다

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `dispatch_gate.py` | Copilot 의 파견이 연 명령만 돌게 하는 입구 — Copilot 은 명령의 첫 낱말만 가리므로, 연 명령을 다 이 이름 하나로 부르게 하고 여기서 하나씩 댄다. |  |
| `dispatch_desk.py` | 들은 글을 파견마다의 줄에 세우고, 때가 되면 그 파견의 차례를 열어 끝을 맺고, 멈추라면 끊는다. | 1:1 방과 맡은 일로 온 말은 이만큼만 기다린다(`SPLIT_S`) · 방에서 못 나왔으면 다시 해 보는 틈(`LEAVE_S`) · 켠 사람이 시킨 차례가 이보다 길면 하고 있다고 한 번 알린다(`SLOW_S`) |
| `dispatch_deliver.py` | 파견의 한 차례가 낸 답 · 여쭘 · 끝을 받을 쪽에 보낸다 — 그 방에, 켠 사람과의 1:1 채팅에, 그 일을 맡긴 지휘소의 대화에. |  |
| `dispatch_command.py` | 파견 · 바꾸기 · 전하기 · 거두기 · 현황 · 역할 틀 명령을 받아 파견서를 고치고 다음 걸음을 낸다. |  |
| `dispatch_post.py` | 파견의 글을 제 방에, 여쭘과 알림을 지휘소에 올린다 — 올리기 전에 적어 두어, 로그인이 끊긴 채 PC 가 꺼져도 다음 판이 올린다. |  |
| `dispatch_rest.py` | 한동안 말이 없는 대화를 요약해 둔다 — 캐시가 식기 전이라 앞 대화를 싸게 읽어 줄이고, 뒤에 오는 말은 줄인 것부터 읽는다. | 앱의 캐시가 식기 전이라야 앞 대화를 싸게 읽어 줄인다(`REST_S`) |
| `dispatch_shift.py` | 하던 대화를 새 대화로 넘길 때인가 가르고, 새 대화가 이어받을 글을 하던 대화에게 받아 둔다. | 넘길 글을 기다리는 끝(`WRITE_S`) |
| `dispatch_carries.py` | 파견이 갖고 가는 회사 기능과 빼고 가는 기능을 이름으로 가른다 — 켠 사람이 보고 넣고 뺄 것을 고르는 두 줄의 재료다. |  |
| `dispatch_leave.py` | 거둔 파견의 앱이 그 방에서 나갈지 남을지 가르고, 나갈 것을 내보낸다. |  |
| `dispatch_turn.py` | 파견 하나의 차례를 앱으로 띄워 답을 받는다. |  |
| `dispatch_carry.py` | 전에 쓰던 방 설정 · 만든 에이전트 · 맡긴 일을 파견서로 한 번 옮긴다. |  |
| `dispatch_shared.py` | 보낸 방에 공유된 파일과 링크의 목록을 그 방의 에이전트가 읽을 자리에 적고, 에이전트가 고른 파일을 받아 그 자리를 건넨다. |  |
| `dispatch_terms.py` | 파견서의 조건을 앱의 실행 옵션으로 옮기고, 그 앱이 못 거는 것을 사람 말로 낸다 — 깃발의 표는 agent-envelope 의 ``launch_options`` 가 든다. |  |
| `dispatch_app.py` | 파견의 대화가 쓸 앱을 고르고 그것을 띄울 때 댈 것을 낸다 — 어느 앱이고 어떤 모델로 띄우나는 일일 보고가 맡긴 일과 한 자리(``talk_line``)를 따르고, 앱마다 다른 깃발은 ``dispatch_claude`` · ``dispatch_copilot`` · ``dispatch_codex`` 가 든다. |  |
| `dispatch_helpers.py` | 방에 보낸 대화가 긴 일을 뒤에 맡기게 한다 — 맡을 대화를 세우거나 하던 대화에 잇고, 지금 무엇을 하나를 대고, 그 방의 파견과 함께 거둔다. | 한 방이 한꺼번에 돌리는 일의 끝(`MOST`) · 도는 차례가 끊기기를 기다리는 끝(`STOP_S`) |
| `dispatch_scene.py` | 방에 선 글에서 파견이 볼 것을 고른다 — 글이 온 방의 사정, 이번 차례에 건넬 글과 그림. 이 PC 의 Teams 캐시를 읽는다. | 답할 글과 그 글에 옮겨 온 글의 끝(`ORIGINAL_CHARS`) · 새 대화에 싣는 앞 글의 수(`BEFORE`) · 함께 싣는 글 하나의 끝 · 그 합의 끝(`ROW_CHARS` · `ALL_CHARS`) |
| `dispatch_codex.py` | 파견의 대화를 이 PC 의 Codex CLI 로 잇는 손가락 — ``dispatch_claude`` 와 같은 이름들을 낸다. | 고를 수 있는 모델을 묻고 기다리는 끝(`LISTED_S`) |
| `dispatch_copilot.py` | 파견의 대화를 회사 Copilot CLI 로 잇는 손가락 — ``dispatch_claude`` 와 같은 이름들을 낸다. | 도움말을 기다리는 끝 · 한 번 받은 목록을 다시 쓰는 동안(초)(`HELP_S` · `ASKED_S`) |
| `dispatch_hub.py` | 켠 사람과의 1:1 채팅을 맡은 파견(지휘소)을 세워 두고, 켠 사람이 부르는 이름을 파견서에 맞춘다. |  |
| `dispatch_note.py` | 명령이 지켜보는 손에 건네는 쪽지 — 무엇을 들 수 있고, 받은 손이 그 파견의 장부를 어떻게 고치나. | 현황에 보일 시킨 말의 수와 하나의 끝(`JOBS_KEPT` · `JOB_CHARS`) |
| `dispatch_place.py` | 파견이 일할 자리(빈 폴더 · 저장소의 마지막 커밋 · 제 워크트리)를 세우고 거두며, 합치지 않은 고침이 있나 본다. |  |
| `dispatch_present.py` | 그 방에 먼저 와 있는 에이전트를 댄다 — 내 파견은 파견서로, 남의 것은 Microsoft Graph 의 「방에 깔린 앱」으로 안다. |  |
| `dispatch_rooms.py` | 사람이 부르는 말(방 이름 · 상대의 이름)로 방을 찾고, 아직 없는 1:1 방을 회사 메일로 연다. | 방의 이름을 못 찾았을 때 댈 이름의 수(`NEAR`) · 같은 이름의 방을 가려 보일 때 댈 사람의 수(`SHOWN`) |
| `dispatch_book.py` | 파견마다의 폴더에서 파견서와, 그 대화의 번호 · 읽은 데 · 밀린 말 · 열린 여쭘을 들고 낸다. | 1:1 채팅의 대화가 맡겨 두는 대화의 끝(`HELPERS_MOST`) · 거둔 뒤 방에서 나가 보는 수(`LEAVES`) |
| `dispatch_files.py` | 방의 글에 붙은 그림과 파일을 받아 파견의 폴더에 놓고, 그 자리를 글에 적을 줄로 낸다. |  |
| `dispatch_route.py` | 글 하나가 어느 파견에게 가는지, 누구의 말인지 정한다 — 방의 사정(``Room``)만 보고, 파일도 망도 안 연다. |  |
| `dispatch_words.py` | 대화에 건넬 글(자리 글 · 이번 차례의 자료)을 짓고, 답에 선 표지를 가른다. |  |
| `dispatch_claude.py` | 파견의 대화를 이 PC 의 Claude Code 로 잇는 손가락 — 이 도구에만 있는 깃발과, 그것이 내는 사건 줄을 읽는 법. 띄우지 않는다. |  |
| `dispatch_run.py` | 대화 한 차례의 명령줄을 띄워 끝까지 읽는다 — 답이 나오는 대로 넘기고, 멈추라면 자식까지 끊는다. | 프로그램이 끝난 뒤 남은 출력을 기다리는 끝(`TAIL_S`) · 사건이 아닌 줄(오류 글)의 끝을 이만큼 든다(`TOLD_LINES`) |
| `dispatch_sheet.py` | 파견서 한 장의 칸을 정하고, 값을 가려 사람이 읽는 글로 쓰고 되읽는다. | 소개 한 문장의 끝(`INTRO_CHARS`) |
| `dispatch_heard.py` | 앱의 손가락들(``dispatch_claude`` · ``dispatch_copilot`` · ``dispatch_codex``)이 함께 쓰는 것 — 사건 하나에서 읽은 것의 꼴과, 부른 도구를 밖에서 휴대폰으로 읽는 분이 알아들을 「지금 하는 일」 한마디로 바꾸는 표. |  |
| `dispatch_model.py` | 세 앱의 모델과 노력 정도를 부르는 이름 — 기본으로 쓰는 모델은 맡기기 모델 표(agent-envelope 의 ``models.conf``) 한 곳에서 읽는다. |  |
| `dispatch_tempo.py` | 단체방에서 부르지 않은 이야기를 지금 읽어 볼 때인가를, 그 방의 말이 오가는 속도로 가른다. | 한 말을 여러 글로 나눠 적는 사이(`WORDS_S`) · 이만큼 말이 없으면 그 이야기는 끝난 것이다(`OVER_S`) · 여느 틈의 이 배만큼 말이 없으면 이야기가 한 번 멎은 것이다(`LULL`) · 속도를 재는 틈의 수(`RECENT`) · 안 멎고 이만큼 주고받으면 그 사이에라도 읽는다(`MANY`) |

### 방의 글을 듣고 · 읽고 · 올린다

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `agent_watch.py` | 지켜보는 손 — 새 글을 2 초마다 보고 파견들의 자리(``dispatch_desk``)에 넘긴다. | 띄운 손이 서기를 기다리는 끝(`START_S`) · 새 글을 보는 틈(`POLL_S`) · 어디까지 들었나를 적는 틈(`HEARD_EACH_S`) · 휴대폰에서 적은 글이 이 PC 의 앱에 닿기까지 늦는 몫(`LATE_S`) · 비킨 자리를 이어받으려 보는 틈(`STEP_IN_S`) |
| `agent_voice.py` | 대화의 답을 방에 차례로 올린다 — 대화의 답은 고쳐 쓰지 않고, 길면 문단 사이에서 여러 글로 나누고, 답이 댄 파일을 붙인다. |  |
| `agent_send.py` | 에이전트의 글을 에이전트의 이름과 아이콘으로 올린다 — 아직 그 방에 없으면 먼저 들어가고(``agent_stand``), 그 방에서 처음 말하면 누구의 에이전트인지 밝힌다(``agent_intro``). | 에이전트가 글에 넣을 수 있는 그림 하나의 위(`PICTURE_BYTES`) |
| `agent_stand.py` | 에이전트가 말할 방에 제 이름으로 서게 하고, 볼일이 끝난 방에서 나오게 한다 — 아직 그 방에 없으면 말하기 전에 스스로 들어간다. | 못 들어간 방에 다시 들어가 보는 틈(`AGAIN_S`) · 웹 Teams 화면이 잇달아 이만큼 안 열리면 못 들어간 것으로 친다(`OPEN_TRIES`) · 방금 연 방이 이 PC 의 캐시에 서기를 기다리는 끝과 틈(`LANDS_S` · `LOOK_S`) |
| `agent_intro.py` | 에이전트가 처음 하는 말 — 방에서 처음 말할 때 누구의 에이전트인지 밝히는 한 줄과, 켠 사람과의 1:1 방에 서는 첫 인사. |  |
| `agent_home.py` | 에이전트가 켠 사람과 둘이 말하는 1:1 방 — 이름과 아이콘을 등록해야 생긴다. | 연 방이 섰나를 다시 묻는 틈(`SEEN_S`) · 못 연 방을 다시 여는 틈(`FIRST_GAP_S` · `LAST_GAP_S`) |
| `agent_rejoin.py` | 회사 Teams 로그인이 풀려 있는 동안 창 없이 다시 붙어 본다 — 망이 잠깐 끊겨 풀린 것은 저장된 로그인으로 저절로 이어진다. | 다시 붙어 보는 틈(`EACH_S`) |
| `agent_pictures.py` | 답할 글에 붙은 그림을 꺼내 파견의 폴더에 놓는다. | 물음 하나에 건네는 그림의 위(`MOST`) · 아직 없는 그림을 기다리는 끝(물음 하나에 한 번) · 다시 보는 사이(`WAIT_S` · `EVERY_S`) |
| `agent_lines.py` | 방마다의 줄 — 한 방의 일은 온 차례로 하나씩, 서로 다른 방의 일은 함께 돈다. |  |
| `agent_marks.py` | 방의 글에서 에이전트를 부른 말(느낌표를 빼거나 이름을 한 글자 틀려도 알아듣는다)과 에이전트가 올린 글을 글자만 보고 가른다. | 이보다 짧은 이름은 한 글자만 달라도 다른 말이다(`TYPO_LEAST`) |
| `agent_picture_cache.py` | Teams 앱이 화면에 그리려고 이 PC 에 받아 둔 그림 하나를 그 앱의 화면 캐시에서 꺼낸다. | 원래 크기가 이보다 크면(휴대폰 사진) 줄인 것을 먼저 본다(`MOST_BYTES`) · 머리의 판 번호에서 위 두 바이트(`VERSIONS`) · 색인 칸의 수가 적힌 자리 · 0 이라고 적혔을 때의 수(`TABLE_AT` · `TABLE_USUAL`) · 항목 하나가 차지하는 덩이의 위(`ENTRY_MOST`) · 한 칸의 사슬을 따라가는 끝(`CHAIN_MOST`) |
| `agent_pieces.py` | 에이전트의 글을 방에 올릴 꼴로 — 길면 여러 글로 나누고, 누구의 말인지 앞에 단다. | 글 하나의 끝(`PART_CHARS`) |

### Codex · Copilot 이 이 PC 의 어디에 있고 누구의 계정으로 묻나

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `agent_codex_server.py` | Codex 대화를 요약해 둔다 — 명령줄(``codex exec``)에는 요약하는 명령이 없어, VS Code 확장이 쓰는 공식 길(``codex app-server``, 한 줄에 하나씩인 JSON-RPC)로 잠깐 띄워 시키고 끈다. |  |
| `agent_copilot_server.py` | Copilot CLI 에 고를 수 있는 모델을 묻고, 쉬는 대화를 요약해 둔다 — SDK 가 쓰는 공식 길(``--headless --stdio``, JSON-RPC)로 잠깐 띄워 답을 받고 끈다. | Copilot 의 답 하나를 기다리는 끝(`ANSWER_S`) |
| `agent_codex.py` | 이 PC 의 Codex — 어디 깔렸고, 어느 연결 · 어느 열쇠로 묻나. 명령줄을 짓고 사건을 읽는 것은 ``dispatch_codex`` 다. |  |
| `agent_copilot.py` | 이 PC 의 Copilot CLI — 어디 깔렸고, 어느 계정으로 묻나. 명령줄을 짓고 사건을 읽는 것은 ``dispatch_copilot`` 이다. |  |

### 에이전트의 이름과 아이콘을 회사 Teams 에 등록하고 그 이름으로 올린다

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `agent_enroll.py` | 에이전트의 아이콘을 만들고, 이름과 아이콘을 회사 Teams 에 등록하고 · 맞추고 · 걷는 명령을 받아 다음 걸음을 낸다. | 막 깐 앱의 1:1 채팅이 서기를 기다리는 끝(`CHAT_S`) |
| `agent_face.py` | 에이전트가 제 이름과 아이콘(그림은 ``agent_icon`` 이 뽑는다)을 갖게 회사 Teams 에 그 에이전트를 등록하고 방에 붙이고, 걷는다 — 걸음을 엮고 어디까지 됐나를 ``face.json`` 에 적는다. | 이만큼 지나면 다음 방을 안 뗀다(`REFIT_S`) · 붙이거나 뗀 것이 방의 참여자에 서기까지(`SEEN_TRIES` · `SEEN_S`) |
| `agent_section.py` | Teams 채팅 목록의 「즐겨찾기」 구역(없으면 「내 에이전트」 구역) — 에이전트와 켠 사람의 1:1 방을 거기 넣고 뺀다. |  |
| `agent_face_web.py` | 등록한 에이전트를 웹 Teams 에서 방에 붙이고, 떼고, 깐 앱을 지운다 — 방을 고르는 창의 낱말을 캐시의 방에서 짓고 ``agent_face_web.js`` 를 한 판 돌린다. | 화면이 서기까지 · 방 하나(다시 싣기와 올리기) · Edge 를 닫는 틈(`START_S` · `ROOM_S` · `CLOSE_S`) |
| `agent_face_run.py` | 등록하는 node 한 판을 띄운다 — Microsoft 의 Teams Developer CLI 를 임시 폴더에 받아 ``agent_face.mjs`` 에 물리고, 끝나면 걷는다. | CLI 받기 · 사람의 로그인(`INSTALL_S` · `LOGIN_S`) |
| `agent_icon.py` | 에이전트의 아이콘 — 모델이 그린 SVG 한 장을 Teams 앱이 받는 그림 둘로 뽑아 에이전트의 자료 폴더에 둔다. | Teams 앱 파일이 받는 크기(`COLOR_PX` · `LINE_PX`) |
| `agent_activity.py` | 보낼 글 하나를 봇 서버가 받는 꼴(activity)로 짓는다 — 본문은 사람의 이름으로 보낼 때와 같은 HTML 이고, 답장 상자만 에이전트의 꼴로 붙인다. |  |
| `agent_face.mjs` | 에이전트의 제 이름과 아이콘을 회사 Teams 에 등록하거나 걷는다 — Microsoft 의 Teams Developer CLI 가 든 부품을 걸음마다 부른다. | 윈도의 로그인이 답하기까지(`WINDOWS_MS`) |
| `agent_face_install.mjs` | 켠 사람의 Teams 에 에이전트 앱을 깔고 · 새 판으로 갈고 · 지우고, 깔린 판을 읽는다 — 다 HTTP 다. | 막 깐 앱의 1:1 방이 서기까지(`CHAT_TRIES`) |
| `agent_face_web.js` | 웹 Teams 에서 에이전트 앱을 올려 방에 붙이고, 방에서 떼고, 깐 앱을 지운다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 화면을 안 건드린다. | 단추를 누른 뒤 다음 화면이 서기까지(`STEP_SECONDS`) · 검색말을 넣고 줄이 바뀌기까지(`SEARCH_MS`) |

### 함께 쓰는 바닥

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `agent_beside.py` | 곁에 깔린 스킬의 코드를 싣게 하는 자리 — 이 파일을 실으면 채팅 손(company-teams) · 일일 보고(daily-brief) · 맡기기(agent-envelope) · 회의록(meeting-minutes)의 코드 폴더가 ``sys.path`` 에 선다. |  |
| `agent_run.py` | 에이전트가 바깥 프로그램 하나를 띄워 쓰는 바탕 — 끝까지 기다리거나, 띄워 둔 채 말을 주고받는다. | 쉬는 대화를 요약하는 끝(`SQUEEZE_MOST_S`) · 대화가 커지는 끝(토큰)(`CONTEXT_MOST`) · 끊은 뒤 출력을 거두며 기다리는 끝(`KILLED_S`) |


**다른 스킬에서 빌려 쓰는 것** — 고칠 동작이 여기 있으면 그 스킬의 파일을 고친다. 빌려 쓰는 스킬이 다 함께 바뀐다

| 파일 | 맡은 일 |
|---|---|
| `agent-envelope/launch_options.py` | 대화 하나에 거는 조건(규범 · 스킬 · 읽을 폴더 · 고칠 폴더 · 돌릴 명령 · 도구)을 Claude · Copilot · Codex 명령줄의 제 옵션으로 옮기고, 그 앱이 못 거는 조건을 사람 말로 낸다. |
| `agent-envelope/model_table.py` | 맡기기 모델 표(`models.conf`)를 읽어 이 자리 · 이 도구 · 이 무게에 쓸 모델 하나를 답한다 — 한 줄이라도 꼴이 틀리거나 그 칸이 없으면 아무 모델도 대지 않고 까닭을 말하며, 어느 모델을 쓰나는 여기가 아니라 그 표에서 고친다. |
| `agent-envelope/skill_kinds.py` | 고른 일의 성격(「메일」 · 「코드」 …)에 드는 스킬의 이름을 모은다 — 성격은 스킬마다 제 SKILL.md 머리말에 적어 둔 것이다. |
| `company-mail/quiet_edge.py` | 창 없는 Edge 를 빈 프로필로 잠깐 띄워 탭 하나를 빌려주고 끝나면 지운다 — 메일의 첫 그림과 Teams 봇 아이콘을 뽑을 때 쓰이며, Edge 를 어디서 찾나 · 어떤 꼴로 띄우나 · … |
| `company-teams/company_drive.py` | OneDrive · 팀 사이트 파일 손의 명령 — 내가 열 수 있는 파일을 찾고 받고, 내 OneDrive 에 새 파일이나 다음 판을 올린다. |
| `company-teams/teams_body.py` | 보낼 글 하나를 Teams 가 받는 본문으로 짓는다 — 사람의 글 · 답장 · Teams 에이전트의 답이 다 이 한 자리를 지난다. |
| `company-teams/teams_bot.py` | 등록한 에이전트의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 에이전트가 든 방에 제 이름과 아이콘으로 글이 선다. |
| `company-teams/teams_bot_key.py` | 에이전트의 비밀 키를 이 PC 의 이 윈도 사용자만 풀 수 있게 잠가 둔다 — Teams 자료 폴더의 파일 하나를 만진다. |
| `company-teams/teams_cache.py` | Teams 앱(새 Teams · MSTeams 패키지)이 이 PC 에 받아 둔 채팅의 꼴 — 캐시 파일의 바이트를 메시지 줄과 방으로 푼다. |
| `company-teams/teams_calls.py` | 회의 방의 통화 글을 통화 하나씩으로 묶어 언제 시작하고 끝났나 · 누가 얼마나 있었나 · 전사가 섰나를 낸다. |
| `company-teams/teams_files.py` | 내 OneDrive 에 파일을 올려 그 방 사람에게 열어 주고(누가 열 수 있고 못 여는지의 말 ``opens`` 도 여기서 짓는다), 방에 올라온 파일을 받는다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다. |
| `company-teams/teams_folder.py` | Teams 자료 폴더(``teams_graph.home``)의 JSON 파일을 읽고 갈아 끼운다 — 채팅 손과 Teams 에이전트의 프로그램들이 한 폴더를 함께 쓴다. |
| `company-teams/teams_graph.py` | 공식 API(Microsoft Graph)에 붙어 요청을 내는 줄 하나 — 화면 · 키보드 · 마우스를 안 건드린다. |
| `company-teams/teams_link.py` | 일정에 선 Teams 회의 한 건을 제목 · 시작 · 끝으로 가리켜, 그 회의의 방 열쇠와 참가 링크를 찾는다 — 이 PC 의 캐시에 방 기록이 섰으면 거기서, 아니면 웹 Teams 의 일정 화면에서 읽는다. |
| `company-teams/teams_posts.py` | 방에 선 글 하나를 모델이 읽을 한 줄로 짓는다. |
| `company-teams/teams_record.py` | 회의를 잡는 스킬이 그 자리에서 자동 기록을 켜는 걸음 — 잡기 전에 보일 줄과, 켠 뒤 답의 ``record`` 칸과 그 말이 여기 하나로 선다. |
| `company-teams/teams_rooms.py` | 캐시에서 푼 글을 방과 사람의 말로 가린다 — 채팅 명령(``company_teams``)과 Teams 에이전트가 함께 쓴다. |
| `company-teams/teams_send.py` | Teams 방에 글 하나를 보낸다 — 사람의 글 · 인용 답장 · Teams 에이전트의 답이 다 이 손을 지난다. |
| `company-teams/teams_shared.py` | 방 하나에 공유된 것(채팅에 붙인 파일 · 글에 적힌 문서함 링크와 웹 주소)을 이 PC 가 받아 둔 글에서 뽑아 한 줄씩의 목록으로 낸다. |
| `company-teams/teams_shelf.py` | Teams 캐시에서 푼 것을 이 프로세스의 메모리에 들고 있다가, 다시 읽을 때 새로 선 것만 푼다. |
| `company-teams/teams_transcript.py` | 통화 하나의 전사를 받아 이 PC 의 Teams 자료 폴더에 두고 말 조각으로 낸다 — 못 받았으면 왜 못 받았나와 사람이 할 일을 가른다. |
| `company-teams/teams_web.py` | 웹 Teams 에서 내 글 하나를 지우고, 회의 주소로 연 「새 모임」 창을 보내고, 보낸 회의를 고치거나 취소하고, 끝난 회의의 전사를 받고, 회의의 자동 기록을 켠다 — 화면에서 누르는 것은 ``teams_web.js``(지우기) · … |
| `company-teams/teams_web_page.js` | 두고 쓰는 프로필의 Edge 를 접어 띄워 웹 Teams 한 화면을 열고, 받은 일을 그 화면에 돌린 뒤 Edge 를 닫는다 — 웹 Teams 를 다루는 손 (teams_web.js · teams_web_meeting.js · teams_web_fix.js · … |
| `daily-brief/app_choice.py` | 아침 보고 · 맡긴 일 · 창 머리의 부탁을 Claude 로 할지 Copilot 으로 할지 부를 때마다 정한다 — 사람이 고르신 앱이 먼저고, 안 고르셨으면 회사 PC 에서 로그인까지 마친 Copilot, 그다음이 시각표에 적힌 Copilot 이다. |
| `daily-brief/app_sides.py` | 이 PC 에서 Copilot 과 Claude(회사 PC 면 회사 API) 가운데 되는 쪽을 재어 하나로 정하고, 둘 다 되면 어느 쪽으로 할지 여쭙는 말과 안 되는 까닭 · 누구의 사용량으로 하는지의 말을 짓는다. |
| `daily-brief/asks.py` | 창 머리의 「비서에게 부탁하기」에 치신 말을 쓰시는 앱(VS Code 의 Claude Code · Copilot 앱 · Copilot CLI)에 새 대화나 이어 갈 대화로 열어 입력 칸에 채우고, 어디에 열렸나나 못 연 까닭을 창에 적을 말로 짓는다. |
| `daily-brief/brief_const.py` | 보고 창과 창 곁에서 누름을 거두는 프로그램이 함께 쓰는 값이 여기서 정해진다 — 누름을 기다리다 「못 열었다」 · 「못 맡김」으로 맺는 시한, 로그인을 기다리는 시한, 파일 이름, 부탁을 못 열 때와 보고 시각이 너무 붙을 때의 말, 창 저장소의 열쇠다. |
| `daily-brief/brief_hand.py` | 회사 스킬의 명령을 부르는 머리를 짓고, 부르려는 명령이 연 꼴에 맞고 막은 꼴에 안 맞는지 가른다. |
| `daily-brief/brief_schedule.py` | 보고 시각표 파일을 쓰고 읽는다 — 보고 시각 · 띄울 앱 · 이메일 보고와 문서함 읽기의 켜짐이 여기 적히고, 시각을 바꾸면 걸린 시계도 그 시각에 맞추며, 보고를 내리면 두 스위치도 함께 사라진다. |
| `daily-brief/cli.py` | 명령들이 말하고 멈추는 법을 정한다 — 같은 인자를 두 번 주면 멈추고, 멈춘 까닭을 한 줄로 내고, 곁의 명령이 낸 말에서는 사람에게 보일 앞부분만 떼어 낸다. |
| `daily-brief/clock.py` | 지금 때를 서울 시각 · 이 PC 의 시각 · UTC 로 내고, 기록에 남기는 꼴과 사람이 읽는 꼴(「M/D HH:MM」)로 적거나 다시 읽는다 — 정한 시각에 보고를 띄우는 시계는 `unattended/clock.py` 다. |
| `daily-brief/clock_task.py` | 윈도 작업 스케줄러가 언제 시계를 깨우나를 정한다 — 보고 시각마다 하루 한 번 · 로그온한 뒤 한 번 · 로그인을 돌려줄 때 한 번이고, 보고 시각이 바뀌면 걸린 작업도 고치되 손으로 고친 작업은 안 건드린다. |
| `daily-brief/company.py` | 보고가 회사의 메일 · 문서함 · 감긴 문서 · 결재의 휴가 · 내 일정 · 주소록 · 사규 · 다른 분의 일정을 읽을 때 부르는 길 — 저마다 몇 초까지 기다리나, 문서를 못 열었을 때 어떤 까닭(로그인 · 여는 앱이 없음 · 시한)으로 말하나가 여기서 정해진다. |
| `daily-brief/detach.py` | 창 곁의 손이나 대화 앱처럼 부른 프로그램이 끝나도 살아 있어야 하는 것을 떼어 띄우는 인자를 내고, 작업 묶음 밖으로 못 띄우면 묶음 안에서라도 다시 해 본다. |
| `daily-brief/gateway_ask.py` | 회사 API 가 지금 정말 답하나를 짧은 물음 하나로 시켜 보고, 안 되면 이번 달 예산이 찼다 · 키를 안 받는다 · 답이 없다 가운데 어느 것인지 사람에게 할 말로 낸다. |
| `daily-brief/launch_base.py` | 보고와 맡긴 일을 어느 앱(Claude · Copilot)의 어느 모델로 띄우나를 정한다 — 고르신 앱이 없으면 다른 앱으로 안 넘기고 못 띄운다고 하며, Copilot 이 그 모델을 안 열면 한 단계씩 내려간다. |
| `daily-brief/menu_switches.py` | 보고 창 메뉴의 스위치 셋 「이메일 보고」 · 「문서함 읽기」 · 「Copilot 으로 하기」를 켜고 끄고(꺼 두면 다음 보고부터 안 한다) 그 답의 말을 짓는다 — 이메일 보고는 주소록에서 본인 주소를 못 받으면, 앱은 이 PC 에서 안 돌면 안 바꾸고 까닭을 댄다. |
| `daily-brief/talk_line.py` | 맡긴 일과 Teams 에이전트의 파견을 사람이 여는 대화와 같은 허락으로 창 없이 띄우고 이어 가게 한다 — 한 판을 얼마나 돌면 끊나, 끊을 때 딸린 프로그램까지 함께 끝내나, VS Code 의 세션 목록에 서게 하나가 여기서 정해진다. |
| `daily-brief/task_base.py` | 윈도 작업 스케줄러에 작업을 걸고 · 묻고 · 지우는 바탕 — 배터리로 돌 때도 도나, PC 를 깨우나, 놓친 때를 켤 때 도나, 로그온한 뒤 몇 분에 도나, 사람이 꺼 둔 작업을 알아보나가 여기서 정해지고, 보고 시각에 깨우는 것은 `clock_task` 가 정한다. |
| `daily-brief/unattended_const.py` | 사람 없는 보고와 맡긴 일이 쓰는 값을 모아 둔다 — 기본 보고 시각, 사내 세션을 몇 분까지 기다리나, 보고 시각끼리 띄울 틈, 멈춘 보고로 보는 시간, 메일 · 스캔 · 로그인의 시한, 보고에서 막는 명령, Copilot 모델의 단계와 파일 이름이 여기 있다. |
| `meeting-minutes/minutes.py` | 회의록을 짓는 명령 — 회의 방 하나에서 전사와 채팅과 자료를 모아 짓는 모델이 읽을 판으로 만들고, 지은 회의록의 줄마다 가리킨 말의 때와 사람을 붙여 메일 본문을 낸다. |
| `meeting-minutes/minutes_board.py` | 회의 하나의 말을 번호가 선 줄로 남기고 되읽는다 — 회의(일정에서) 아래에 말의 줄(전사와 채팅에서)이 때 차례로 서고, 회의록은 줄의 번호로 이것을 가리킨다. |

<!-- /drawn:file-map -->
