# 세션 손

**회사 PC 의 스크립트 · 스킬이 사내 앱(메일 · 일정 · 다른 Domino 앱 · ECM)을 부를 때 쓸 세션 쿠키를, 쓰는 사람의 Edge 에서 받아
파일로 남기는 손이다.**

- **받는 손** `edge_session.js` — 사람의 평소 Edge 가 디스크에 남긴 쿠키로 먼저 서 보고, 안 서면 디버깅 포트로 떠 있는 Edge 의 브라우저
  자리에만 붙어 사내 세션 쿠키를 세션 파일로 남긴다. 창 · 탭을 안 열고 로그인하지 않는다 — 사람의 세션도 화면도 안 건드린다. 사내 앱을 다루는 손은 세션 파일이 있으면 그것으로 먼저 돌고, 서버가
  거절할 때만 이 손을 세션 파일 인자 없이 부르고(꼭 서야 할 앱만 `ecm` 처럼 붙인다) 종료 0 의 끝 줄에서 세션 파일의 경로를
  읽는다(까닭과 바퀴는 `ep_session.session_first`)
- **입구** `ep_login.js` — 대화에서 부르는 하나뿐인 명령. 먼저 사용자의 평소 Edge 에 EP 포털 탭이 있나를 보고, 없으면 그 Edge 에
  EP 포털을 열어 로그인을 먼저 세우고(못 읽으면 사용자에게 묻게 한다), 받는 손을 돌려 보고, 안 서면 포트가 열린 Edge 에 로그인 탭을 열거나, 붙을 Edge 가 없으면 ep-login 프로필의 Edge 창 하나를
  디버깅 포트(127.0.0.1 에만)와 로그인 탭으로 띄워 지켜본 뒤 다시 받는다. 사람의 평소 Edge 는 떠 있어도 안 끝낸다
- **평소 Edge 의 쿠키 통** `ordinary_jar.js` · `ordinary_jar.ps1` — 평소 Edge 프로필의 쿠키 저장소를 떠내고(잠겼으면 볼륨 스냅샷 하나를 잠깐)
  DPAPI 로 키를 풀어, 회사 도메인 · 로그인 화면 호스트의 쿠키만 메모리에서 푼다. 떠낸 사본은 판 안에서 지운다. 받는 손이 싣는다(빌려 주는 손은 받는 손의 자를 거쳐 쓴다)
- **평소 Edge 를 보는 눈** `ordinary_edge.ps1` — 포트 없는 평소 Edge 의 물음 창을 윈도 UI 자동화로 알리고 입구가 시킨
  단추 하나를 누른다. 탭 줄 · 주소창을 읽어 EP 포털 · 로그인 화면에 맞는 탭의 수만 낸다(사람의 다른 탭은 안 낸다). 입구만 부른다 — 무엇을 누를지는 입구가 회사 자리 값의 자(`epConfirm`)로 가린다
- **두 손의 바탕** — 입구와 받는 손이 함께 쓰는 것. 한 손이 다른 손의 파일을 싣지 않고 둘 다 여기서 받는다
  - `ep_places.js` — 회사 주소 · 로그인 화면 호스트 · 시한을 환경값과 `places.json` 에서 한 사전으로 내고(`settings`), 그 값으로 로그인 화면과 받을 확인 창을 가린다(`onLoginScreen` · `epConfirm`). Edge 줄도 포트를 여기서 읽는다
  - `edge_process.js` — 깔린 Edge 를 찾고(`findEdge`), 디버깅 포트를 연 Edge 를 같은 차례로 찾고(`debugPorts` · `portsToSee` · `openPort`),
    포트 창을 띄운다(`startEdge` · `waitPort` — 입구와 빌려 주는 손이 함께 쓴다).
    사내 세션이 사는 Edge 의 포트를 가리는 한 손가락(`sessionPort`)도 여기 산다 — Edge 줄이 받는다
  - `session_file.js` — 세션 파일의 자리(`sessionPath`)와 꼴(`sessionState` — 쿠키에 받은 Edge 의 포트 `edgePort` 와 그 사람의 메일 파일
    서버 `mailHome` 두 칸을 더한다) · 그 파일이 적어 둔 칸 읽기(`recordedPort` · `recordedHome`). 받는 손이 쓰고 Edge 줄(포트) · 입구(메일 파일 서버)가 읽는다
  - `ep_exit.js` — 받는 손의 닫힌 종료 값 다섯(`EXIT`)과 멈춤 꼴(`Exit`)
  - `ordinary_logon.js` — 평소 Edge 의 로그인을 읽는 바탕: 이 윈도 로그온의 열쇠와 기록들,
    평소 Edge 를 보는 눈과 그 가름, 그것들로 「이 로그온에 평소 EP 로그인이 섰나」를 아무것도 안 열고 가리는 답(`ordinaryLogin`), 평소 Edge 에 주소 하나를 여는 손(`openOrdinary` — 입구가 EP 포털을 여는 그 손)
- **포트 창에 로그인을 빌려 주는 손** `port_window.js` — 포트 창의 세션이 살아 있으면 그대로 두고, 아니면 평소 Edge 의 쿠키가 메일에
  서는지 받는 손과 같은 자로 보고 서면 그 쿠키를 포트 창(없으면 ep-login 프로필로 띄운다)에 넣는다. 포트 창은 로그인하지 않는다. Edge 줄에
  `lend` 를 준 손(메일 보내기 · 게시판 글쓰기)과 일일 보고의 창을 여는 손이 부른다(까닭은 `../references/DESIGN.md` 「연 창에 붙어 일하는 손의 포트 창」)
- **사람에게 주소를 띄우는 문** `person_open.js` — 사내 세션이 사는 포트 Edge 가 떠 있으면 그 Edge 의 새 창에, 없으면 바탕의 `openOrdinary` 로
  평소 Edge 에 연다. 포트 Edge 가 떠 있나는 Edge 줄(`edge_cdp.js` 의 `devtools`)에 묻는다. 다른 스킬의 손(결재 문서 창)이
  `ep_session.open_for_person` 을 거쳐 부른다 — 아무것도 안 누른다
- **빌려 주는 답** `ordinary_status.js` — 그 답을 한 낱말(`stood` · `tried` · `missing` · `unsure`)로 내는 문. 문서함 손이 PC 의 문서함 에이전트를 부르기 전에
  `ep_session.ordinary_login` 을 거쳐 묻는다 — 입구를 대신 부르지 않는다. 끊긴 세션의 멈춘 말은 `--record` 로 기록만 묻는다(눈을 안 띄운다)
- **평소 Edge 의 앞 탭 주소를 세는 문** `ordinary_front.js` — 평소 Edge 창의 앞 탭 주소에 글자 하나가 든 창이 몇인가를 수로만 낸다(사람의
  탭 주소 · 제목은 눈 밖으로 안 나온다). 메일 손이 있는 임시메일의 편집 화면을 포트 창에서 다루기 전에 `ep_session.ordinary_fronts` 를 거쳐
  묻는다 — 아무것도 안 열고 안 누른다
- **파이썬에서 부르는 자리** `ep_session.py` · **얇은 명령의 뼈대** `ep_command.py` — 사내 앱 스킬의 앱 손과 얇은 명령이 이 폴더를
  `sys.path` 에 넣고 싣는 두 바탕. 무엇을 드나는 두 파일의 머리말이, 다른 스킬이 싣는 이름은 `handout.py` 가 든다
- **이 PC 에 남기는 것의 자리** `data_root.py` — 설치기가 심는 데이터 뿌리가 있으면 그 아래 스킬마다의 폴더(`data_home`). 사내 앱 스킬의
  파이썬 손이 싣고, 남의 코드를 싣지 않는 메일 비서 넷은 바이트째 베껴 든다. 이 스킬의 node 쪽(`ordinary_logon.js`)은 같은 규칙의 거울이다
- **Edge 에 붙는 줄** `edge_cdp.js` — 쓰는 사람의 Edge 에서 화면을 다루는 node 손(`run_hand` 가 돌리는 손)이 함께 싣는 자리. 디버깅
  포트에 묻기 · CDP 한 줄(Edge 의 답 하나에 두는 시한 · 사건 받기) · 기다리기 · 프레임 펴기. 종료 값은 싣는 손이 준다 — 손마다 표가
  다르다. 어느 탭 · 어느 프레임에서 무엇을 누르나는 손이 든다. 묻는 포트는 사내 세션이 사는 Edge 의 것이다 — 세션 파일이 적어 둔 포트를 `edge_process.js` 의
  `sessionPort` 가 가리고, 적힌 것이 없거나 그 Edge 가 닫혔으면 `ep_places.js` 의 포트다. 사람에게 사내 창을 띄우는 자리(결재 · 메일 ·
  게시판)가 그 Edge 를 받는 한 자리가 여기 `devtools` 다 — 그 Edge 가 없을 때 주소 하나만 띄우는 문은 평소 Edge 로 물러나고 연 창에 붙어
  일하는 손은 「Edge 없음」으로 멈춘다(까닭은 그 함수의 머리말 · `../references/DESIGN.md` 「사람에게 창을 띄우는 자리」)
- `login.sh` — 대화에서 입구를 부르는 껍데기
- **내주는 이름의 한 자리** `handout.py` — 다른 스킬이 이 폴더의 파일에서 싣거나 읽는 이름의 표. 거기 없는 이름은 싣지 않는다

부르는 꼴 · 종료 값과 종료 값마다의 「다음」 · 세션 파일의 자리와 꼴 · 환경변수는 세 파일의 머리말이 든다 — 여기 옮겨 적지 않는다.
대화에서 쓰는 절차는 스킬 `ep-login` 이 든다. 형제 스킬(어느 스킬이 무엇을 싣나는 `handout.py` 의 이름으로 찾는다)과 깔린 자리에서 부르는
앱도 이 손을 쓴다 — 복사해 쓰는 밑판이 아니라 불러 쓰는 손이라, 공개 이름과 꼴(부르는 꼴 · 종료 값 · 세션 파일의 꼴)을 바꾸면
부르는 쪽이 다 깨진다. 바꿀 때는 아래를 돌고 부르는 쪽을 같은 판에 고친다.

## 돌려 보기

```bash
python -X utf8 -I _check/skills/ep-login/check_ep_session.py        # 푸시 문의 판 — ep_session.py 의 바퀴 · 고르는 일(닫을 탭 · 로그인 차례 · 누를 창 · 탭 이름 · 종료 값)을 대역으로 · 창 없는 Edge 하나에 붙기 한 판
python -X utf8 -I _check/skills/ep-login/check_ep_session.py --teeth   # 밤 판 — 위에 흐름 전체(평소 Edge 대역 · UI 자동화 · 입구가 띄우는 창)와 물림을 더한다
node _check/skills/ep-login/check_fast.js [<폴더>] [--only <글>]   # 고르는 일만 — 몇 초, Edge 를 안 띄운다
node _check/skills/ep-login/check_session.js [<폴더>]   # 흐름 전체만 — 검사가 띄운 Edge(임시 프로필 · 평소 Edge 의 대역은 화면 밖에 창으로 내내 뜨고, 입구 판정 둘이 창을 잠깐 띄운다)
```

검사는 설정 저장소에 있다 — 깔린 스킬 폴더에는 없다. 설정 저장소 루트에서 돌린다. 끝 줄이 「통과 N/N」이면 선 것이다. 쓰는 사람의 Edge 에는 붙지 않고 127.0.0.1 · localhost 밖으로 안 나간다. Node 22 이상 · Edge 가
든다. `ep_session.py` 는 `check_mail.py`(설정 저장소 `_check/skills/company-mail/`)가 대역 손으로 잰다.

왜 이 길인가와 잰 것 · 빌린 것 · 가짜로 못 재어 회사에서 잴 것은 `../references/SOURCES.md` 가 든다.
