# 스킬 code-optimize 의 손 — 설계

다듬기의 기계 훑기 걸음이 쓰는 손이다. 코드 묶음 하나(스킬 묶음 · 저장소 스크립트 · 설치기 · 앱)를 뿌리로 받아, 점검 자 가운데 기계가
믿을 만하게 재는 축마다 한 법으로 센 분모를 낸다. 축마다 심어 둔 대조가 그 셈이 제가 말하는 것을 볼 수 있음을 같은 판에서 증명한다.
셈은 판정이 아니다 — 줄마다 결함인가는 읽는 레인과 부모가 가른다.

## 단위 가르기

받은 뿌리에서 단위를 가른다. 뿌리 바로 아래 폴더 하나가 단위 하나이고, 뿌리에 바로 놓인 파일은 단위 `.` 이다. 뿌리 아래 폴더에
`SKILL.md` 가 하나라도 서면 스킬 묶음으로 읽어, 이력 축이 단위의 글로 `SKILL.md` 와 `references/*.md` 를 읽는다 — 아니면 단위 안의
`*.md` 를 읽는다. 단위를 넘는 싣기 · 가져간 이름 · 같은 몸의 「단위 사이」 는 이 가르기에 선다.

대상은 뿌리 아래의 코드 파일(`.py` `.js` `.mjs` `.sh` `.ps1`)이다. 닿음을 찾는 참조 나무는 뿌리를 품은 저장소(`.git` 이 선 가장 가까운
윗 폴더) 전체다 — 대상 밖에서 부르는 검사 · 훅 · 스크립트도 닿음이다. 저장소 밖이면 뿌리 하나가 참조 나무다. 두 나무 모두 남의 도구 ·
생성물 · 문서 폴더 · 심은 표본(`fixtures`)을 뺀다 — 문서가 이름을 대는 것은 코드가 닿는 것이 아니다.

## 조각의 나무

부르는 방향은 위에서 아래 하나다 — 입구가 손가락을 엮고, 손가락은 바탕 조각만 부르며 서로 부르지 않는다.

- **`sweep.py` · 입구** — 훑기 한 판: 뿌리를 받아 고른 축의 손가락을 차례로 돌려 줄을 내고, 그 축에 심은 대조를 돌려 CONTROL 줄을
  낸다. 바깥: 표준 출력
  - **`sweep_base.py` · 바탕** — 훑는 마당: 뿌리에서 단위를 가르고, 대상 코드 파일과 참조 나무를 고르고, 파일마다 임자 단위와 자리를
    댄다. 바깥: 파일 시스템(읽기만)
  - **`control.py` · 바탕** — 심은 대조 하나의 꼴과 그 판정 — 손가락이 `CONTROLS` 로 내고 입구가 표본 뿌리에 돌려 잰다. 바깥: 없음(받은
    줄만 읽는다)
  - **`source_text.py` · 바탕** — 코드 글을 언어마다 낱말 줄기 · 주석 줄 · 정의 줄 · 입구 여부로 읽는다. 바깥: 없음(받은 글만 읽는다)
  - **`import_graph.py` · 바탕** — 마당의 코드 파일에서 싣기 그래프(누가 무엇을 싣고 어떤 이름을 가져가나)를 소스로 읽는다. 단위를 넘는
    싣기인가 · 같은 이름의 파일 가운데 어느 것인가도 여기서 가른다. 바깥: 마당
  - 손가락 — 축 하나에 하나, 저마다 `run(마당) → 줄` 과 심은 대조 `CONTROLS` 를 낸다
    - **`loads.py`** — 모듈 사이 고리 · 손이 같은 단위의 손을 싣는 자리 · 단위를 넘는 싣기를 센다. 바깥: 싣기 그래프
    - **`handout_names.py`** — 단위를 넘어 가져간 이름과 가리킨 글을 임자 단위의 내준 표(`HANDED_OUT` · `GUIDES`)에 댄다. 바깥: 단위마다의
      `scripts/handout.py` 와 싣기 그래프 · 참조 나무의 글
    - **`unreached.py`** — 아무것도 안 닿는 정의와 검사만 닿는 정의를 센다. 바깥: 싣기 그래프와 참조 나무의 글
    - **`same_bodies.py`** — 여러 자리에 든 같은 몸(파일째 · 함수 · 덩어리)과 닮은 짝 · 같은 이름을 센다. 바깥: 대상 파일의 글
    - **`entries.py`** — 입구마다 `--help` · 모르는 플래그 · 인자 오류의 출력 약속 · 플래그 자리를 소스로 가린다. 바깥: 대상 입구와 그것이 싣는
      모듈의 글
    - **`swallowed.py`** — 오류를 받아 넘기거나 빈 값으로 바꾸는 자리의 명부를 낸다. 바깥: 대상 파일의 글
    - **`start_guards.py`** — 제 시작을 안 지키는 파이썬 입구(표준 출력 인코딩 · `python -I` 의 곁 모듈 싣기)를 센다. 바깥: 싣기 그래프와
      참조 나무의 글(입구를 부르는 줄)
    - **`history.py`** — 주석과 단위 글에 선 이력 줄(날짜 · 이슈 번호 · 결정 번호 · 커밋 해시 · 「옛」 꼴)을 센다. 바깥: 대상 파일과 단위 글
    - **`mirrors.py`** — 주석이 스스로 사본이라 부르는 자리를 그 주석이 대는 짝과 맞대어 지금 같은지 가린다. 바깥: 참조 나무의 코드 파일
  - **`fixtures/<축>/`** — 축마다 아는 양성 표본과 깨끗한 음성 표본 — 각각 작은 코드 뿌리 하나다
- **`tree.py` · 따로 선 입구** — 코드 그래프에서 단위 폴더 하나의 손 · 손가락 뼈대를 그린다. 바깥: `<뿌리>/graphify-out/graph.json`

나눈 까닭 — 단위 가르기 · 파일 고르기 · 글 읽기 · 싣기 그래프 · 대조의 꼴은 여러 축이 함께 쓰는 일이라 바탕에 한 벌만 둔다. 같은 일을 축마다 베끼면
한 축을 고칠 때 다른 축이 조용히 낡는다. 싣기 그래프는 한 판에 한 번 짓고 그 판의 축이 함께 쓴다.

## 대조 — 셈을 믿어도 되나

손가락마다 심은 표본 둘이 있다 — 아는 자리를 찾나(양성)와 깨끗한 자리를 깨끗하다고 하나(음성). 기대값은 그 자리가 왜 걸려야
하나 · 왜 안 걸려야 하나에서 선다(대조의 이름 칸) — 돌려서 나온 값이 기대값이 되지 않는다. 여느 판도 고른 축의 대조를 함께 돌려
CONTROL 줄을 낸다. `FAIL` 이 하나라도 서면 그 판의 그 축 셈은 믿지 않는다 — 손가락이 볼 수 있다고 말하는 것을 그 판에서 못 봤다는
뜻이다. `--self-check` 는 대조만 돌린다. 표본은 저장소의 특정 파일에 묶이지 않아 어느 저장소에서든 같은 답을 낸다.

## 뼈대 그리기의 계약

`tree.py` 는 graphify 코드 그래프 하나만 읽는다 — 자리는 `<뿌리>/graphify-out/graph.json` 이고, 그래프를 짓고 채우는 일은 그래프를
쓰는 스킬(code-impact)의 손이 든다. 그래프 곁의 다른 파일이나 그 손의 코드는 안 싣는다 — 간선의 `confidence` 가 `FILLED` 면 소스의
구문 나무로 채운 간선으로 읽는다.

## 조각의 지도

아래는 코드에서 뽑은 지도다 — 줄의 문장은 그 조각 머리말의 첫 문장이라, 문장을 고치려면 머리말을 고치고 다시 짓는다.

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `sweep.py` · 입구 | 훑기 한 판 — 뿌리를 받아 고른 축의 손가락을 차례로 돌려 줄을 내고, 그 축에 심은 대조를 돌려 CONTROL 줄을 낸다. | `entries` · `handout_names` · `history` · `loads` · `mirrors` · `same_bodies` · `start_guards` · `swallowed` · `sweep_base` · `unreached` | — |
| `tree.py` · 입구 | 코드 그래프에서 단위 폴더 하나의 손 · 손가락 뼈대를 그린다 — 읽기만 한다. | `source_text` · `sweep_base` | — |
| `entries.py` | 입구마다 ``--help`` · 모르는 플래그 · 인자 오류의 출력 약속 · 플래그 자리를 소스로 가린다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `handout_names.py` | 단위를 넘어 가져간 이름과 가리킨 글을 임자 단위의 내준 표(``HANDED_OUT`` · ``GUIDES``)에 댄다. | `control` · `import_graph` · `sweep_base` | — |
| `loads.py` | 모듈 사이 고리 · 손이 같은 단위의 손을 싣는 자리 · 단위를 넘는 싣기를 센다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `mirrors.py` | 주석이 스스로 사본이라 부르는 자리를 그 주석이 대는 짝과 맞대어 지금 같은지 가린다 — 주석이 색인이다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `start_guards.py` | 제 시작을 안 지키는 파이썬 입구(표준 출력 인코딩 · ``python -I`` 의 곁 모듈 싣기)를 센다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `unreached.py` | 아무것도 안 닿는 정의와 검사만 닿는 정의를 센다. | `control` · `import_graph` · `source_text` · `sweep_base` | — |
| `history.py` | 주석과 단위 글에 선 이력 줄(날짜 · 이슈 번호 · 결정 번호 · 커밋 해시 · 「옛」 꼴)을 센다. | `control` · `source_text` · `sweep_base` | — |
| `import_graph.py` | 마당의 코드 파일에서 싣기 그래프(누가 무엇을 싣고 어떤 이름을 가져가나)를 소스로 읽는다. | `source_text` · `sweep_base` | — |
| `same_bodies.py` | 여러 자리에 든 같은 몸(파일째 · 함수 · 덩어리)과 닮은 짝 · 같은 이름을 센다. | `control` · `source_text` · `sweep_base` | — |
| `swallowed.py` | 오류를 받아 넘기거나 빈 값으로 바꾸는 자리의 명부를 낸다 — 판정이 아니라 셈이다. | `control` · `source_text` · `sweep_base` | — |
| `control.py` | 심은 대조 하나의 꼴과 그 판정 — 손가락이 ``CONTROLS`` 로 내고 입구가 표본 뿌리에 돌려 잰다. | — | — |
| `source_text.py` | 코드 글을 언어마다 낱말 줄기 · 주석 줄 · 정의 줄 · 입구 여부로 읽는다. | — | — |
| `sweep_base.py` | 훑는 마당 — 뿌리에서 단위를 가르고, 대상 코드 파일과 참조 나무를 고르고, 파일마다 임자 단위와 자리를 댄다. | — | — |

**입구에서 내려가는 나무** — 줄마다 조각과 그 머리말 첫 문장. 한 조각은 처음 닿은 자리에서만 펴고 다시 닿으면 `↑` 로 가리킨다. 클래스는 메서드를 그 아래에 든다. `←` 뒤는 그 조각을 부르는 다른 스킬이다. 인스턴스를 거친 부름은 이어지지 않는다.

- `main` — 한 판 — 고른 축의 줄, 그 축의 대조, 다음 걸음 한 줄.
  - `parser` — 명령의 인자 꼴 — 뿌리 · 고를 축 · 참조 나무 뿌리 · 대조만 돌리기.
  - `sweep_base.Field` — 훑는 마당 하나 — 뿌리 · 참조 나무 뿌리 · 단위 · 대상 파일 · 읽은 글과, 한 판 안에서 축들이 함께 쓰는 셈의 자리(``memo``).
    - `repo_of` — 뿌리를 품은 저장소 — ``.git``(폴더든 작업 트리의 파일이든)이 선 가장 가까운 윗 폴더. 없으면 뿌리 그대로.
    - `walk` — ``top`` 아래에서 ``exts`` 로 끝나는 파일 — ``SKIP_DIRS`` 폴더는 안 들어간다.
    - `Field.read` — 파일 글 — UTF-8 로 읽고 깨진 바이트는 대체 글자로 둔다(훑기가 멈추지 않게). 한 판에 한 번만 읽는다.
    - `Field.tree_files` — 참조 나무에서 ``exts`` 로 끝나는 파일.
      - ↑ `walk`
    - `Field.rel` — 자리 글 — 참조 나무 뿌리에서 본 경로.
    - `Field.snippet` — 줄 글 칸 — 앞뒤 빈칸을 걷고 ``SNIPPET`` 자까지, 탭은 빈칸으로(칸 가르기를 안 깨게).
    - `Field.unit_dir` — 단위의 폴더 — 단위 ``.`` 는 뿌리다.
    - `Field.owner` — 파일의 임자 — 대상이면 단위 이름, 대상 밖 검사 파일이 경로에 단위 이름을 들면 ``<단위>(검사)``, 그 밖은 ``밖:<첫 폴더>``.
      - `Field.is_check` — 검사 파일인가 — 검사 폴더(``CHECK_DIRS``) 아래이거나 이름이 검사 꼴(``CHECK_NAME``)이다.
    - ↑ `Field.is_check`
    - `Field.unit_docs` — 단위의 글 — 스킬 묶음이면 ``SKILL.md`` 와 ``references/*.md``, 아니면 단위 안의 ``*.md``.
      - ↑ `Field.unit_dir`
      - ↑ `walk`
  - `sweep_axis` — 축 하나를 마당에 돌린 (줄, 넘어졌나) — 넘어지면 ``ERROR`` 줄 하나와 그 까닭.
  - `say` — 줄 하나를 탭으로 가른 칸으로 표준 출력에 낸다.
  - `controls` — 축 하나의 심은 대조를 돌린 ``CONTROL`` 줄 — 표본 뿌리마다 손가락을 한 번 돌린다.
    - ↑ `sweep_axis`
    - ↑ `sweep_base.Field`
- `main` — 뼈대 한 장 — 그래프를 읽고 다섯 절을 차례로 찍는다(``--json`` 이면 JSON 도 쓴다).
  - `parser` — 명령의 인자 꼴 — 단위 폴더 · 저장소 뿌리 · JSON 으로 낼 파일 · 그릴 깊이.
  - ↑ `sweep_base.repo_of`
  - `load_graph` — graph.json — 못 읽거나 ``nodes`` · ``links`` 가 없으면 ``ValueError``.
  - `Skeleton` — 그래프에서 읽은 단위 폴더 하나 — 폴더 안 코드 노드 · 파일마다의 사실 · 부름 간선(안쪽 · 들어오는 · 짐작) · 들어오는 가리킴.
    - `Skeleton._facts` — 파일 하나의 사실 — 파이썬이면 ``py_facts``, 아니면 빈 사실, 못 읽으면 그렇다는 표시.
      - `py_facts` — 파이썬 파일의 사실 — 정의의 첫 줄 → 끝 줄 · 안쪽 함수의 줄 → 둘레 함수 · 모듈 수준 대문자 이름 · 짓는 패턴 · 글로 적은 파일 이름(줄과 함께) · ``__main__`` 갈래가 있나. 못 읽으면 ``OSError`` · ``SyntaxError`` · ``UnicodeDecodeError``.
    - `Skeleton._take` — 간선 하나를 갈래에 넣는다 — 안쪽 부름 · 들어오는 확실한 부름 · 폴더를 넘는 짐작 부름 · 들어오는 가리킴.
    - `Skeleton.where` — 노드의 자리 — 파일 이름:첫 줄(-끝 줄).
      - `line_of` — ``L<줄>`` 꼴 자리의 줄 번호 — 꼴이 아니면 0.
    - `Skeleton.n_callers` — 노드를 부르는 쪽의 수(서로 다른 노드).
    - `Skeleton.starts` — 입구 — (노드, 까닭). 명령 파일의 ``main()`` 과 폴더 밖에서 확실히 불리는 부를 것.
      - ↑ `line_of`
    - `Skeleton.draw_tree` — 입구 하나에서 내려가는 나무를 찍는다 — 처음 닿은 노드만 펴고, 다시 닿으면 ``↑`` 로 가리킨다.
      - `Skeleton._edge_marks` — 간선의 표시 — 파일을 넘으면 ``>파일``, 채운 간선이면 ``+ast``, 짐작이면 ``?<확신>(근거)``.
      - ↑ `Skeleton.n_callers`
      - ↑ `Skeleton.where`
      - ↑ `line_of`
    - ↑ `Skeleton._edge_marks`
    - `Skeleton.draw_unplaced` — 안 놓인 것을 찍고 그 노드들을 낸다 — 걸음이 안 닿은 부를 것, 부를 것 표시가 없는 파일, 폴더를 넘는 짐작 간선.
      - ↑ `line_of`
      - ↑ `Skeleton.where`
      - ↑ `Skeleton.n_callers`
    - `Skeleton.draw_outside` — 그래프 밖의 사실을 파일마다 한 줄씩 찍는다 — 대문자 이름 · 짓는 패턴 · 글로 적은 파일 이름.
    - `Skeleton.draw_pointers` — 들어오는 가리킴을 파일마다 한 줄씩 찍는다.
    - `Skeleton.write_json` — 뼈대를 JSON 한 장으로 쓴다.

**어디서도 안 닿는 조각** — 표 · 인스턴스를 거쳐 부르거나 아무도 안 부른다.

- `control.Control` — 심은 대조 하나 — 이름(왜 걸리나 · 왜 안 걸리나), 표본 뿌리(그 축의 ``fixtures/<축>/`` 아래 자리), 손가락이 낸 줄에 대는 판정.
- `control.row_with` — 대조의 판정 — 갈래가 ``kind`` 인 줄 가운데 ``parts`` 가 저마다 어느 칸에든 글로 든 줄이 있나.
- `control.no_rows` — 대조의 판정 — 갈래가 ``kinds`` 인 줄이 하나도 없나(``kinds`` 가 비면 어떤 줄도).
- `entries._spread` — 같은 모듈 안에서 ``seed`` 의 함수를 이름으로 부르는 함수까지 넓힌 모음.
- `entries._top_defs` — 맨 위 함수 · 클래스 이름 → 노드 — 못 읽는 글이면 빈 사전.
- `entries.json_writers` — 그 모듈에서 JSON 을 표준 출력에 쓰는 맨 위 함수 — 표준 출력 쓰기(``print`` · ``stdout`` 의 ``write``)의 인자가 ``json.dumps`` 나 그것을 돌려주는 같은 모듈의 함수에서 온 것(그 함수 안의 이름에 담아 넘겨도), 그리고 그런 함수를 부르는 함수.
  - ↑ `_top_defs`
  - ↑ `_spread`
- `entries.parser_builders` — 그 모듈에서 argparse 파서를 짓는 맨 위 이름 — ``ArgumentParser`` 를 잇거나 부르는 클래스 · 함수, 그리고 그것을 부르는 함수.
  - ↑ `_top_defs`
  - ↑ `_spread`
- `entries.unknown_flags` — argparse 입구의 「모르는 플래그」 칸 — ``parse_args`` 는 거절, ``parse_known_args`` 는 남은 것을 ``if`` · ``assert`` 로 다시 보나.
- `entries.argparse_cells` — argparse 로 인자를 받는 파이썬 입구의 칸 — 그 입구도 실은 모듈도 파서를 안 지으면 None. ``helpers`` 는 그 입구가 부르는 이름 가운데 실은 모듈에서 온 것 → 그 모듈의 글이다 — 바탕 파서와 JSON 을 찍는 끝 함수를 거기서 찾는다.
  - ↑ `parser_builders`
  - ↑ `json_writers`
  - ↑ `unknown_flags`
- `entries.argv_cells` — ``sys.argv`` 를 손으로 읽는 파이썬 입구의 칸 — 읽지 않으면 「인자 안 읽음」.
- `entries.python_entry` — 파이썬 입구의 칸 — argparse 면 그 칸, 아니면 손 파싱의 칸.
  - ↑ `argparse_cells`
  - ↑ `argv_cells`
- `entries.js_entry` — JS 입구의 칸 — 손 파싱만 가린다.
- `entries.sh_entry` — sh 입구의 칸 — ``case`` 의 ``*)`` 갈래와 도는 읽기를 본다.
  - `source_text.code_lines` — 줄들 — 주석뿐인 줄과 덩어리 주석 줄은 빈 줄로 바꾼다(줄 번호는 그대로).
    - `comment_lines` — 줄 번호 → 그 줄의 주석 글. 파이썬은 ``#`` 주석과 모듈 · 함수 · 클래스의 머리 글 줄, 다른 말은 줄 주석(``#`` · ``//``)과 덩어리 주석(``<# #>`` · ``/* */``) 줄이다.
      - `_py_comment_lines` — 파이썬의 ``#`` 주석과 머리 글 줄 — 줄 번호 → 글.
      - `_outside_quotes` — ``mark`` 가 따옴표 밖에 처음 선 자리 — 없으면 -1. 문자열 안의 ``'*/*'`` 를 덩어리 주석의 시작으로 읽으면 뒤의 코드가 다 주석이 된다.
    - `whole_comment` — 그 줄이 주석뿐인가 — 앞에 코드가 없다.
- `entries.ps_lines` — PowerShell 글의 코드 줄 — 주석 · 빈 줄을 걷는다.
  - ↑ `source_text.code_lines`
- `entries.ps_is_entry` — PowerShell 파일이 입구인가 — 맨 위 ``param(`` 이 서거나, 점 소싱으로 안 실리면서 맨 위에서 함수 정의 밖의 일을 한다.
  - ↑ `ps_lines`
- `entries.ps_entry` — PowerShell 입구의 칸 — 고급 스크립트인가 · 남은 인자를 삼키나 · 자리 인자에 ``--help`` 가 묶이나.
  - ↑ `ps_lines`
- `entries.is_entry` — 입구로 보는 파일인가 — 파이썬 · JS 는 명령으로 띄우는 파일, sh 는 다, PowerShell 은 ``ps_is_entry``.
  - ↑ `ps_is_entry`
  - `source_text.is_hand` — 명령으로 띄우는 파일인가 — 파이썬은 ``__main__`` 갈래, JS 는 ``require.main`` 이나 맨 위의 ``process.argv``, sh · PowerShell 은 다.
- `entries.run` — 입구마다 한 줄 — 말마다의 칸과 걸린 칸 수.
  - `import_graph.graph_of` — 그 마당의 싣기 그래프 — 처음 부를 때 짓고 마당의 ``memo`` 에 둔다.
    - `Graph` — 참조 나무의 싣기 전부 — ``loads`` 와, 짓는 데 읽은 코드 글(``texts``) · 파이썬 파일(``py_all``).
      - ↑ `sweep_base.Field`
      - `Load` — 싣기 한 줄 — 싣는 파일 · 실리는 파일 · 줄 · 가져간 이름 · 꼴(import · path · by-name · require · dot · run) · 함수 안인가 · 가져간 이름 → 싣는 파일 안의 이름(``as`` 로 바꾼 것).
        - `Load.names_cell` — 가져간 이름 칸 — 이름을 차례로 잇고, 이름 없이 모듈째 실었으면 그렇다고.
      - `front_dirs` — 그 파일이 맨 위에서 ``sys.path`` 앞에 넣는 폴더들 — ``insert(0, …)`` · ``sys.path[:0] = [...]`` (맨 위 ``for`` 의 원소도).
        - `_eval_path` — 맨 위 줄의 경로 식을 어림으로 셈한다 — ``Path(__file__)`` · ``.parent`` · ``.parents[n]`` · ``/`` · ``str()`` · ``os.path.*``. 모르면 None.
      - ↑ `source_text.is_hand`
      - `Graph.crossing` — 단위를 넘는 싣기인가 — 실리는 쪽이 대상이고, 띄우기가 아니고, 싣는 쪽이 그 단위도 그 단위의 검사도 아니다.
      - `Graph._named_dirs` — 글에 문자열로 선 단위 이름의 폴더들 — 형제 단위의 모듈을 경로를 지어 싣는 꼴을 따른다.
      - `Graph.resolve` — 파이썬이 싣는 차례를 흉내 낸다 — 그 파일(없으면 같은 폴더의 입구)이 ``sys.path`` 앞에 넣은 폴더 · 제 폴더 · 글에 선 단위 폴더 · 대상에 하나뿐인 같은 이름 · 참조 나무에 하나뿐인 같은 이름.
      - `Graph._python` — 파이썬 파일 하나의 싣기 — ``import`` · 경로로 싣기 · 이름으로 싣기와, 그 이름에 붙은 ``.x`` 를 가져간 이름으로 센다.
        - ↑ `Graph._named_dirs`
        - ↑ `Load`
        - ↑ `Graph.resolve`
        - `Graph._path_load` — 경로로 싣기 — ``.py`` 로 끝나는 문자열을 든 부름의 값을 받은 이름을 그 파일로 읽는다(같은 이름이 여럿이면 글에 선 단위 · 같은 폴더의 것을 고른다).
          - `pick_file` — 같은 이름의 파일 가운데 가리킨 것 — 글에 선 단위 이름이 경로에 든 것, 없으면 ``here`` 와 같은 폴더의 것, 없으면 다.
          - ↑ `Load`
        - `Graph._by_name_loads` — 이름으로 싣는 손의 부름 → 그 싣기. 실은 모듈을 그대로 돌려주는 함수(``def reader(): return load("x")``)의 부름도 든다.
          - ↑ `Load`
          - ↑ `Graph.resolve`
      - ↑ `Graph._path_load`
      - ↑ `Graph._by_name_loads`
      - `Graph._js` — JS 파일 하나의 ``require`` — 분해한 이름 · ``X.y`` 를 가져간 이름으로 센다.
        - ↑ `Load`
      - `Graph._runs` — sh · PowerShell 이 해석기로 띄우는 스크립트 — 꼴 ``run``. 같은 폴더의 것을 먼저, 없으면 참조 나무에 하나뿐인 같은 이름. 주석은 안 본다.
        - ↑ `source_text.code_lines`
        - `Graph._by_file_name` — 파일 이름 하나를 자리로 — 같은 폴더의 것, 없으면 참조 나무에 하나뿐인 같은 이름. 저 자신이면 None.
        - ↑ `Load`
      - `Graph._dot` — 점 소싱 — 주석 밖의 줄마다 ``pattern`` 을 대고, 첫 묶음이 실리는 파일 이름이다.
        - ↑ `source_text.code_lines`
        - ↑ `Graph._by_file_name`
        - ↑ `Load`
      - ↑ `Graph._by_file_name`
  - ↑ `is_entry`
  - ↑ `python_entry`
  - ↑ `js_entry`
  - ↑ `sh_entry`
  - ↑ `ps_entry`
- `handout_names.Table` — 한 단위의 내준 표 — 표 파일 · 이름의 자리(표 파일의 폴더) · 파일 → 이름들 · 가리켜도 되는 글.
- `handout_names.tables` — 단위 이름 → 그 단위의 내준 표. 표 파일이 없거나 못 읽으면 그 단위는 빠진다.
  - ↑ `Table`
- `handout_names._key` — 실린 파일의 표 열쇠 — 표 폴더 아래면 그 폴더에서 본 자리, 아니면 파일 이름.
- `handout_names.load_rows` — 단위를 넘는 싣기마다 ``NOTABLE`` · ``NOFILE`` · ``MISSING`` 줄과, 표가 있는 파일에서 실어 간 이름.
  - ↑ `_key`
- `handout_names.untaken_rows` — ``HANDED_OUT`` 에 섰는데 다른 임자의 코드가 안 가져가는 이름마다 ``UNTAKEN`` — 값 파일의 열쇠는 따옴표 낱말, 메서드 꼴은 ``.m``, 그 밖은 실제로 실어 간 이름으로 잰다.
- `handout_names.run` — 가져간 이름 · 가리킨 글과 내준 표가 어긋난 자리의 줄 — 표가 하나도 없으면 빈 목록.
  - ↑ `tables`
  - ↑ `import_graph.graph_of`
  - ↑ `load_rows`
  - ↑ `untaken_rows`
  - `_guide_rows` — ``GUIDES`` 의 글마다 — 단위에 없으면 ``GONE``, 다른 단위의 글 어느 줄에도 단위 이름과 함께 안 서면 ``UNTAKEN``.
- `history.hits` — 그 줄에 걸린 꼴들 — 해시는 숫자와 글자를 함께 든 것만, 색 값 줄의 ``#숫자`` 는 이슈로 안 센다.
- `history.run` — 이력 줄 · 파일마다의 수 · 합계.
  - ↑ `hits`
  - ↑ `source_text.comment_lines`
- `loads.cycles` — 강하게 이어진 묶음(Tarjan) 가운데 둘 넘는 것 — 묶음마다 자리 차례로.
- `loads.cycle_rows` — ``CYCLE`` 줄 — 대상 모듈 사이의 싣기(띄우기도)로 이은 고리마다 하나.
  - ↑ `cycles`
- `loads.hand_rows` — ``HAND>HAND`` · ``FINGER>HAND`` 줄 — 파이썬 · JS 모듈이 같은 단위의 손을 싣는 자리.
- `loads.cross_rows` — ``CROSS`` 줄 — 단위를 넘는 싣기마다 하나, 자리 차례로.
- `loads.run` — 고리 · 손이 손을 싣기 · 단위를 넘는 싣기의 줄.
  - ↑ `import_graph.graph_of`
  - ↑ `source_text.is_hand`
  - ↑ `cycle_rows`
  - ↑ `hand_rows`
  - ↑ `cross_rows`
- `mirrors.anchor` — (이름, 갈래) — 주석 덩어리에 걸린 이름. 머리 글이면 그 함수, 아니면 같은 줄이나 바로 아래 줄의 대입 · 정의. 없으면 빈 글 둘.
- `mirrors.value_of` — 그 파일에서 ``name`` 의 값(상수 — (``"값"`` | ``"식"``, 글)) 또는 몸의 낱말(함수 — 튜플). 없으면 None.
  - `source_text.py_tokens` — 파이썬 글의 (꼴 줄기, 이름 줄기) — 주석 · 머리 글 · 줄바꿈 낱말을 걷고 문자열은 ``S`` · 숫자는 ``0`` 으로 둔다.
  - `source_text.js_tokens` — JS 글의 (꼴 줄기, 이름 줄기) — 파이썬과 같은 법이고, 주석과 문자열은 글자 꼴로 걷는다.
  - `source_text.brace_end` — ``start`` 뒤 첫 ``{`` 와 짝을 이루는 ``}`` 의 자리 — 여는 괄호가 없으면 -1, 짝이 안 닫히면 글 끝.
  - `_flat` — 다른 말 사이에서도 견줄 수 있게 — 값 글의 따옴표 · 빈칸 · 괄호 꼴을 걷는다.
- `mirrors.comparable` — 견줄 꼴 — 상수 값은 따옴표 · 빈칸 · 괄호 꼴을 걷은 글, 함수 몸은 그대로.
  - ↑ `_flat`
- `mirrors.same_value` — 이름이 달라도 값이 같은 상수가 그 파일에 있으면 그 이름 — 없으면 빈 글.
  - ↑ `comparable`
- `mirrors.verdict` — 사본 하나와 그 짝의 판정 글 — 견줄 줄 모르는 꼴(``READABLE`` 밖)이면 「못 견줌」.
  - ↑ `value_of`
  - ↑ `same_value`
  - ↑ `comparable`
- `mirrors.run` — 사본이라 부르는 주석마다 한 줄과 끝의 ``SUMMARY``.
  - `source_text.comment_blocks` — (첫 줄, 끝 줄, 글) — 잇닿은 주석뿐인 줄은 한 덩어리로, 코드 뒤에 붙은 주석은 그 줄 하나로.
    - ↑ `comment_lines`
    - `bare` — 주석 줄의 글만 — 앞뒤의 주석 표(``#`` · ``//`` · ``/*`` · ``*/`` · ``<#`` · ``#>`` · 머리 글 따옴표)와 빈칸을 걷는다.
    - ↑ `whole_comment`
  - ↑ `anchor`
  - ↑ `import_graph.pick_file`
  - ↑ `verdict`
- `same_bodies.Unit` — 견줄 조각 하나 — 자리 · 줄 범위 · 이름 · 두 줄기 · 겹침을 빨리 찾는 조각 지문.
- `same_bodies._dedent` — 떼어 낸 덩어리의 들여쓰기를 걷는다 — 낱말 가르기가 첫 줄 들여쓰기에 걸리지 않게.
- `same_bodies.py_units` — 파이썬 파일의 견줄 조각 — 함수 · 메서드 · 클래스와 그 안의 덩어리.
  - ↑ `source_text.py_tokens`
  - ↑ `_dedent`
  - ↑ `Unit`
- `same_bodies.js_units` — JS 파일의 견줄 조각 — ``function 이름(`` 부터 짝 괄호까지.
  - ↑ `source_text.brace_end`
  - ↑ `source_text.js_tokens`
  - ↑ `Unit`
- `same_bodies.ratio` — 두 줄기의 닮음 — 빠른 어림이 ``least`` 밑이면 0.
- `same_bodies.same_files` — ``FILE`` 줄과, 묶음마다 두 벌째부터의 파일(조각 견주기에서 뺀다).
  - `source_text.tokens` — 언어에 맞는 (꼴 줄기, 이름 줄기) — 파이썬 · JS 밖이면 빈 줄기 둘.
    - ↑ `py_tokens`
    - ↑ `js_tokens`
- `same_bodies.collect_units` — 대상 파이썬 · JS 파일의 견줄 조각 — 파일째 사본의 두 벌째부터는 뺀다.
  - ↑ `Unit`
  - ↑ `py_units`
  - ↑ `js_units`
- `same_bodies.candidate_pairs` — 견줄 짝 — 조각 지문을 ``SHARED_MIN`` 넘게 함께 든 짝(흔한 지문은 안 센다). 한 조각과 그 안의 덩어리는 짝이 아니다.
- `same_bodies.join` — 짝을 견주어 같은 몸끼리 잇는다 — (묶음 뿌리 → 조각들, 묶음 뿌리 → 가장 낮은 닮음, 단위 사이의 닮은 짝들).
  - ↑ `ratio`
- `same_bodies.run` — 같은 파일 · 몸이 같은 묶음 · 닮은 짝 · 같은 이름의 줄.
  - ↑ `same_files`
  - ↑ `collect_units`
  - ↑ `join`
  - ↑ `candidate_pairs`
  - `_group_rows` — ``GROUP`` 줄 — 묶음 안에서 바깥 조각이 서면 그 안의 덩어리 줄은 뺀다(한 겹침을 두 번 세지 않게).
  - `_near_rows` — ``NEAR`` 줄 — 두 자리가 이미 같은 묶음에 든 짝과, 같은 짝의 안 덩어리는 뺀다.
  - `_name_rows` — ``NAME`` 줄 — 같은 맨 위 함수 이름이 여러 단위에 선 것. 입구 이름(``ENTRY_NAMES``)과 ``GROUP`` 이 이미 다 든 이름은 뺀다.
    - ↑ `source_text.py_tokens`
- `source_text.def_name` — 그 줄이 맨 위 함수의 정의면 그 이름 — 아니면 빈 글.
- `start_guards.prints_non_ascii` — 아스키 밖 글자를 든 문자열의 보기 하나 — 찍는 부름이 없거나 그런 문자열이 홀로 선 글(머리 글)뿐이면 빈 글.
- `start_guards.guard_places` — (맨 위에 지키는 줄이 섰나, 지키는 줄을 든 함수 이름들).
- `start_guards.first_sibling_import` — 맨 위(함수 밖) 문장 가운데 곁의 모듈(제 폴더의 같은 이름 ``.py``)을 처음 싣는 줄.
- `start_guards.isolated_dies` — ``python -I`` 로 띄우면 죽는 (줄, 모듈) — 첫 곁 모듈 싣기보다 앞서 끝난 맨 위 문장이 그 폴더를 ``sys.path`` 에 안 넣었다.
  - ↑ `first_sibling_import`
  - ↑ `import_graph.front_dirs`
- `start_guards.loaded_closure` — ``start`` 와 그것이 거슬러 내려가며 싣는 파이썬 모듈 전부.
- `start_guards.guarded` — 그 묶음이 표준 출력을 UTF-8 로 세우나 — 맨 위에 지키는 줄이 서거나, 지키는 줄을 든 함수를 묶음 어디서 부른다.
  - ↑ `guard_places`
- `start_guards.callers` — 부르는 줄 칸 — 참조 나무에서 해석기와 그 파일 이름이 함께 선 줄 가운데 UTF-8 을 주는 줄 · 안 주는 줄의 수.
- `start_guards.run` — 인코딩을 안 지키는 입구와 ``-I`` 에서 죽는 입구의 줄.
  - ↑ `import_graph.graph_of`
  - ↑ `source_text.is_hand`
  - ↑ `prints_non_ascii`
  - ↑ `guarded`
  - ↑ `loaded_closure`
  - ↑ `callers`
  - ↑ `isolated_dies`
- `swallowed.empty_value` — 빈 값인가 — ``None`` · 거짓 · 빈 글 · 0 · 빈 모음 · 인자 없는 ``list()`` 꼴.
- `swallowed.py_rows` — 파이썬 글의 (줄, 둘레 조각, 꼴).
  - ↑ `empty_value`
- `swallowed.line_rows` — sh · PowerShell · JS 글의 (줄, 둘레 함수, 꼴) — 줄 꼴(``LINE``)과 여러 줄에 걸친 빈 catch.
  - ↑ `source_text.comment_lines`
  - ↑ `source_text.def_name`
  - ↑ `source_text.whole_comment`
- `swallowed.run` — 삼킨 자리마다 한 줄과 끝의 ``SUMMARY``.
  - ↑ `py_rows`
  - ↑ `line_rows`
- `unreached.PyDefs` — 한 파이썬 파일의 정의와 그 안의 읽기 · 이름으로 찾는 문자열 · 속성 이름.
  - `PyDefs._name_strings` — 이름으로 찾는 자리에 선 문자열 — ``getattr`` · ``hasattr`` 의 둘째 인자, 튜플 · 목록 · 모음의 원소, 사전의 값(열쇠는 안 센다).
  - `PyDefs.attrs_outside` — ``own`` (그 정의의 몸) 밖에 선 ``.이름`` 들.
  - `PyDefs._name_loads` — (읽은 이름, 둘레 함수들) — 둘레 함수가 그 이름을 제 것으로 묶었나를 가리려고 둘레를 함께 든다.
  - `PyDefs.binds` — 그 함수가 그 이름을 제 것(매개변수 · 지역 대입)으로 묶나 — 밖의 이름이라 밝혔으면 아니다.
  - `PyDefs.reads` — 그 이름을 읽는 자리가 있나 — ``own`` (그 정의의 몸) 안과, 둘레 함수가 같은 이름을 제 것으로 묶은 자리는 뺀다.
    - ↑ `PyDefs.binds`
- `unreached.Reach` — 한 판의 닿음 셈 — 그래프 · 파일마다의 정의 · 거슬러 싣는 쪽을 한 번씩만 짓는다.
  - ↑ `sweep_base.Field`
  - ↑ `import_graph.Graph`
  - ↑ `PyDefs`
  - `Reach.defs` — 파일 하나의 정의 — 한 번만 읽고, 못 읽는 글이면 None.
    - ↑ `PyDefs`
  - `Reach.kind_of` — 닿은 자리의 갈래 — 검사 파일이면 ``check``, 아니면 ``product``.
  - `Reach.unit_attrs` — 같은 단위의 다른 파이썬 파일에 선 ``.이름`` — 오리 꼴로 넘겨 부르는 메서드(겉 · 손 객체)를 닿는다고 본다.
    - ↑ `Reach.defs`
  - `Reach.used_through` — f 의 ``name`` 을 실어 쓰는 자리의 갈래 — {"product", "check"}. 다시 내주기만 하는 쪽은 세 다리까지 위로 따른다.
    - ↑ `Reach.defs`
    - ↑ `Reach.kind_of`
  - `Reach.upstream` — f 를 싣는 파일 — 거슬러 ``depth`` 다리까지, 그리고 f 의 모듈 이름을 문자열로 든 곁의 파일(이름으로 싣는 표).
    - ↑ `Reach.defs`
  - `Reach.method_hits` — 메서드 ``name`` 이 닿는 갈래 — 제 몸 밖 · 같은 단위의 ``.name``, 싣는 쪽의 ``.name`` (파이썬 밖이면 글자로).
    - ↑ `Reach.unit_attrs`
    - ↑ `Reach.kind_of`
  - `Reach.name_hits` — 맨 위 이름 ``name`` 이 닿는 갈래 — 같은 파일의 읽기, 가져가 쓰는 쪽, 모듈째 실은 쪽의 ``모듈.name``.
    - ↑ `Reach.used_through`
    - ↑ `Reach.kind_of`
  - `Reach.string_hits` — 이름으로 찾는 문자열 · 지어 찾는 머리말이 ``name`` 에 닿는 갈래 — 같은 파일과 싣는 쪽.
    - ↑ `PyDefs`
    - ↑ `Reach.kind_of`
  - `Reach.text_hit` — 파이썬이 아닌 코드 · 설정 파일이 F 의 이름과 ``name`` 을 함께 대면 그 파일의 갈래 하나 — 없으면 빈 모음.
    - ↑ `Reach.kind_of`
  - `Reach.python` — 파이썬 파일 하나의 안 닿는 정의 — (이름, 갈래, 줄, 검사만 닿나). 갈래마다의 닿음을 차례로 모은다.
    - ↑ `Reach.defs`
    - ↑ `Reach.upstream`
    - ↑ `Reach.method_hits`
    - ↑ `Reach.name_hits`
    - ↑ `Reach.string_hits`
    - ↑ `Reach.text_hit`
  - `Reach.shell_like` — sh · JS · PowerShell 파일 하나의 안 닿는 맨 위 함수 — 낱말 셈이다.
    - ↑ `source_text.code_lines`
    - ↑ `source_text.def_name`
- `unreached.run` — 안 닿는 정의 · 검사만 닿는 정의의 줄.
  - ↑ `Reach`
  - ↑ `import_graph.graph_of`
<!-- /drawn:piece-map -->
