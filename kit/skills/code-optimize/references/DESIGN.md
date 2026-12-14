# 스킬 code-optimize 의 손 — 설계

다듬기의 기계 훑기 걸음이 쓰는 손이다. 코드 묶음 하나(스킬 묶음 · 저장소 스크립트 · 설치기 · 앱)를 뿌리로 받아, 점검 자 가운데 기계가
믿을 만하게 재는 축마다 언어마다 누가 재나(문 · 표준 도구 · 우리 더하기 · 못 잼)를 대고 그 셈을 낸다. 축마다 심어 둔 대조가 그 셈이
제가 말하는 것을 볼 수 있음을 같은 판에서 증명한다. 셈은 판정이 아니다 — 줄마다 결함인가는 읽는 레인과 부모가 가른다.

## 단위 가르기

받은 뿌리에서 단위를 가른다. 뿌리 바로 아래 폴더 하나가 단위 하나이고, 뿌리에 바로 놓인 파일은 단위 `.` 이다. 뿌리 아래 폴더에
`SKILL.md` 가 하나라도 서면 스킬 묶음으로 읽어, 이력 축이 단위의 글로 `SKILL.md` 와 `references/*.md` 를 읽는다 — 아니면 단위 안의
`*.md` 를 읽는다. 단위를 넘는 싣기 · 가져간 이름 · 같은 몸의 「단위 사이」 는 이 가르기에 선다.

대상은 뿌리 아래의 코드 파일(`.py` `.js` `.mjs` `.sh` `.ps1`)이다. 닿음을 찾는 참조 나무는 뿌리를 품은 저장소(`.git` 이 선 가장 가까운
윗 폴더) 전체다 — 대상 밖에서 부르는 검사 · 훅 · 스크립트도 닿음이다. 저장소 밖이면 뿌리 하나가 참조 나무다. 두 나무 모두 남의 도구 ·
생성물 · 문서 폴더 · 날짜 이름의 기록 폴더(`YYYY-MM-DD`) · 심은 표본(`fixtures` · `*_fixtures`)을 뺀다 — 문서가 이름을 대는 것은 코드가 닿는 것이 아니다. 도구가 제 표본을 읽는 날은 `--specimens` 로 표본 폴더만 켠다.

표준 도구는 저장소에서 돌지 않는다. 마당이 고른 파일만 임시 자리에 옮긴 사본(대상 사본 · 참조 나무의 파이썬 사본)에서 저장소 설정
없이 돌고, 찾은 자리를 원래 파일로 되돌려 적는다 — 빼는 법이 축마다 같고, 저장소에는 아무것도 안 쓴다. 문이 이미 막는 규칙은
참조 나무 뿌리의 문 선언(`.githooks/gates.conf`)과 그 도구의 설정 파일에서 읽어 그 칸을 「문」으로 두고 안 센다.

## 조각의 나무

부르는 방향은 위에서 아래 하나다 — 입구가 축의 손과 대조의 손을 부르고, 축의 손이 문 읽기 · 표준 도구 부름 · 더하기 손가락을 엮고,
그 아래는 바탕 조각뿐이다. 같은 층의 조각끼리는 부르지 않는다 — 표준 도구 부름은 더하기 손가락보다 한 층 아래라, 같은 몸 손가락이
jscpd 가 낸 구간을 받으러 내려가 부르는 것은 아래로 부르는 것이다. 바탕도 그 안에서 아래로만 싣는다 — `sweep_base` 가 맨 아래이고
(아무것도 안 싣는다), `source_text` · `control` 도 아무것도 안 싣고, `rules` · `tool_base` · `import_graph` 는 `sweep_base` · `source_text` 가운데서만 싣는다.

- **`fixtures/<축>/`** — 축마다 도구 규칙 · 문 읽기 · 손가락이 말마다 걸려야 할 표본과 우리 가름의 음성 표본 — 각각 작은 코드 뿌리 하나다
- **`tree.py` · 따로 선 입구** — 코드 그래프에서 단위 폴더 하나의 손 · 손가락 뼈대를 그린다. 바깥: `<뿌리>/graphify-out/graph.json`(낡았나는
  code-impact 의 판정이 git 에 묻는다)

나눈 까닭 — 단위 가르기 · 파일 고르기 · 글 읽기 · 싣기 그래프 · 도구 부르기 · 대조의 꼴은 여러 축이 함께 쓰는 일이라 바탕에 한 벌만 둔다.
같은 일을 축마다 베끼면 한 축을 고칠 때 다른 축이 조용히 낡는다. 싣기 그래프와 도구 하나의 실행은 한 판에 한 번이고 그 판의 축이 함께
쓴다 — ruff 는 세 축의 규칙을 한 번에 돌린다.

## 대조 — 셈을 믿어도 되나

도구 규칙 · 문 읽기 · 손가락마다, 그것이 읽는다고 말하는 말마다 아는 자리를 찾나(양성)를 심었다. 깨끗한 자리를 깨끗하다고 하나(음성)는
우리 코드가 가르는 자리에만 심는다 — 문이 든 규칙을 다시 안 세나, 같은 몸 손가락이 jscpd 의 구간 · 다른 이름을 거르나, 참조 나무의
부름이 vulture 에 닿나 따위. 도구 규칙이 깨끗한 코드를 안 거는지는 그 도구가 제 시험으로 든다. 기대값은 그 자리가 왜 걸려야 하나 · 왜 안 걸려야 하나에서 선다(대조의 이름 칸) — 돌려서 나온 값이 기대값이 되지 않는다.
여느 판도 고른 축의 대조를 함께 돌려 CONTROL 줄을 낸다. `FAIL` 이 하나라도 서면 그 판의 그 축 셈은 믿지 않는다 — 볼 수 있다고 말하는
것을 그 판에서 못 봤다는 뜻이다. 도구나 손가락이 넘어진 판의 대조는 다 `FAIL` 이고, 대조가 기대는 도구가 이 PC 에 없을 때만 `못잼` 이다. `--self-check` 는 대조만 돌린다. 표본은
저장소의 특정 파일에 묶이지 않아 어느 저장소에서든 같은 답을 낸다.

표본 가운데 저장소 자신의 문에 걸릴 꼴(안 쓴 import · 경고 수준의 셸 결함 · 표본 저장소의 Biome 설정)은 꼬리 `.plant` 를 달아 두고, 대조를
돌릴 임시 사본에서 꼬리를 뗀다 — 표본이 저장소의 커밋 · 푸시 문을 막지 않는다.

## 뼈대 그리기의 계약

`tree.py` 는 graphify 코드 그래프 하나를 읽는다 — 자리는 `<뿌리>/graphify-out/graph.json` 이고, 그래프를 짓고 채우는 일과 그래프가 지금
나무보다 낡았나의 판정은 그래프를 쓰는 스킬(code-impact)의 손이 든다. 그 손의 코드에서는 code-impact 가 내준 이름(`scripts/handout.py` 의
`HANDED_OUT` — 자리 꼴을 읽는 `line_no` · 맨 위 노드를 가리는 `top_kind` · 부름 관계 `CALL_RELATIONS` · 채운 간선의 표 `CONFIDENCE` · 낡음 한 줄
`stale_line` · 다시 짓는 명령 `UPDATE`)만 싣는다. 간선의 `confidence` 가 그 표면 소스의 구문 나무로 채운 간선으로 읽는다. 그래프 곁의 다른
파일은 낡음 판정이 읽는 것 말고는 안 읽는다.

## 조각의 지도

아래는 코드에서 뽑은 지도다 — 표의 문장은 그 모듈 머리말의 첫 문장이라, 문장을 고치려면 머리말을 고치고 다시 짓는다.

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `sweep.py` · 입구 | 훑기 한 판 — 뿌리를 받아 고른 축마다 언어별로 누가 재나를 대고 그 셈의 줄을 내고, 그 축에 심은 대조를 돌려 CONTROL 줄을 낸다. | `axis_run` · `controls_run` · `entries` · `handout_names` · `history` · `loads` · `mirrors` · `rules` · `same_bodies` · `start_guards` · `sweep_base` · `top_flow` | — |
| `tree.py` · 입구 | 코드 그래프에서 단위 폴더 하나의 손 · 손가락 뼈대를 그린다 — 읽기만 한다. | `source_text` · `sweep_base` | code-impact 의 `graph_age` · `graph_shape` |
| `controls_run.py` | 축 하나에 심은 대조를 그 표본의 임시 사본에 돌린 ``CONTROL`` 줄 — 판정은 ``ok`` · ``FAIL`` · ``못잼``. | `axis_run` · `control` · `gates` · `sweep_base` | — |
| `axis_run.py` | 축 하나를 마당에 돌린 줄 — 언어마다 누가 재나(``CELL``)를 가르고, 표준 도구가 찾은 것과 우리 더하기 손가락의 줄을 낸다. | `gates` · `rules` · `sweep_base` · `tool_base` · `tool_biome` · `tool_jscpd` · `tool_pssa` · `tool_ruff` · `tool_shellcheck` · `tool_vulture` | — |
| `same_bodies.py` | 단위를 건너 같은 이름으로 선 같은 몸을 센다 — 복사 탐지기(jscpd)의 문턱 아래 짧은 몸이 몫이다. | `control` · `source_text` · `sweep_base` · `tool_jscpd` | — |
| `entries.py` | 입구마다 ``--help`` · 모르는 플래그 · 인자 오류의 출력 약속 · 플래그 자리를 소스로 가린다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `gates.py` | 저장소의 문(커밋 · 푸시 게이트)이 이미 막는 표준 규칙 — 문의 선언과 그 도구의 설정에서 읽는다. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `handout_names.py` | 단위를 넘어 가져간 이름과 가리킨 글을 임자 단위의 내준 표(``HANDED_OUT`` · ``GUIDES``)에 댄다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `loads.py` | sh · PowerShell 의 점 소싱 · 띄우기 고리, 손이 같은 단위의 손을 싣는 자리, 단위를 넘는 싣기를 센다 — 모듈 고리의 표준 도구가 못 읽는 자리다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `mirrors.py` | 주석이 스스로 사본이라 부르는 자리를 그 주석이 대는 짝과 맞대어 지금 같은지 가린다 — 주석이 색인이다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `start_guards.py` | 제 시작을 안 지키는 파이썬 입구(표준 출력 인코딩 · ``python -I`` 의 곁 모듈 싣기)를 센다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `tool_biome.py` | biome 한 판 — 표가 biome 에 맡긴 규칙만 켠 설정으로 대상 JS 에 한 번 돌린 찾은 것. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `tool_jscpd.py` | jscpd 한 판 — 대상 파일의 같은 몸(복사 구간)을 표가 맡긴 형식마다 찾은 것. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `tool_pssa.py` | PSScriptAnalyzer 한 판 — 표가 PowerShell 공식 분석기에 맡긴 규칙만 골라 대상 PowerShell 에 돌린 찾은 것. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `tool_ruff.py` | ruff 한 판 — 표가 ruff 에 맡긴 규칙을 다 골라 대상 파이썬에 한 번 돌린 찾은 것. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `tool_shellcheck.py` | shellcheck 한 판 — 표가 shellcheck 에 맡긴 규칙만 골라 대상 셸 스크립트에 돌린 찾은 것. | `control` · `rules` · `sweep_base` · `tool_base` | — |
| `tool_vulture.py` | vulture 한 판 — 참조 나무의 파이썬 전부를 함께 읽혀 대상 파일의 안 쓴 정의를 찾은 것. | `control` · `sweep_base` · `tool_base` | — |
| `top_flow.py` | 함수 밖 맨 위 문장의 코드 줄(맨 위 흐름)을 파일마다 센다 — 이름이 없어 코드 그래프가 줄로 못 잡는 자리다. | `control` · `source_text` · `sweep_base` · `tool_base` | — |
| `history.py` | 주석과 단위 글에 선 이력 줄(날짜 · 이슈 번호 · 결정 번호 · 커밋 해시 · 「옛」 꼴)을 센다. | `control` · `source_text` · `sweep_base` | — |
| `import_graph.py` | 마당의 코드 파일에서 싣기 그래프(누가 무엇을 싣고 어떤 이름을 가져가나)를 소스로 읽는다. | `source_text` · `sweep_base` | — |
| `rules.py` | 축마다 누가 재나의 표 — 축 · 언어마다 그 칸을 재는 표준 도구와 규칙, 다른 축이 드는 칸, 읽는 표준 도구가 없는 칸. | `sweep_base` | — |
| `tool_base.py` | 표준 도구를 부르는 바탕 — 찾은 것 한 줄의 꼴, 도구가 없다는 표시, 도구 띄우기, 훑을 파일만 옮겨 둔 임시 마당. | `sweep_base` | — |
| `control.py` | 심은 대조 하나의 꼴과 그 판정 — 손가락 · 도구를 부르는 조각이 ``CONTROLS`` 로 내고 입구가 표본 뿌리에 돌려 잰다. | — | — |
| `source_text.py` | 코드 글을 언어마다 낱말 줄기 · 주석 줄 · 입구 여부로 읽는다. | — | — |
| `sweep_base.py` | 훑는 마당 — 뿌리에서 단위를 가르고, 대상 코드 파일과 참조 나무를 고르고, 파일마다 임자 단위와 자리를 댄다. | — | — |
<!-- /drawn:piece-map -->
