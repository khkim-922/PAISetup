---
name: refractory-mes-data
description: "내화물 MES(pn.poscochemical.com · 투비소프트 XPlatform)의 데이터를 사람 손 없이 읽고 쓰는 코드를 짜려는 순간, 그리고 품질관리(qm.poscochemtech.com) 내화물 검사실적(원부재료 · 분쇄 · 혼련 · 성형 · 소성 · 선별 · 제품 · 출하 · CIP · 소싱품 · 기능성)을 기간으로 받아 SQL 로 고르거나 공정끼리 이어 보려는 순간 부른다 — MES 화면 파일(.xfdl)이나 xplatform.mvc 요청을 다루려 할 때, 실적 · 재고를 주기적으로 받아 지켜보거나 다른 시스템의 값으로 MES 를 갱신하거나 실적 등록을 스크립트로 넣으려 할 때. 「MES 조업실적을 10 분마다 받아 와」 · 「로내 재고가 기준을 넘으면 알려 줘」 · 「생산실적 등록을 자동으로」 · 「지난달 소성 검사실적 뽑아 줘」 · 「이 로트 성형부터 선별까지 검사값 보여 줘」. 가끔 한 번 엑셀로 보는 일이면 화면의 엑셀 내려받기로 끝내고 부르지 않는다."
---

# 내화물 MES 는 화면이 보내는 요청을 그대로 보내 읽고 쓴다

MES 화면은 조회든 저장이든 서버에 POST 하나를 보내고 XML 표를 주고받는다. 그 요청을 알면 브라우저도 실행기도 없이 화면이 하는 일을
그대로 한다. 화면 위 마우스를 대신 움직이는 길(UI 자동화)은 안 쓴다 — 이 MES 는 표 칸을 윈도에 드러내지 않아 좌표에 기대야 하고,
화면이 조금만 바뀌어도 깨진다.

## 입구 하나

```bash
M="<이 스킬>/scripts/mes.py"
python -X utf8 -I "$M" menu 적재                      # 메뉴 이름 → 화면 번호 · 화면 파일
python -X utf8 -I "$M" screen m310100120              # 그 화면이 보내는 호출 — 서비스 · 동작 · 조건 · 보내는 표 · 읽기냐 쓰기냐
python -X utf8 -I "$M" call "m310100120-service&find" --param P_FROM_LD_DAY=20261201 --param P_TO_LD_DAY=20261201 --out <폴더>
python -X utf8 -I "$M" flows <녹화본.pcapng> --find m310100230 --out <폴더>   # 녹화한 요청을 call --from 의 틀로
```

명령마다의 인자 · 종료 값은 `--help` 가 든다. EP 로그인을 먼저 부르지 않는다 — 세션은 손이 ep-login 의 세션 파일에 있는 EP 쿠키로
스스로 세우고, 끊겼으면 「다음」이 말한다.

자동화 코드는 이 파일을 실어 `Mes` 하나를 오래 들고 `read(서비스, 조건)` · `write(서비스, 조건, 표)` 로 쓴다. 주기마다 새로 세우지 않는다.
`write` 는 미리 보기 없이 바로 보낸다 — 열쇠로 사람의 확인을 받는 단계는 `call` 명령에만 있다.

## 화면에서 요청까지

1. `menu` 로 화면 번호를 찾는다. 메뉴 표가 MES 화면 전부를 든다
2. `screen` 으로 그 화면의 호출을 본다. 조건에 넣을 값의 꼴(날짜 `yyyymmdd`, 공장 `P100`, 공정 코드 한 글자)은 `screen --all` 의 콤보
   채우기(init) 호출을 `call` 로 보내 받은 코드 표에서 고른다
3. 조건이 헷갈리면 사람이 그 화면에서 한 번 조회하는 것을 녹화한다 — 관리자 권한 명령창에서:
   ```
   pktmon filter add MES -i 192.168.100.125 -p 80
   pktmon start --capture --pkt-size 0 -f mes.etl
   (MES 에서 화면 열고 조회 · 저장)
   pktmon stop
   pktmon etl2pcap mes.etl -o mes.pcapng
   pktmon filter remove
   ```
   `flows` 가 그 녹화에서 요청마다 조건 · 보낸 표를 남기고, `call - --from <그 파일>` 이 그대로 다시 보낸다

## 쓰기 — 등록 · 갱신 · 삭제 · 확정

- **운영 MES 에 바로 들어간다.** 생산실적 등록은 저장과 ERP 확정이 한 단추이고, 확정한 것은 ERP 전송취소로만 되돌린다. 쓰기 자동화를
  짜기 전에 그 화면의 되돌리는 호출을 `screen` 으로 찾아 둔다
- **본문은 짐작해 짓지 않는다.** 사람이 그 화면에서 한 번 저장하는 것을 녹화해 `flows` 가 남긴 판을 틀로 쓴다 — 줄 상태(`_type`) · 열
  목록 · 빈 열까지 그대로 따르고 값만 바꾼다
- **화면이 하던 검사를 자동화 코드가 한다.** 화면은 저장 단추 함수 안에서 필수 값 · 선택 조합을 확인하고 막는다. 서버에도 같은 검사가
  있다고 기대지 않는다 — `screen` 이 댄 `function` 을 화면 파일에서 처음부터 읽어 같은 검사를 옮긴다. 화면이 저장 직전에 코드로 채우는
  열(작업자 번호 · 설비 · 공장 코드)도 같이 옮긴다
- **처음에는 한 건씩 넣고 화면으로 확인한다.** 사람이 넣은 것과 똑같이 보이면 그 뒤에 묶음으로 돌린다
- **실패한 쓰기를 다시 보내기 전에 조회로 들어갔는지부터 본다** — 두 번 들어갈 수 있다

## 계속 도는 자동화

- 주기는 필요한 만큼만 짧게 잡는다 — 운영 MES 를 사람들과 함께 쓰는 서버다. 바뀐 것만 넘기려면 받은 표를 앞 판과 견줘 다른 줄만 쓴다
- 세션이 안 서면 `Mes` 가 `SessionExpired` 를 올린다 — 사람 없는 실행은 거기서 멈추고 사람에게 알린다. 세션은 사람이 ep-login 으로 다시 세운다
- 사람에게 알리는 메일(기준을 넘었다 · 세션이 끊겨 멈췄다)은 사내 중계로 보낸다 — 앱이 짓는 중계 값은 사내 환경 문서 `ENV-posco.md` 「네트워크 접근」의 릴레이 줄이 든다(스킬 inhouse-app 이 그 줄을 가리킨다)

## MES 의 데이터를 뽑는다 — 메뉴 나무 · 원장 · 지금 읽기

어느 화면이 무엇을 드나는 `references/MES_MENU.md`(메뉴 나무)가 든다 — 화면마다 읽기 · 쓰기 호출과 가름(MES 에만 있다 · 지금 상태 ·
SAP 에 이미 있다 · 쓰기 화면 · 상관없다 · 안 쟀다)과 그 화면을 읽는 손가락이 실린다. **SAP 에 이미 있는 것은 스킬 bi-matrix-data 로
받는다** — 이 손은 MES 에만 있는 기준과 지금 상태를 받는다.

```bash
python -X utf8 -I "$M" tree                                  # 메뉴 나무를 다시 짓는다(화면 파일은 곁간에서 · 바뀌었으면 --refresh)
python -X utf8 -I "$M" ledgers                               # 원장 이름 · 화면 · 갈래(snapshot · dated)
python -X utf8 -I "$M" now wip_stock --where PRDN_FAC_CD=101 # 지금 읽기 — 원장에 안 남긴다(--keep 이면 오늘의 모습으로 남긴다)
python -X utf8 -I "$M" fetch stock_age                       # snapshot — 오늘의 모습 한 벌을 쌓는다(날마다 받으면 날마다 쌓인다)
python -X utf8 -I "$M" fetch downtime --from 20261201 --to 20261209   # dated — 기간의 안 받은 날과 다시 받을 날만
python -X utf8 -I "$M" query "SELECT … FROM stock_age WHERE _day = '20261210'" --out <파일.md|파일.json>
python -X utf8 -I "$M" status · catalog                      # 받아 둔 원장 · 원장 목록(references/MES_LEDGERS.md)
```

- **원장은 데이터 뿌리 아래 `refractory-mes/mes.sqlite`** 다 — 품질관리 원장과 같은 꼴(`_day` · 날마다 바꿔 끼우기)이고 같은 고르기 명령을 쓴다
- **snapshot 원장의 `_day` 는 받은 날이다** — 지난 날의 모습은 그 날 받아 두지 않았으면 없다. 같은 날 다시 받으면 그 날을 바꿔 끼운다
- **SQL 을 짜기 전에 `references/MES_LEDGERS.md` 를 읽는다** — 원장마다 한 줄의 키 · 알려진 문제가 든다
- **「전체」의 값은 화면마다 다르다** — 빈 글자 · `%` · `%%`. 화면의 `gfn_Ref` 는 빈 칸을 `%` 로 보내고, 콤보의 [전체] 줄이 `%%` 를 넣는
  화면이 있다. 틀린 「전체」는 오류 없이 0 줄이다 — 새 원장은 화면 파일의 조회 함수가 넣는 값을 그대로 옮기고, 0 줄이면 셋을 차례로 대 본다
- **공장 · 공정을 비우면 서버가 거절하거나 시한을 넘기는 화면이 있다** — 원장 정의의 `each` 로 값마다 받아 합친다. 번호 하나로만 조회되는
  화면(주간계획 · 작업지시)은 `keys` 로 번호를 먼저 받는다
- 새 원장은 `screen` 으로 읽기 동작을 찾아 `scripts/mes_ledgers.toml` 에 한 벌을 더하고, 가름은 `scripts/mes_marks.toml` 에 적은 뒤 `tree` 를
  다시 돈다 — 원장 정의는 읽기로 잰 「서비스&동작」 짝(`mes_ledger.READ_CALLS`)만 받으니, 새 짝은 그 화면 파일에서 조회로 쓰인 것을 재고 거기에 더한다(같은 `find` 도 화면에 따라 표를 싣는 쓰기다)

## 품질관리 검사실적 — 원장에 받아 SQL 로 고른다

품질관리는 같은 XPlatform 이지만 다른 서버이고 로그인이 없다. 검사실적조회 > 내화물공장 메뉴마다 원장(표) 하나를 두고, 이 PC 의 SQLite 한
파일(데이터 뿌리 아래 `refractory-mes/qm.sqlite`)에 날 단위로 쌓는다. 받은 날은 다시 서버에 안 가고 SQL 로 고른다.

```bash
Q="<이 스킬>/scripts/qm.py"
python -X utf8 -I "$Q" ledgers                                        # 원장 이름 ↔ 메뉴
python -X utf8 -I "$Q" catalog                                        # 받아 둔 원장에서 원장 목록(references/LEDGERS.md)을 다시 짓는다
python -X utf8 -I "$Q" fetch firing --from 20261101 --to 20261130      # 안 받은 날과 다시 받을 지난 날만 받는다
python -X utf8 -I "$Q" status firing                                   # 받아 둔 날 · 열
python -X utf8 -I "$Q" query "SELECT … FROM firing WHERE _day BETWEEN '20261101' AND '20261130'" --out <파일.md|파일.json>
```

- **SQL 을 짜기 전에 `references/LEDGERS.md` 를 읽는다** — 원장마다 「한 줄」의 키 · 알려진 문제 · 잇는 열이 든다. 키보다 적은 열로 이으면 줄이 곱으로 분다. 설정 저장소의 스킬에서 원장을 새로 받았으면 `catalog` 로 다시 짓고 커밋한다 — 설치된 사본은 `catalog --out <파일.md>` 로 그 PC 의 목록을 짓는다
- **꺼내는 파일은 `.md` · `.json` 이다** — `.csv` · `.txt` 는 DRM 이 감싸 다른 프로그램이 못 읽는다. 엑셀로 볼 표는 스킬 drm-office-read 로 짓는다
- **query 의 `missing` 은 안 받은 날, `filling` 은 받은 뒤 붙은 검사를 아직 안 받은 날이다** — 둘 다 그 날의 숫자가 덜 찼다. 답의 「다음」이 사람에게 할 말을 낸다
- **공정을 따라갈 때는 뷰 `lot_trace` 를 고른다** — 주간계획 로트(`lot`) 하나의 혼련 · 성형 · 소성 · 선별 · 제품 · CIP 검사 줄(날 · 의뢰번호 · 자재 · 판정 · 팔레트)이 공정 차례로 든다. 검사값은 그 줄의 `ledger` 원장에 `rowid = row_id` 로 다시 붙어 읽는다 — 의뢰번호로 붙으면 차수 · 항목만큼 줄이 분다. 받아 둔 원장만 뷰에 든다
- **잇는 열이 더 있다** — 선별의 `MAX_RQST_NO` 는 성형의 의뢰번호 `RQST_NO` 고, 출하의 `LOT_NO` 는 소싱품의 `RQST_NO` 다
- **소싱품은 「의뢰 × 검사항목」 한 줄씩이다** — 항목은 `ITEM_CD` · `ITEM_NM`, 값은 `CERT_VAL`(성적서) · `RST_VAL1_1` 따위(시료) · `LOW_SPEC` · `UPR_SPEC` 열이다
- **원장에 없는 메뉴** — MHP가공실적은 서버의 조회가 고장 나 줄이 안 온다. 품질경향은 제품 검사실적의 일부라 `product` 원장을 고른다
- 새 메뉴는 `screen <화면 번호>` · `call` 로 읽어 보고 `scripts/qm_ledgers.toml` 에 한 벌을 더한다 — `call` 은 읽기 동작만 보낸다
