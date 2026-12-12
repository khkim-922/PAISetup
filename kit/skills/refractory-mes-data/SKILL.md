---
name: refractory-mes-data
description: "내화물 MES(pn.poscochemical.com · 투비소프트 XPlatform)의 데이터를 사람 손 없이 읽고 쓰는 코드를 짜려는 순간, 그리고 품질관리(qm.poscochemtech.com) 내화물 검사실적(원부재료 · 분쇄 · 혼련 · 성형 · 소성 · 선별 · 제품 · 출하 · CIP · 소싱품 · 기능성)을 기간으로 받아 SQL 로 고르거나 공정끼리 이어 보려는 순간 부른다 — MES 화면 파일(.xfdl)이나 xplatform.mvc 요청을 다루려 할 때, 실적 · 재고를 주기적으로 받아 지켜보거나 다른 시스템의 값으로 MES 를 갱신하거나 실적 등록을 스크립트로 넣으려 할 때. 「MES 조업실적을 10 분마다 받아 와」 · 「로내 재고가 기준을 넘으면 알려 줘」 · 「생산실적 등록을 자동으로」 · 「지난달 소성 검사실적 뽑아 줘」 · 「이 로트 성형부터 선별까지 검사값 보여 줘」. 지금 값 한 번을 묻는 일(「지금 로내 재고 얼마야」 · 「어제 소성 적재 몇 대차야」)도 여기서 읽는다."
---

# 내화물 MES 는 화면이 보내는 요청을 그대로 보내 읽고 쓴다

MES 화면은 조회든 저장이든 서버에 POST 하나를 보내고 XML 표를 주고받는다. 그 요청을 알면 브라우저도 실행기도 없이 화면이 하는 일을
그대로 한다. 화면 위 마우스를 대신 움직이는 길(UI 자동화)은 안 쓴다 — 이 MES 는 표 칸을 윈도에 드러내지 않아 좌표에 기대야 하고,
화면이 조금만 바뀌어도 깨진다.

## 입구 하나

```bash
M="<이 스킬>/scripts/mes.py"
python -X utf8 -I "$M" menu 적재                      # 메뉴 이름 → 화면 번호 · 화면 파일
python -X utf8 -I "$M" screen m310100120              # 그 화면의 호출(request · 조건 · 읽기냐 쓰기냐)과 화면 파일(local)
python -X utf8 -I "$M" call "m310100120-service&find" --param P_FROM_LD_DAY=20261201 --param P_TO_LD_DAY=20261201 --param P_MKG_OP=S --param P_STATUS=0 --out <폴더>
```

명령마다의 인자 · 종료 값은 `--help` 가 든다. EP 로그인을 먼저 부르지 않는다 — 세션은 손이 ep-login 의 세션 파일에 있는 EP 쿠키로
스스로 세우고, 끊겼으면 「다음」이 말한다.

자동화 코드는 이 파일을 실어 `Mes` 하나를 오래 들고 `read(서비스, 조건)` · `write(서비스, 조건, 표)` 로 쓴다. 주기마다 새로 세우지 않는다.
`write` 는 미리 보기 없이 바로 보낸다 — 열쇠로 사람의 확인을 받는 단계는 `call` 명령에만 있다.

## 화면에서 요청까지

1. `menu` 로 화면 번호를 찾는다. 메뉴 표가 MES 화면 전부를 든다
2. `screen` 으로 그 화면의 호출을 본다. 조건에 넣을 값의 꼴(날짜 `yyyymmdd`, 공장 `P100`, 공정 코드 한 글자)은 `screen --all` 의 콤보
   채우기(init) 호출을 `call` 로 보내 받은 코드 표에서 고른다
3. 조건이 헷갈리거나 0 줄이면 `call` 을 거듭 보내기 전에 `local`(화면 파일)의 조회 함수를 처음부터 읽는다 — 서버는 화면이 보내는
   요청만 받으니 화면 파일이 그 요청의 전부를 든다. 동작 이름이 변수면 그 변수를 채우는 자리를 따라간다

## 쓰기 — 등록 · 갱신 · 삭제 · 확정

- **운영 MES 에 바로 들어간다.** 생산실적 등록은 저장과 ERP 확정이 한 단추이고, 확정한 것은 ERP 전송취소로만 되돌린다. 쓰기 자동화를
  짜기 전에 그 화면의 되돌리는 호출을 `screen` 으로 찾아 둔다
- **본문은 짐작해 짓지 않는다.** 화면 파일의 저장 함수가 보내는 표를 틀로 쓴다 — 줄 상태(`_type`) · 열 목록 · 빈 열까지 그대로
  따르고 값만 바꾼다
- **화면이 하던 검사를 자동화 코드가 한다.** 서버에 같은 검사가 있다고 기대지 않는다 — `screen` 이 댄 `function` 을 `local` 에서
  읽어 필수 값 · 조합 검사와 저장 직전에 코드로 채우는 열(작업자 번호 · 설비 · 공장 코드)을 옮긴다
- **처음에는 한 건씩 넣고 화면으로 확인한다.** 사람이 넣은 것과 똑같이 보이면 그 뒤에 묶음으로 돌린다
- **실패한 쓰기를 다시 보내기 전에 조회로 들어갔는지부터 본다** — 두 번 들어갈 수 있다

## 계속 도는 자동화

- 주기는 필요한 만큼만 짧게 잡는다. 바뀐 것만 넘기려면 받은 표를 앞 판과 견줘 다른 줄만 쓴다
- 세션이 안 서면 `Mes` 가 `SessionExpired` 를 올린다 — 사람 없는 실행은 거기서 멈추고 사람에게 알린다. 세션은 사람이 ep-login 으로 다시 세운다
- 사람에게 알리는 메일은 사내 중계로 보낸다 — 중계 값은 사내 환경 문서 `ENV-posco.md` 「네트워크 접근」의 릴레이 줄이 든다

## MES 의 데이터를 뽑는다 — 메뉴 나무 · 원장 · 지금 읽기

어느 화면이 무엇을 드나는 `references/MES_MENU.md`(메뉴 나무)가 든다 — 화면마다 읽기 · 쓰기 호출과 가름(MES 에만 있다 · 지금 상태 ·
SAP 에 이미 있다 · 쓰기 화면 · 상관없다 · 안 쟀다)과 그 화면을 읽는 손가락이 실린다. **SAP 에 이미 있는 것은 스킬 bi-matrix-data 로
받는다** — 이 손은 MES 에만 있는 기준과 지금 상태를 받는다.

```bash
python -X utf8 -I "$M" tree                                  # 메뉴 나무를 다시 짓는다
python -X utf8 -I "$M" ledgers 재고                          # 원장 이름 · 화면 · 갈래(snapshot · dated)
python -X utf8 -I "$M" now wip_stock --where STR_WRHS_CD=D101  # 지금 읽기 — 원장에 안 남긴다(--keep 이면 남긴다)
python -X utf8 -I "$M" fetch stock_age                       # snapshot — 오늘의 모습 한 벌. 서버가 수 분이라 셸 시한을 10 분으로(2 분이면 잘린다)
python -X utf8 -I "$M" fetch downtime --from 20261201 --to 20261209   # dated — 안 받은 날과 다시 받을 날만
python -X utf8 -I "$M" query "SELECT … FROM stock_age WHERE _day = '20261210'" --out <파일.md|파일.json>
python -X utf8 -I "$M" status                                # 받아 둔 원장 · 날
python -X utf8 -I "$M" catalog                               # 받아 둔 원장에서 원장 목록(references/MES_LEDGERS.md)을 다시 짓는다
```

- **원장은 데이터 뿌리 아래 `refractory-mes/mes.sqlite`** 다. snapshot 원장의 `_day` 는 받은 날이라, 지난 날의 모습은 그 날 받아 두지 않았으면 없다
- **SQL 을 짜기 전에 `status <원장>` 을 부른다** — 답의 `catalog` 가 그 원장의 「한 줄」 키 · 「SQL 전에」 · 열마다 꼴 · 잇는 열을 든다(원장 전부는 `references/MES_LEDGERS.md`). 키보다 적은 열로 이으면 줄이 곱으로 분다
- **운영 MES 는 공장 사람들이 함께 쓰는 서버다** — dated 원장의 기간은 물음이 댄 만큼이다. 물음에 범위가 없으면(「알아서 찾아 줘」도)
  짐작해 받지 않고, 무엇을 보려는지와 그 목적에 드는 기간을 사용자에게 묻는다(snapshot · `now` 는 기간이 없어 묻지 않는다). 같은 서버를
  읽는 에이전트를 여럿 띄우지 않는다 — 레인을 나눠도 서버 읽기는 한 레인만 맡는다. 받기가 시한에 걸리면 다시 보내지 않고 사람에게 알린다
- 새 원장은 `screen` 으로 읽기 동작을 찾아 `scripts/mes_ledgers.toml` 에 한 벌을 더하고(칸의 뜻은 그 파일 머리가 든다), 가름은
  `scripts/mes_marks.toml` 에 적은 뒤 `tree` 를 다시 돈다. 새 「서비스&동작」 짝은 화면 파일에서 조회로 쓰인 것을 재고
  `mes_ledger.READ_CALLS` 에 더한다 — 같은 `find` 도 화면에 따라 표를 싣는 쓰기다

## 품질관리 검사실적 — 원장에 받아 SQL 로 고른다

품질관리는 같은 XPlatform 이지만 다른 서버이고 로그인이 없다. 검사실적조회 > 내화물공장 메뉴마다 원장(표) 하나를 두고, 이 PC 의 SQLite 한
파일(데이터 뿌리 아래 `refractory-mes/qm.sqlite`)에 날 단위로 쌓는다. 받은 날은 다시 서버에 안 가고 SQL 로 고른다.

```bash
Q="<이 스킬>/scripts/qm.py"
python -X utf8 -I "$Q" ledgers                                        # 원장 이름 ↔ 메뉴 · 원장에 없는 메뉴(not_ledgers)
python -X utf8 -I "$Q" catalog                                        # 받아 둔 원장에서 원장 목록(references/LEDGERS.md)을 다시 짓는다
python -X utf8 -I "$Q" fetch firing --from 20261101 --to 20261130      # 안 받은 날과 다시 받을 지난 날만 받는다
python -X utf8 -I "$Q" status firing                                   # 받아 둔 날 · 열 · catalog(그 원장의 목록 조각)
python -X utf8 -I "$Q" query "SELECT … FROM firing WHERE _day BETWEEN '20261101' AND '20261130'" --out <파일.md|파일.json>
```

- **SQL 을 짜기 전에 MES 와 같이 `status <원장>` 의 `catalog` 를 읽는다**(원장 전부는 `references/LEDGERS.md`). 설치된 사본은 `catalog --out <파일.md>` 로 그 PC 의 목록을 짓는다
- **꺼내는 파일은 `.md` · `.json` 이다** — `.csv` · `.txt` 는 DRM 이 감싸 다른 프로그램이 못 읽는다. 엑셀로 볼 표는 스킬 drm-office-read 로 짓는다
- **공정을 따라갈 때는 뷰 `lot_trace` 를 고른다** — 잇는 법은 `status lot_trace` 의 `catalog` 가 든다
- 새 메뉴는 `screen <화면 번호>` · `call` 로 읽어 보고 `scripts/qm_ledgers.toml` 에 한 벌을 더한다 — `call` 은 읽기 동작만 보낸다
