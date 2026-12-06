# 설계 — bi-matrix-data

BI-Matrix 보고서의 데이터를 받아 이 PC 의 원장에 쌓고 거기서 고르는 손의 짜임이다. 쓰는 법은 `SKILL.md`, 읽은 자리와 잴 것은
`SOURCES.md` 가 든다.

## 왜 이 꼴인가

- **화면이 아니라 클라이언트의 요청을 보낸다** — 보고서 조회는 PC 의 BI-Matrix 클라이언트(엑셀 위의 i-PORTAL)가 보고서 SQL 에 조건을
  채워 `LocalAgent.maf` 에 POST 하는 일이다. 브라우저는 입구일 뿐이라 브라우저 자동화로는 데이터에 못 닿고, 엑셀 화면을 조작하면 좌표에
  기대다 깨진다. 요청의 꼴(SEED · 길이 머리 + gzip)은 클라이언트 DLL 을 풀어 읽은 것이라 화면이 바뀌어도 안 깨진다
- **SQL 을 옮겨 적지 않는다** — 보고서 SQL 은 부를 때마다 서버의 보고서 파일에서 읽는다. 보고서를 만든 사람이 SQL 을 고치면 원장이 그대로
  따른다. 원장 정의(`ledgers.toml`)에는 그 SQL 이 받는 조건 가운데 달 · 넓게 고정할 것만 적는다
- **넓게 받고 로컬에서 고른다** — 조건마다 따로 받으면 같은 달을 여러 번 받는다. 달 하나를 공장 전부 ·
  단위 원으로 받아 두면 공장 · 단위 · 기간 고르기와 합계는 원장의 SQL 하나다
- **달 단위로 바꿔 끼운다** — 다시 받은 달은 지우고 넣고 달 기록을 고치는 일이 한 거래라, 두 번 받아도 겹치지 않고 도중에 죽어도 반쯤 바뀐
  달이 안 남는다. 기간 조건이 없는 원장은 받을 때마다 같은 표라 달마다 쌓지 않고 `000000` 한 칸을 바꿔 끼운다 — 쌓으면 기간 없이 고른
  합이 받은 달 수만큼 부푼다
- **한 원장을 받는 손은 하나** — 같은 원장을 둘이 받으면 같은 달을 서로 바꿔 끼우고 운영 서버에 같은 조회가 겹쳐 간다. 그래서 `fetch` 는
  서버에 가기 전에 그 원장의 잠금 파일(원장 파일 곁 `ledger.sqlite.<원장>.lock`)을 OS 잠금으로 쥔다 — 손이 죽으면 OS 가 풀어 「받는 중」이
  안 남는다. 다른 원장끼리는 막지 않는다 — 한 파일에 함께 쓰는 순간은 SQLite 가 차례를 세우고 뒤엣것이 기다린다. 읽기(`status` ·
  `query`)는 잠금을 안 쥔다
- **바뀌었나를 먼저 묻는다** — 아직 바뀔 수 있는 달은 그 달의 줄 수와 행 해시 합 두 값만 서버에 묻고, 원장에 적어 둔 값과 다를 때만
  받는다. 서버는 묻기에도 같은 SQL 을 다 돌리지만 내려오는 것이 두 값뿐이다. 묻기와 받기의 차례는 `bim_fetch`, 해시의 꼴은
  `bim_sql.fingerprint` 가 든다
- **마감은 받기를 막지 않고 표시만 한다** — 마감(이듬달 다섯째 영업일) 전 달도 받는다. 그 달은 확정 전이라 부를 때마다 묻고 바뀐 것만
  다시 받으니 덜 찬 값은 다음 판에 채워진다. 막으면 데이터가 들어왔는지조차 못 본다. 덜 찬 숫자가 마감된 숫자로 읽히는 것은 `fetch` ·
  `query` 의 답이 그 달과 마감 날을 대고 「다음」이 사용자에게 말하게 해서 막는다
- **판정과 받기를 가른다** — 달마다 할 일(확정 · 묻지 않고 받기 · 묻고 받기)은 서버 · 원장에 안 닿는 `bim_fetch.decide` 가 가르고,
  `batches` 가 묻지 않고 받을 잇단 달을 묶고, `fetch` 는 그 차례대로 서버와 원장에 닿기만 한다. 새 갈래는 `decide` 의 답 하나로 더한다
- **확정 달은 묶어 받는다** — 원장에 없고 이미 확정인 달은 다시 묻지 않으니 묻기 값을 적어 둘 까닭이 없고, 기간 조건의 두 끝을 넓혀 여러
  달을 한 조회로 받아 `년월` 열로 가른다. 보고서마다 조회 한 번의 값(서버가 보고서를 여는 몫)이 달라 빨라지는 몫이 다르고, 기간을 넓히면
  다른 줄을 내는 보고서도 있어 원장 정의의 `span` 으로 원장마다 켠다. 묶음을 끊는 자리와 받은 줄을 가르는 법은 `bim_fetch.batches` ·
  `_take` 가 든다
- **원장 목록은 받아 둔 원장에서 짓는다** — 원장이 없는 PC 의 모델은 원장 이름만으로 어느 원장에 무슨 열이 있는지 모른다. 열 · 값 수 ·
  이어지는 원장은 보고서 SQL 이 아니라 받은 표가 드니, 받아 둔 원장에서 `catalog` 가 `references/LEDGERS.md` 를 짓는다. 같은 이름의 열이
  원장마다 꼴이 달라(「AA0001 : 임원-CEO」 · 「AA0001」) 앞의 코드로 맞춰 기준 원장과 맞는 몫을 재고, 몫으로 잇는 원장 · 일부만 · 다른
  값을 가른다 — 이름만 같은 열을 이으면 합이 조용히 빈다
- **보고서의 숫자는 원장에서 고르고, 보고서 밖의 테이블은 `sql` 이 바로 묻는다** — 보고서 숫자의 고르기 · 합계는 원장이 한다(배부 · 묶음이
  보고서에만 있다). 보고서에 없는 SAP 테이블의 건수 · 합계는 원장으로 받을 보고서가 없어, `sql` 이 모델이 지은 SELECT 하나를 연결 하나로
  보낸다 — 안 그러면 모델이 엑셀 애드인을 찾아 헤매다 SQL 을 사람에게 넘긴다. 늘 `SELECT * FROM (…)` 로 감싸 보내 SELECT 가 아닌 글은
  서버가 문법으로 거절하고, `--out` 이 없으면 줄 수를 끊어 큰 테이블을 통째로 끌고 오지 않는다

- **섞인 값 열은 원장 정의가 든다** — 보고서는 한 값 열에 단위 · 통화가 다른 값(톤과 원 · 여러 통화 · 여러 단위)을 함께 내기도 한다.
  받은 표는 그 열을 「더하는 값」으로만 보여 줘 모델이 그대로 더한다. 어느 열로 갈라야 하나는 보고서의 뜻이라 표에서 못 뽑으니 원장 정의의
  `split` 이 들고, 원장 목록은 거기서 「갈라 더한다」 줄을 짓고, `query` 는 가를 열 없이 더한 SQL 을 짚는다(`bim_ledger.unsplit`)

- **SAP 밖의 숫자는 파일 원장으로 같은 파일에 든다** — 계획 대비 실적은 두 숫자를 같은 열로 묶어 견주는 일이라, 계획을 따로 두면 견줄
  때마다 두 곳을 읽어 손으로 잇는다. 원장 정의에 `source = "file"` 을 단 원장은 `load` 가 CSV 에서 넣고(`bim_load.read_table` — 표에 든 달만
  바꿔 끼운다), `fetch` 는 거절하고, 마감 · 확정을 안 단다. 어느 문서를 넣나는 정의에 박지 않는다 — 문서마다 표로 바꾸는 스크립트는
  작업 폴더에 서고 스킬은 그 표의 꼴만 정한다

## 조건 값은 어디서 오나

보고서의 조건(`:VS_…`)은 조건 시트(대개 `P1`)의 셀에 이름을 붙인 것이고, 화면의 콤보 · 날짜 칸이 그 셀을 채우면 셀 수식이 SQL 에 넣을
글자(코드 목록은 `;` 로 이은 글자)를 짓는다. 손은 셀 수식을 계산하지 않는다 — 보고서를 마지막에 저장한 때의 셀 값을 읽어 기본값으로 쓰고,
원장 정의의 `month` · `fixed` 가 그 위에 선다. 새 메뉴를 더하는 걸음은 `SKILL.md` 가 든다.

## 조각 지도

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `bim.py` · 입구 | BI-Matrix 보고서 데이터를 받아 이 PC 의 원장에 쌓고 골라 보고, 보고서에 없는 SAP 테이블은 SELECT 하나로 서버에 바로 묻는다. | `bim_book` · `bim_catalog` · `bim_fetch` · `bim_ledger` · `bim_load` · `bim_sap` · `bim_session` · `bim_sql` | ep-login 의 `ep_command` |
| `bim_catalog.py` | 원장 목록 — 원장 파일에 받아 둔 원장마다 무엇으로 가르고(차원) 무엇을 더하나(값) · 한 달 크기를 뽑아 모델이 받기 전에 읽는 글 한 장을 짓는다. | `bim_fetch` · `bim_ledger` | — |
| `bim_fetch.py` | 원장 하나를 채운다 — 원장 정의(스킬의 ``ledgers.toml`` 위에 이 PC 에서 더한 ``local_path``)와 서버의 보고서 정의로 달마다 조건을 짓고, 원장에 없거나 바뀌었을 수 있는 달만 바뀌었나 묻고, 바뀐 달만 받아 바꿔 끼운다. | `bim_book` · `bim_ledger` · `bim_sql` | — |
| `bim_sap.py` | 원장 숫자에서 전표로 내려간다 — 계정 · 코스트센터 · 달로 SAP 계정별 전표 줄(BSIS · BSAS)을 골라, 금액 큰 차례의 줄과 다 더한 합을 낸다. | `bim_sql` | — |
| `bim_session.py` | BI-Matrix 세션 — ep-login 의 세션 파일로 SSO 를 지나 BI-Matrix 쿠키 · 사용자 번호를 받고, 보고서 파일 · SELECT 를 보낸다. | `bim_wire` | ep-login 의 `ep_session` |
| `bim_book.py` | 보고서 파일(.mtzb — 엑셀 바이너리 통합 문서) 하나를 읽는다 — 데이터셋의 SQL · 연결, 조건 이름이 가리키는 셀, 그 셀에 저장된 값. 망에 닿지 않는다. | — | — |
| `bim_ledger.py` | 원장 — 받은 보고서 표를 이 PC 의 SQLite 한 파일에 달 단위로 쌓는다. | — | — |
| `bim_load.py` | 파일 원장의 표 하나를 읽는다 — BI-Matrix 를 거치지 않은 숫자(계획 · 목표처럼 문서에 든 것)를 CSV 한 장에서 달마다 가른 줄로 낸다. | — | — |
| `bim_sql.py` | 보고서 SQL 을 클라이언트가 하듯 채운다 — 주석 걷기 · 조건 이름 찾기 · 값 채우기 · 바뀌었나를 묻는 감싸기. 서버에 닿지 않는다. | — | — |
| `bim_wire.py` | BI-Matrix 클라이언트가 서버와 주고받는 꼴 — 보낼 본문을 짓고 받은 답을 표로 푼다. | — | — |

**입구에서 내려가는 나무** — 줄마다 조각과 그 머리말 첫 문장. 한 조각은 처음 닿은 자리에서만 펴고 다시 닿으면 `↑` 로 가리킨다. 클래스는 메서드를 그 아래에 든다. `←` 뒤는 그 조각을 부르는 다른 스킬이다. 인스턴스를 거친 부름은 이어지지 않는다.

- `main` — 명령 하나 — JSON 답 하나와 종료 값.
  - `parser` — 명령마다의 인자 — --help 가 이것에서 선다.
  - `do_catalog` — 원장 목록 한 장 — 받아 둔 원장에서 메뉴 지도 · 열 → 원장 · 원장 자세히를 지어 ``--out`` 에 쓴다(없으면 스킬의 원장 목록 — 이 PC 에서 더한 원장은 ``--out`` 의 목록에만 싣는다).
    - `bim_ledger.ledger_path` — 원장 파일의 자리 — ``%LOCALAPPDATA%\bi-matrix\ledger.sqlite``(``LEDGER_ENV`` 가 바꾼다). 사람이 더한 원장 정의도 이 곁에 산다.
    - `bim_catalog.render` — 원장 목록 한 장 — 메뉴 지도(고를 원장 좁히기) · 열 → 원장(이 갈래 · 이 값은 어디에 · 무엇으로 잇나) · 원장 자세히(고른 원장만).
      - `bim_ledger.read_only` — 원장 파일의 읽기 전용 연결 — 원장을 바꾸는 문은 SQLite 가 거절한다(``sqlite3.Error``). 블록을 나가면 닫는다.
      - `profile` — 원장 하나 — 받은 달 · 가장 나중 달의 줄 수 · 받는 시간(``_paces`` 의 (달 수, 초) 이나 None) · 열마다 (이름, 형, 서로 다른 값 수, 보기). 원장이 없으면 None.
        - `bim_ledger.quoted` — 이름을 SQLite 이름 꼴로 — 겹따옴표로 감싸고 안의 겹따옴표는 둘로 쓴다.
      - `joins` — 여러 원장에 같은 이름으로 서는 가르는 열마다 (열, 기준 원장, 기준 코드 수, [(원장, 코드 수, 맞는 몫)]) — 맞는 몫은 그 원장의 코드 가운데 기준에도 있는 것의 몫이다.
        - `_codes` — (머리말 없음)
          - ↑ `bim_ledger.quoted`
          - `code` — 열 값 하나의 코드 — 원장마다 「AA0001 : 임원-CEO」 · 「AA0001」 처럼 꼴이 달라도 같은 코드가 나온다.
        - `_against` — 원장마다 (원장, 코드 수, 그 코드 가운데 ``base`` 에도 있는 몫).
      - `_map` — 메뉴 지도 — 묶음마다 원장 이름과 메뉴 이름 · 기간 꼴 · 한 칸 줄 수 · 시간 한 줄.
        - `_menu` — 원장 정의의 메뉴 이름 → (묶음, 묶음을 뗀 이름) — 「《원가》 당기제조원가 세부」 → (원가, 당기제조원가 세부).
        - `_size` — 한 칸 줄 수와 받는 시간 — 「9,678 줄 · 6 달 약 21 초」 · 기간 없는 원장은 「한 번 약 6 초」. 잰 판이 없으면 그렇게 말한다.
        - `bim_fetch.is_file` — 파일 원장인가 — BI-Matrix 보고서가 아니라 ``load`` 가 CSV 에서 넣는 원장(계획 · 목표처럼 문서에 든 숫자)이다.
      - `_index` — 열 → 원장 — 열마다 기준 원장과, 코드로 잇는 원장 · 일부만 맞는 원장 · 안 맞는 원장.
      - `_detail` — 원장 자세히 — 원장마다 절 하나: 기간 · 받은 달 · 한 칸 줄 수 · 시간 · 더하는 값 · 가르는 열(값 수 · 분류 열은 보기) · 갈라 더할 값 열.
        - `_period` — (머리말 없음)
          - ↑ `bim_fetch.is_file`
        - ↑ `_size`
        - `_column` — (머리말 없음)
        - `split_lines` — 원장 정의의 ``split`` 한 줄씩 — 값 열마다 가를 열과 까닭. 없으면 빈 목록.
    - `_specs` — 원장 정의 전부(스킬 + 이 PC 에서 더한 것) — 꼴이 틀렸거나 이름이 겹치면 Stop(인자).
      - `bim_fetch.ledgers` — 원장 정의 전부 — 이름 → 정의. 스킬의 정의 위에 사람이 더한 정의(``local_path``)를 얹고, 사람이 더한 원장에는 ``local`` 표시를 단다.
        - `_read` — 정의 파일 하나의 원장들 — 없으면 빈 것. 꼴이 틀렸으면 BadPlan.
          - `BadPlan` — 원장 정의의 꼴이 틀렸거나 이름이 겹치거나, 보고서에서 그 데이터셋 · 조건을 못 찾았거나, span 으로 못 받는다.
        - `local_path` — 사람이 더한 원장 정의의 자리 — 원장 파일 곁. 원장 파일의 자리를 정하는 환경값(``BIM_LEDGER``)을 따른다.
          - ↑ `bim_ledger.ledger_path`
        - ↑ `BadPlan`
        - `_check_split` — 원장 정의의 ``split`` 꼴 — 값 열 → 가를 열 이름 목록(하나 이상)이 아니면 BadPlan.
          - ↑ `BadPlan`
      - ↑ `bim_fetch.BadPlan`
  - `do_load` — 파일 원장 하나에 CSV 한 장을 넣는다 — 표에 든 달마다 그 달을 통째로 바꿔 끼우고(표에 없는 달은 그대로), 달마다 넣은 줄 수를 낸다.
    - ↑ `_specs`
    - ↑ `bim_fetch.is_file`
    - ↑ `bim_fetch.local_path`
    - ↑ `bim_ledger.ledger_path`
    - ↑ `bim_ledger.read_only`
    - `bim_ledger.text_columns` — 원장 파일의 어느 원장에서든 글(TEXT)인 열의 이름 — 다른 원장과 잇는 코드 열은 수처럼 보여도 글로 넣어야 값 꼴이 맞는다.
      - ↑ `quoted`
    - `bim_load.read_table` — CSV 한 장 → ``Table``. ``month``(YYYYMM)를 주면 줄 전부가 그 달이고, 안 주면 ``_month`` 열의 값대로 가른다.
      - `BadTable` — 표를 원장에 넣을 꼴이 아니다 — 말이 무엇을 고칠지 든다.
      - `_kind` — 열 하나의 꼴 — 빈 칸을 빼고 다 수면 "num", 아니면 "text". 앞이 0 인 수가 있으면 "text". 쉼표 든 수와 수 아닌 값이 섞였으면 ``BadTable``(어느 값을 고칠지 댄다).
        - ↑ `BadTable`
      - `Table` — (머리말 없음)
      - `_month` — (머리말 없음)
        - ↑ `BadTable`
      - `_cell` — (머리말 없음)
    - `_month` — (머리말 없음)
    - ↑ `bim_load.BadTable`
    - `bim_ledger.Ledger` — 원장 파일 하나를 받는 쪽 — 쓰기 연결 하나를 든다.
      - `_lock` — 잠금 파일의 첫 바이트를 쥔다 — 쥔 파일을 내고, 다른 손이 쥐었으면 ``Busy``.
        - `Busy` — 다른 손이 이 원장을 받고 있다 — 그 받기가 끝난 뒤 다시 부른다.
      - `_named` — 원장 이름이 표 이름으로 설 꼴인가 — 그 이름을 내고, 아니면 ``BadLedger``.
        - `BadLedger` — 원장 이름이 꼴이 아니거나, 받아 둔 열과 새로 받은 열이 다르다.
      - `Ledger.close` — (머리말 없음)
      - `Ledger.same_columns` — 받아 둔 열이 보고서가 내는 ``wanted`` 와 같나 — 받아 둔 열을 내고(표가 없으면 빈 목록), 있는데 다르면 ``BadLedger``(보고서가 바뀌었다 — 부르는 쪽이 원장을 새 이름으로 다시 짓게 한다).
        - `columns` — 받아 둔 표의 열(``_month`` 빼고) — 표가 없으면 빈 목록. 쓰기 · 읽기 전용 어느 연결로든 읽는다.
          - ↑ `quoted`
        - ↑ `BadLedger`
      - `Ledger.put` — 그 달을 통째로 바꿔 끼운다 — 지우고 넣고 달 기록을 고치는 일이 한 거래다.
        - ↑ `Ledger.same_columns`
        - ↑ `_named`
        - ↑ `quoted`
      - `Ledger.touch` — 바뀌지 않았다고 확인한 달 — 받은 때만 지금으로 고친다(확정 판정은 받은 때로 한다).
      - `Ledger.paced` — 한 번에 받은 달 수와 걸린 초 — 그 원장의 앞 기록을 갈아 끼운다(서버 · 보고서가 바뀌면 가장 나중 판이 맞다).
      - `Ledger.month` — (머리말 없음)
    - ↑ `bim_ledger.Busy`
    - ↑ `bim_ledger.BadLedger`
  - `do_query` — 원장에 SELECT 하나 — 읽기 전용 연결이라 원장을 못 바꾼다.
    - ↑ `bim_ledger.ledger_path`
    - `bim_ledger.query` — 원장 파일에 읽기 전용 연결로 SELECT 하나.
      - ↑ `read_only`
    - ↑ `bim_fetch.ledgers`
    - ↑ `bim_fetch.BadPlan`
    - `_add_next` — 「다음」에 할 말 하나를 잇는다 — 앞선 말 뒤에 붙인다.
    - `bim_ledger.unsplit` — SQL 이 짚은 원장마다 갈라 더해야 할 값 열을 가를 열 없이 더한 것 — 원장 → {값 열: 가를 열 목록}. ``splits`` 는 원장 → {값 열: 가를 열 목록}(원장 정의의 ``split``)이다.
      - `_says` — SQL 에 그 열 이름이 낱말로 나오나 — 한글 열 이름도 낱말 경계로 보고, SQLite 처럼 대소문자를 안 가린다(``\w`` 가 한글을 든다).
    - `bim_ledger.holes` — SQL 이 짚은 원장마다 그 기간에서 안 받은 달 — 원장 → 달 목록(빈 원장은 안 싣는다). 기간은 ``_spans`` 가 든다.
      - `_spans` — SQL 이 짚은 원장마다 (그 기간의 달 차례, 받아 둔 달) — 기간은 SQL 이 막은 처음 ~ 끝(``asked_period``)이고, 막지 않은 쪽은 그 원장에 받아 둔 처음 · 끝 달이다.
        - `asked_period` — SQL 이 ``_month`` 를 견준 달 값(``MONTH_TERM``)이 막은 기간의 (처음, 끝) — 막지 않은 쪽은 None 이다.
          - `shift` — ``YYYYMM`` 에서 ``by`` 달 옮긴 ``YYYYMM``.
        - ↑ `read_only`
        - `month_range` — ``YYYYMM`` 두 끝을 포함하는 달 목록.
    - ↑ `bim_fetch.is_file`
    - `bim_ledger.held` — SQL 이 짚은 원장마다 그 기간에서 받아 둔 달 — 원장 → 달 목록(빈 원장은 안 싣는다). 기간은 ``_spans`` 가 든다.
      - ↑ `_spans`
    - `bim_fetch.is_closed` — 마감한 날이 지났나 — 마감 날 당일은 아직 열렸다고 본다.
      - `closes_on` — 그 달이 마감하는 날 — 이듬달의 ``CLOSE_DAYS`` 째 영업일(주말 · 양력 공휴일을 뺀 날).
    - `_unclosed_note` — 마감 전 달을 사용자에게 말하라는 「다음」 — 그 달의 숫자는 아직 들어오는 중이라 마감된 달처럼 읽히면 분석이 조용히 작다.
      - `_ym` — (머리말 없음)
      - ↑ `bim_fetch.closes_on`
    - `_write_csv` — CSV 한 장(UTF-8 BOM — 엑셀이 한글을 그대로 연다).
    - `_rows_out` — 줄을 답 크기에 맞춰 싣는다 — 줄은 열 이름 → 값.
  - `do_status` — 받아 둔 원장 · 달 — 원장마다 한 줄(처음 · 끝 달 · 달 수 · 줄 수 · 확정 안 된 달), 원장 하나를 짚으면 달마다 줄 수 · 받은 때 · 확정인가. 원장마다 달을 다 펴면 받은 해만큼 답이 길어진다.
    - ↑ `_specs`
    - ↑ `bim_ledger.ledger_path`
    - `_local` — status 의 ``local`` 칸 — 이 PC 에서 더한 원장(이름 → 이름표)이 없으면 빈 것이라 답에 안 선다.
      - ↑ `bim_fetch.local_path`
    - ↑ `bim_ledger.read_only`
    - `bim_ledger.months` — 받아 둔 달 — 원장 · 달 차례로. 원장을 안 주면 전부.
    - ↑ `bim_ledger.columns`
    - ↑ `bim_fetch.is_file`
    - `bim_fetch.settled` — 그 달을 받은 때가 바뀔 수 있는 때(그 달 뒤 ``OPEN_MONTHS`` 달의 끝)를 지났나. 기간 없는 원장의 칸(``TIMELESS``)은 늘 바뀔 수 있다.
  - `_fetch_args` — fetch 의 원장 이름 · 기간 → (첫 달, 끝 달) — 모르는 원장이거나 기간이 틀리면 Stop(인자). 세션 앞 거름이기도 하다.
    - ↑ `_specs`
    - ↑ `bim_fetch.local_path`
    - ↑ `bim_fetch.is_file`
    - `_period` — ``--from`` · ``--to`` → (첫 달, 끝 달) — 꼴이 아니거나 거꾸로면 Stop(인자).
      - ↑ `_month`
  - `_want` — lines 의 인자 → 고를 것(``bim_sap.Want``) — 기간 · 계정 · 코스트센터가 틀리면 Stop(인자). 세션 앞 거름이기도 하다.
    - ↑ `_period`
    - `bim_sap.Want` — 무엇을 고르나 — 계정 · 코스트센터는 하나 이상 가운데 적어도 한 갈래, 달은 같은 해 안의 처음 · 끝.
    - `bim_sap.check` — 서버에 가기 전에 고르는 값을 잰다 — 계정이나 코스트센터가 하나는 있고 · 코드가 꼴이고 · 달이 같은 해 안이다.
      - `BadWant` — 고르는 값의 꼴이 틀렸다 — 서버에 가기 전에 멈춘다.
      - `code_of` — 원장 열의 값(「52216105 : 이름」)이나 코드 → 코드. 꼴이 아니면 BadWant.
        - ↑ `BadWant`
    - ↑ `bim_sap.BadWant`
  - `do_fetch` — 원장 하나를 그 기간만큼 채운다 — 달마다 받았나(got) · 그대로였나(same) · 확정이라 안 물었나(kept). 마감 전 달도 받고, 그 달이 있으면 「다음」이 그 달의 숫자가 아직 들어오는 중이라고 사용자에게 말하게 한다(줄이 없으면 아직 안 들어왔다고). ``PACE_MONTHS`` 달 이상(기간 없는 원장은 한 칸을) 새로 받은 판은 걸린 초를 원장에 적는다 — 원장 목록이 받는 시간의 어림으로 싣는다.
    - ↑ `_fetch_args`
    - ↑ `bim_ledger.Ledger`
    - ↑ `bim_ledger.ledger_path`
    - ↑ `bim_ledger.BadLedger`
    - ↑ `bim_ledger.Busy`
    - `bim_fetch.Plan` — 원장 하나를 받는 판 — SQL · 연결 · 보고서가 내는 열과, 달을 빼고 다 채운 조건 값.
      - `Plan.of` — 원장 정의와 서버의 보고서로 판을 세운다 — ``name`` 은 부르는 쪽이 ``ledgers`` 에서 가린 이름이다.
        - ↑ `ledgers`
        - `bim_book.read_book` — 보고서의 뼈 — 코드 · 이름 · 데이터셋(이름 · 연결 코드 · 연결 이름 · SQL · 열 수) · 조건 이름 → 셀 자리.
          - `_zip` — (머리말 없음)
            - `BadBook` — 보고서 파일이 꼴이 아니다 — 통합 문서가 아니거나 MatrixBook 이 없다.
          - ↑ `BadBook`
          - `defined_names` — 정의된 이름 → ``'시트'!$열$행`` 글자. 통합 문서 전체에 선 이름 가운데 수식이 셀 하나 · 범위 하나뿐인 것(PtgRef3d · PtgArea3d)만 읽고, 그 밖의 이름(시트에만 선 것 · 다른 통합 문서 · 셈이 붙은 수식)은 뺀다.
            - `_records` — BIFF12 레코드 (형, 몸통) — 형과 길이는 7 비트씩 이은 가변 길이 수다.
            - `_sheet_name` — BrtBundleSh 몸통의 시트 이름 — 상태(4) · 시트 번호(4) · 관계 id(글자) 뒤에 온다.
              - `_wide` — BIFF12 글자(4 바이트 글자 수 + UTF-16LE) — (글, 다음 자리).
            - ↑ `_wide`
            - `_ref_of` — 이름 수식 하나 → ``'시트'!$C$11`` · ``'시트'!$O$8:$O$22`` — 셀 · 범위 하나가 아니면 None.
              - `_xti_sheet` — 외부 시트 표의 한 줄 → 이 통합 문서의 시트 이름 — 다른 통합 문서를 가리키면 None.
              - `_col` — (머리말 없음)
        - ↑ `BadPlan`
        - `bim_book.saved_values` — 조건 이름마다 보고서 조건 셀에 저장된 값 — 셀 하나를 가리키는 이름만, 글자로. 범위 이름(콤보의 선택지)은 조건 값이 아니다.
          - `cell_of` — ``'P1'!$C$11`` 꼴의 자리 하나의 값 — 범위면 그 칸들의 값 목록(빈 칸은 뺀다). 시트나 셀이 없으면 None.
            - `_cols` — (머리말 없음)
              - ↑ `_col`
        - `bim_book.read_cells` — 시트 이름 → {셀 자리(``C11``) → 값} — 글자는 str, 수는 float(정수면 int). 수식 셀은 저장된 결과 값이다.
          - ↑ `_zip`
          - ↑ `BadBook`
          - `_shared` — 공유 문자열 표 — BrtSSTItem 마다 서식 깃발(1) 뒤의 글자.
            - ↑ `_wide`
            - ↑ `_records`
          - ↑ `_records`
          - ↑ `_wide`
          - `_sheet_cells` — 시트 하나의 셀 값 — 행 머리(BrtRowHdr)가 행을, 셀 레코드의 첫 4 바이트가 열을 준다.
            - ↑ `_records`
            - ↑ `_col`
            - `_plain` — (머리말 없음)
            - `_rk` — RK 수 — 아래 두 비트가 「100 으로 나눴나」 · 「정수인가」다.
            - ↑ `_wide`
        - `bim_sql.conditions` — SQL 이 받는 조건 이름 — 주석을 걷은 뒤 ``:VS_…`` 를 나온 차례대로 한 번씩.
          - `strip_comments` — ``--`` 줄 주석과 ``/* */`` 덩어리 주석을 걷는다 — 홑따옴표 글자 · 겹따옴표 이름 안과 ``/*+`` 힌트는 둔다.
        - `bim_sql.no_rows` — 채운 SQL 의 열만 받는 SELECT — 서버가 열 정의를 내고 줄은 안 낸다.
        - `fix_at` — 그 원장의 정의를 고치라는 「다음」 — ``change`` 를 어디서 하나. 스킬의 원장은 설치가 다시 까는 사본이라 원본 저장소를 대고, 이 PC 에서만 고칠 길(``local_path`` 에 새 이름으로 한 벌)을 곁에 단다.
          - ↑ `ledgers`
          - ↑ `local_path`
      - `Plan.values` — 그 달의 조건 값 전부 — 달 조건이 없는 원장은 달과 상관없이 같다.
      - `Plan.sql_for` — 그 달의 SQL — ``last`` 를 주면 기간 조건의 뒤 끝을 그 달로 채워 ``month`` ~ ``last`` 를 한 번에 받는다.
        - ↑ `Plan.values`
        - `bim_sql.bind` — 주석을 걷고 조건마다 값을 채운 SQL — 이름은 ``VS_…`` 로 받는다(앞의 쌍점 없이). 이름 뒤에 이름 글자가 이어지면 그 자리가 아니라서 ``VS_공장`` 이 ``VS_공장_내`` 의 머리를 먹지 않는다.
          - ↑ `strip_comments`
          - `literal` — 값 하나의 SQL 글자 — ``;`` 로 이었으면 ``'a','b'`` 목록, 아니면 ``'a'``.
          - `Unbound` — 채우지 않은 조건이 SQL 에 남았다 — ``names`` 가 그 이름들이다.
    - ↑ `bim_fetch.BadPlan`
    - ↑ `bim_sql.Unbound`
    - ↑ `bim_fetch.fix_at`
    - `bim_fetch.fetch` — 원장 하나를 그 달들만큼 채운다 — 달마다 할 일을 가르고(``decide``) 묶은 뒤(``batches``) 차례로 한다.
      - `_steps` — ``fetch`` 의 몸통 — 묶음마다 서버 · 원장에 닿아 달마다 한 줄을 낸다.
        - `batches` — (달, 할 일) 차례 → (할 일, 달 묶음) 차례 — 잇단 ``TAKE`` 달은 해 안에서 ``span`` 까지 한 묶음이고, 나머지는 달 하나가 한 묶음이다.
        - `decide` — 그 달에 할 일 하나 — 서버 · 원장에 닿지 않는다.
          - ↑ `settled`
        - `_take` — 잇단 확정 달 묶음을 한 번에 받아 ``SPAN_COLUMN`` 으로 달마다 갈라 바꿔 끼운다 — 달마다 한 줄을 낸다.
          - ↑ `BadPlan`
          - ↑ `fix_at`
        - `_get` — 그 달 하나를 받아 바꿔 끼운다 — 묻기 값 ``probe`` 를 함께 적는다.
        - `_probe` — 서버에서 그 달의 (줄 수, 해시 글자) — 원장에 적어 둔 것과 견줄 두 값.
          - `bim_sql.fingerprint` — 채운 SQL 을 감싸 ``N``(줄 수) · ``H``(행 해시의 합을 글자로)를 내는 SELECT — 행의 차례와 상관없이 같은 행들이면 같은 값이다.
            - `_ident` — (머리말 없음)
      - ↑ `is_closed`
      - ↑ `closes_on`
      - ↑ `bim_ledger.shift`
    - ↑ `bim_ledger.month_range`
    - ↑ `bim_fetch.local_path`
    - ↑ `_unclosed_note`
    - ↑ `_ym`
  - `do_lines` — 원장 숫자 → 그 숫자를 이룬 SAP 전표 줄 — 금액 큰 차례 ``--most`` 줄(답 크기에 맞춰 덜어)과 다 더한 합. 원장의 합과 견줄 값(``--expect``)을 주면 맞나를 단다.
    - `bim_sap.lines` — 금액(절댓값) 큰 차례(``ORDER``)의 줄 ``most`` 개와 다 더한 합 · 줄 수 — ``want`` 는 ``check`` 를 지난 것이다.
      - `lines_sql` — 고른 줄 전부 — 두 표를 잇고, 금액을 원으로 · 차대로 부호를 단다.
        - `where` — 한 표의 WHERE — 클라이언트 · 회사 · 해 · 달 · 계정 · 코스트센터 · 적요. ``want`` 는 ``check`` 를 지난 것이다.
          - ↑ `bim_sql.literal`
          - ↑ `code_of`
    - ↑ `_want`
  - `do_report` — 보고서 하나 — 데이터셋마다 연결 · 조건과, 조건마다 보고서에 저장된 값 · 콤보의 선택지.
    - ↑ `bim_book.read_book`
    - ↑ `bim_book.read_cells`
    - ↑ `bim_sql.conditions`
    - ↑ `bim_book.saved_values`
    - `bim_book.choices` — 범위를 가리키는 이름마다 그 칸들의 값 목록 — 콤보의 선택지다.
      - ↑ `cell_of`
    - ↑ `bim_fetch.local_path`
    - `_write_sqls` — 데이터셋마다 SQL 원문 한 장(``<이름>.sql``) — 경로들을 낸다.
  - `do_reports` — 보고서 이름에 낱말이 든 것 — 코드 · 이름 · 폴더 · 고친 때.
    - ↑ `bim_sql.literal`
    - ↑ `_rows_out`
  - `do_sql` — SELECT 하나를 연결 하나(기본은 SAP 테이블이 읽히는 「MES분석시스템」)로 서버에 보낸다 — 보고서 · 원장에 없는 테이블의 건수 · 합계를 묻는 자리다.
    - ↑ `_write_csv`
    - ↑ `_rows_out`

**어디서도 안 닿는 조각** — 표 · 인스턴스를 거쳐 부르거나 아무도 안 부른다.

- `bim_session.answered` — 서버가 받았나 — 거절(``bim_wire.refusal``)이 아니다.
  - `bim_wire.refusal` — 답이 거절(``<@e@>까닭``)이면 그 까닭 글, 아니면 None — 거절은 길이 머리 없이 맨 앞부터 글이다.
- `bim_session.Bim` — BI-Matrix 세션 하나 — ``download`` · ``select`` 가 보낸다.
  - `Bim.enter` — 토큰을 SSO 입구에 내 쿠키를 이 통에 세우고(``_hand_in``) 뷰어 화면의 사용자 번호를 낸다 — 번호가 없으면 ``SessionExpired``.
    - `Bim._hand_in` — SSO 넘김 칸을 BI-Matrix SSO 입구에 낸다 — 쿠키가 이 통에 선다.
      - `Bim._open` — 이 통의 쿠키로 요청 하나를 ``agent`` 로 보내고(본문이 있으면 폼으로) 답 바이트를 낸다 — 앱의 거절 글도 답으로 낸다.
    - `Bim._viewer_user` — 이 통의 쿠키로 뷰어 화면을 받아 박힌 사용자 번호를 낸다 — 세션이 안 섰으면 빈 글자, 못 받으면 ``AppError``.
      - ↑ `Bim._open`
  - `Bim.handover_url` — 환경이 가리키는 SSO 넘김 화면의 URL.
  - ↑ `Bim._hand_in`
  - `Bim.alive` — 세션이 사나 — 뷰어 화면이 사용자 번호를 박아 내면 산 것이다.
    - ↑ `Bim._viewer_user`
  - ↑ `Bim._viewer_user`
  - ↑ `Bim._open`
  - `Bim.download` — 보고서 파일 — 서버가 거절하면 ``AppError``.
    - ↑ `Bim._open`
    - ↑ `answered`
    - ↑ `bim_wire.refusal`
  - `Bim.select` — SELECT 하나 — ``bim_wire.parse_table`` 꼴. 서버가 SQL 을 거절하면 ``AppError``(그 말을 붙여).
    - ↑ `Bim._open`
    - `bim_wire.query_body` — SELECT 하나를 보내는 본문 — 연결 코드 · 채운 SQL · 사용자 번호. ``hashcode`` 는 요청마다 새 값이다(클라이언트가 그렇게 보낸다).
      - `seed` — 클라이언트의 ``MTXEncoder.Encrypt(encSEED, text)`` 와 같은 글자.
    - ↑ `answered`
    - `bim_wire.parse_table` — 답 하나 → 열 이름 · 열 형(``"num"`` · ``"text"``) · 줄. 수 열의 값은 float, 빈 값은 None. 거절이면 ``Refused``.
      - `unpack` — 길이 머리 + gzip 덩어리들을 바이트로 다 이은 뒤 한 번에 푼 글 — 덩어리 경계가 줄이나 한글 한 자 가운데에 걸려도 안 깨진다.
        - ↑ `refusal`
        - `Refused` — 서버가 ``<@e@>`` 로 거절했다 — 메시지가 서버의 말이다.
      - ↑ `Refused`
    - ↑ `bim_wire.Refused`
<!-- /drawn:piece-map -->
