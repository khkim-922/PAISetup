# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가 사규 앱인가를 가른다.** 언제 부르나 · 어디까지 읽고 어떻게 대나는 `SKILL.md` 가, 며칠마다 목록을 새로 받나 · 몇 줄 몇 글자를 보이나 · 대목의 둘레 · 0 건일 때의 말은 코드가 정한다. 문서의 내용 · 누가 어느 등급을 여나 · 범주의 이름 · 통합 검색이 무엇을 찾나는 사규관리 앱이 정해 여기서 못 바꾼다.

이 스킬이 아닌 것 — 본문의 표 · 그림 자리 · 감춘 글을 푸는 것은 `company-mail/visible.py`, 그림을 받아 줄이는 것은 `company-mail/body_images.py`, 사람의 전화 · 메일 주소 찾기는 `company-directory/directory.py`, 로그인은 스킬 ep-login 이 정한다.

| 글 | 여기서 정하는 것 |
|---|---|
| `SKILL.md` | 어떤 말에 이 스킬을 부르나 · 목록부터 찾고 앱은 그다음에 묻는 차례 · 문서를 얼마나 읽고 답하나(낱말 대목만인가 끝까지인가 · 별표 · 예외 · 부칙까지 보기) · 답에 원문 · 판 · 시행일 · 보안등급을 대기 · 언제 하위 에이전트에 맡기고 무엇을 돌려받나 · 명령에 주는 시한(3 분) · 그림이나 감춘 글이 있을 때 할 말 |
| `references/DESIGN.md` | (화면의 단추 하나가 명령의 어느 칸인가, 보기 칸의 짝을 더하고 걷는 법. `read` 의 칸을 더할 때 먼저 읽는다) |
| `references/SOURCES.md` | (회사 앱에서 잰 주소 · 답의 꼴 · 걸린 시간과, 일부러 안 지은 기능(첨부 받기 · 본문 PDF · 부서별 통계 · 윤독)의 까닭. 「이게 되나」는 여기서 먼저 본다) |

## 파일마다 맡은 일

수와 한도 · 막기와 경고 · 화면이나 답에 서는 칸과 차례 · 프로그램이 찍는 말은 코드가 정한다 — 글은 AI 가 언제 무엇을 부르고 무엇을 고르고 사람에게 어떻게 말하나를 정한다.

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `regulation.py` | 사규 명령(find · tree · recent · search · read · refresh)의 답을 짓는다 — 받아 둔 목록을 며칠마다 새로 받나, 한 답에 몇 줄 · 몇 글자를 싣나, 말 · 범주 · 기간으로 거르는 법과 줄의 차례, 낱말이 든 대목의 둘레를 얼마나 보이나, 막힌 문서 · 0 건일 때의 말이 여기서 정해지고, 앱에 묻는 것은 `cbsop` 이 한다. | 받아 둔 목록을 다시 안 받고 쓰는 기간(일)(`INDEX_DAYS`) · 받아 둔 파일의 꼴 번호(`INDEX_FORMAT`) · find · tree 답에 싣는 줄 수(`MOST_FIND`) · search 답에 싣는 줄 수(`MOST_SEARCH`) · recent 답에 싣는 줄 수(`MOST_RECENT`) · 낱말도 --max 도 없는 read 가 싣는 본문 글자 수(`READ_FIRST`) · read 가 한 번에 내는 본문 글자 수의 위(`READ_MAX`) · --grep 이 걸린 줄의 앞뒤로 함께 내는 줄 수(`GREP_AROUND`) · 앞 · 뒤로 함께 내는 줄의 글자 수 합(`GREP_AROUND_CHARS`) · 짧은 문서의 답에 바뀐 자리(changes)를 함께 실을 때 내주는 몫(`CHANGES_BYTES`) · --changes 답에서 바뀐 자리 몫을 셀 때 머리 밖에 남겨 두는 바이트(`CHANGES_SLACK`) · 바뀐 자리 한쪽(전 · 후)의 글자 수(`CHANGE_SIDE`) · recent 에 날을 안 주면 보는 기간(일)(`RECENT_DAYS`) · recent 와 --days 를 준 find 가 이보다(일) 오래된 목록이면 먼저 새로 받는다(`RECENT_FRESH_DAYS`) · search --used 에 날을 안 주면 보는 기간(일)(`USED_DAYS`) |
| `cbsop.py` | 사규관리 앱에 사내 세션으로 들어가 묻는다 — 한 번 묻고 기다리는 시간, 화면에 먼저 묻지 않고 여는 보안등급, 본문 그림으로 받는 주소의 꼴, 세션이 끊겼거나 앱이 거절했을 때의 말이 여기 있고, 사람에게 보일 답은 `regulation` 이 짓는다. | 앱에 한 번 묻고 기다리는 시한(초)(`TIMEOUT`) · 본문까지 찾는 검색의 시한(초)(`SEARCH_TIMEOUT`) |
| `handout.py` | 사규 앱에 묻는 코드에서 다른 스킬(주소록의 전화 찾기)이 실어 쓰는 이름을 적어 둔 표로, 여기 적힌 이름이나 그 답의 칸을 바꾸면 그 스킬도 같은 판에 고쳐야 한다. |  |

**다른 스킬에서 빌려 쓰는 것** — 고칠 동작이 여기 있으면 그 스킬의 파일을 고친다. 빌려 쓰는 스킬이 다 함께 바뀐다

| 파일 | 맡은 일 |
|---|---|
| `company-mail/body_images.py` | 메일 · 게시글 · 사규 본문의 그림을 받아 파일로 남긴다 — 한 본문에서 몇 장까지 · … |
| `company-mail/visible.py` | 메일 · 게시글 · 사규 · 결재 본문의 HTML 을 AI 가 읽을 글자로 푼다 — 사람 눈에 안 보이는 글(숨긴 요소 · 아주 작은 글자 · 바탕과 같은 색)을 무엇으로 알아보고 걷나, 표의 행과 합친 칸 · 그림 자리 · 줄바꿈을 어떤 글자로 적나가 여기서 정해진다. |
| `ep-login/ep_command.py` | 회사 스킬의 명령이 똑같이 쓰는 답과 멈춤의 꼴을 정한다 — 종료 값의 뜻과 「세션이 끊겼다 · 서버가 느리다」 뒤의 다음 걸음, 긴 답을 어디서 자르나, 받는 날 말(오늘 · 내일 · … |
| `ep-login/ep_session.py` | 회사 스킬이 사내 서버에 묻는 길을 댄다 — 있는 세션 파일로 먼저 묻고 거절되면 새로 받아 한 번 더 하기, 세션을 받는 시한, 한 서버에 한꺼번에 보내는 수와 쉬는 사이를 지키기(값은 `server_pace.toml`), 서버가 거절 · 끊김 · … |

<!-- /drawn:file-map -->

## 돌려 보기

```bash
python -X utf8 -I regulation.py find 출장      # 회사 PC — 받아 둔 목록이 없으면 먼저 받는다
python -X utf8 -I regulation.py find 출장 --in 전사공통 --days 90   # 말 × 범주 × 기간 한 부름
python -X utf8 -I regulation.py read <processIdx> --max 2000
python -X utf8 -I regulation.py read <processIdx> --history        # 개정이력 — 지난 판은 --rev <판>
python -X utf8 -I regulation.py search --used                     # 내가 사규 화면에서 최근 연 문서
python -X utf8 -I _check/skills/company-regulation/check_regulation.py           # 어느 PC 에서나 — 앱 없이 본문 풀기 · 답의 크기 · recent 의 목록 나이를 잰다
```

검사는 설정 저장소에 있다 — 깔린 스킬 폴더에는 없다. 설정 저장소 루트에서 돌린다. 검사(`check_regulation.py`)의 끝 줄이 「통과 N/N」이면 선 것이다. 앱에 들어가는 길 · 앱의 답 꼴은 검사가 못 잰다 — 회사 PC 의 실물로
확인했다(`references/SOURCES.md`).
